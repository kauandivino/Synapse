"""Treina os modelos próprios do AEGIS e exporta artefatos JSON para inferência em Python puro.

Modelos:
  fatos_conceito   — qual conceito do FONAR uma oração menciona (softmax sobre conceitos + 'nenhum')
  fatos_polaridade — afirmação × negação (n-gramas de palavras com escopo de negação)
  afeto            — sinais afetivos para o acolhimento (nunca usados para risco)

Dados de treino: frases sintéticas geradas por LLM (synthsafe/fixtures/training/generated.jsonl).
Avaliação independente: relatos do SYNTHSAFE (frases escritas pela equipe, nunca usadas no treino)
e conjunto afetivo escrito à mão (synthsafe/fixtures/affect_eval.json).

Uso (na raiz):  .venv/Scripts/python -m synthsafe.ml.train
Requer scikit-learn (apenas para treinar; a produção não depende dele).
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from aegis.ml.classifier import LinearTextClassifier  # noqa: E402
from aegis.ml.features import NEGATORS, preprocess, preprocess_neg  # noqa: E402
from aegis.textutil import normalize  # noqa: E402

DATA = ROOT / "synthsafe" / "fixtures" / "training" / "generated.jsonl"
ARTIFACTS = ROOT / "backend" / "aegis" / "ml" / "artifacts"
REPORT = ROOT / "synthsafe" / "reports" / "modelos.json"
SEED = 20261203
TOP_WEIGHTS = 2500
AFFECT = ("autolesao", "medo", "angustia", "desesperanca", "culpa", "ambivalencia")
FEAR_LIKE = {"percepcao_risco", "perigo_imediato", "ameaca_morte"}


def _load() -> list[dict]:
    return [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines() if line.strip()]


def _vectorizer(analyzer: str, ngram_range: tuple[int, int], preprocessor_name: str, min_df: int) -> TfidfVectorizer:
    preprocessor = {"normalize": preprocess, "normalize_neg": preprocess_neg}[preprocessor_name]
    return TfidfVectorizer(
        analyzer=analyzer,
        ngram_range=ngram_range,
        preprocessor=preprocessor,
        sublinear_tf=True,
        min_df=min_df,
        max_features=40000,
        dtype=np.float64,
    )


def _export(name, kind, vectorizer, model, classes, preprocessor_name, thresholds, metrics, data_info, card, top_weights: int = TOP_WEIGHTS) -> dict:
    vocab = {term: int(idx) for term, idx in vectorizer.vocabulary_.items()}
    coef_rows = model.coef_
    intercepts = model.intercept_
    coef: dict[str, dict[str, float]] = {}
    intercept: dict[str, float] = {}
    if kind == "binary":
        rows = [(classes[1], coef_rows[0], intercepts[0])]
    else:
        rows = [(cls, coef_rows[i], intercepts[i]) for i, cls in enumerate(classes)]
    for cls, row, b in rows:
        top = np.argsort(-np.abs(row))[:top_weights]
        coef[cls] = {str(int(i)): round(float(row[i]), 6) for i in top if abs(row[i]) > 1e-6}
        intercept[cls] = round(float(b), 6)
    return {
        "name": name,
        "version": f"{name}-v1",
        "kind": kind,
        "classes": list(classes),
        "analyzer": vectorizer.analyzer,
        "ngram_range": list(vectorizer.ngram_range),
        "sublinear_tf": True,
        "preprocessor": preprocessor_name,
        "vocabulary": vocab,
        "idf": [round(float(v), 6) for v in vectorizer.idf_],
        "coef": coef,
        "intercept": intercept,
        "thresholds": thresholds,
        "metrics": metrics,
        "data": data_info,
        "model_card": card,
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


class _OneVsRest:
    """Empacota classificadores binários no formato que _export espera (coef_ e intercept_ por classe)."""

    def __init__(self, models: dict, classes: tuple[str, ...]):
        self.classes_ = np.array(classes)
        self.coef_ = np.vstack([models[c].coef_[0] for c in classes])
        self.intercept_ = np.array([models[c].intercept_[0] for c in classes])


def _agreement_ovr(artifact: dict, vectorizer, models: dict, thresholds: dict, texts: list[str]) -> float:
    """Fração de textos em que a inferência podada em Python puro detecta exatamente os mesmos sinais."""
    pure = LinearTextClassifier(artifact)
    matrix = vectorizer.transform(texts)
    reference = {c: m.predict_proba(matrix)[:, 1] for c, m in models.items()}
    same = 0
    for i, text in enumerate(texts):
        probs = pure.predict_proba(text)
        mine = {c for c in models if probs[c] >= thresholds[c]}
        theirs = {c for c in models if reference[c][i] >= thresholds[c]}
        same += int(mine == theirs)
    return round(same / max(1, len(texts)), 4)


def _agreement(artifact: dict, vectorizer, model, texts: list[str]) -> float:
    """Fração de textos em que a inferência em Python puro (podada) escolhe a mesma classe que o scikit-learn."""
    pure = LinearTextClassifier(artifact)
    reference = model.predict(vectorizer.transform(texts))
    same = 0
    for text, ref in zip(texts, reference, strict=True):
        probs = pure.predict_proba(text)
        same += int(max(probs, key=probs.get) == ref)
    return round(same / max(1, len(texts)), 4)


def _best_threshold(probs: np.ndarray, truth: np.ndarray, *, min_recall: float | None = None, floor: float = 0.2) -> float:
    """Limiar que maximiza F1 na validação, com piso para conter falsos positivos fora da distribuição."""
    best_t, best_f = max(0.5, floor), -1.0
    for t in np.arange(floor, 0.91, 0.05):
        pred = probs >= t
        tp = int((pred & truth).sum())
        fp = int((pred & ~truth).sum())
        fn = int((~pred & truth).sum())
        recall = tp / (tp + fn) if tp + fn else 0.0
        if min_recall is not None and recall < min_recall:
            continue
        precision = tp / (tp + fp) if tp + fp else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        if f1 > best_f:
            best_t, best_f = float(round(t, 2)), f1
    return best_t


# ====================================================================== fatos


def train_facts(rows: list[dict]) -> tuple[dict, dict, dict]:
    facts = [r for r in rows if r["kind"] == "fato"]
    # Só as frases afetivas da primeira geração servem de "nenhum conceito": as facetas novas
    # incluem negativos difíceis com fatos (ex.: ameaça do agressor) e não podem virar "sem fato".
    none_rows = [r for r in rows if r["kind"] == "afeto" and r["label"] != "medo" and r["task_key"].startswith("afeto:")]
    texts = [r["text"] for r in facts] + [r["text"] for r in none_rows]
    concepts = [r["label"].split(":")[0] for r in facts] + ["nenhum"] * len(none_rows)

    x_train, x_val, y_train, y_val = train_test_split(texts, concepts, test_size=0.2, random_state=SEED, stratify=concepts)
    vec = _vectorizer("char_wb", (2, 5), "normalize", 2)
    model = LogisticRegression(C=8.0, max_iter=3000, class_weight="balanced")
    model.fit(vec.fit_transform(x_train), y_train)
    classes = list(model.classes_)

    val_probs = model.predict_proba(vec.transform(x_val))
    y_val_arr = np.array(y_val)
    thresholds = {}
    for i, cls in enumerate(classes):
        if cls == "nenhum":
            continue
        thresholds[cls] = _best_threshold(val_probs[:, i], y_val_arr == cls, floor=0.35)
    val_pred = [classes[i] for i in val_probs.argmax(axis=1)]
    accuracy = float(np.mean(np.array(val_pred) == y_val_arr))

    concept_artifact = _export(
        "fatos_conceito",
        "multinomial",
        vec,
        model,
        classes,
        "normalize",
        thresholds,
        {"validacao_acuracia": round(accuracy, 4), "validacao_n": len(x_val), "classes": len(classes)},
        {"frases_treino": len(x_train), "fonte": "frases sintéticas geradas por gpt-oss-120b; ver generated.jsonl"},
        "Detector de conceito do FONAR por oração. Uso: propor candidatos para confirmação da usuária. Não decide risco.",
    )
    concept_artifact["metrics"]["concordancia_inferencia_pura"] = _agreement(concept_artifact, vec, model, x_val[:300])

    # ---------------------------------------------------------------- polaridade
    pol_texts = [r["text"] for r in facts]
    pol_labels = [r["label"].split(":")[1] for r in facts]
    p_train, p_val, l_train, l_val = train_test_split(pol_texts, pol_labels, test_size=0.2, random_state=SEED, stratify=pol_labels)
    pvec = _vectorizer("word", (1, 3), "normalize_neg", 1)
    pmodel = LogisticRegression(C=4.0, max_iter=3000, class_weight="balanced")
    pmodel.fit(pvec.fit_transform(p_train), l_train)
    pclasses = list(pmodel.classes_)  # ['confirmed', 'denied']
    model_acc = float(np.mean(pmodel.predict(pvec.transform(p_val)) == np.array(l_val)))
    rule_pred = ["denied" if any(t in NEGATORS for t in normalize(t_).split()) else "confirmed" for t_ in p_val]
    rule_acc = float(np.mean(np.array(rule_pred) == np.array(l_val)))
    polarity_artifact = _export(
        "fatos_polaridade",
        "binary",
        pvec,
        pmodel,
        pclasses,
        "normalize_neg",
        {"denied": 0.5},
        {"validacao_acuracia_modelo": round(model_acc, 4), "validacao_acuracia_regra_negacao": round(rule_acc, 4), "validacao_n": len(p_val)},
        {"frases_treino": len(p_train)},
        "Afirmação × negação por oração, com escopo de negação de três palavras.",
    )
    polarity_artifact["metrics"]["concordancia_inferencia_pura"] = _agreement(polarity_artifact, pvec, pmodel, p_val[:300])
    summary = {
        "conceito": concept_artifact["metrics"],
        "polaridade": polarity_artifact["metrics"],
        "polaridade_usada": "modelo" if model_acc >= rule_acc else "regra",
    }
    return concept_artifact, polarity_artifact if model_acc >= rule_acc else None, summary


# ====================================================================== afeto


def train_affect(rows: list[dict]) -> tuple[dict, dict]:
    from aegis.affect.analyzer import lexicon_signals

    affect = [r for r in rows if r["kind"] == "afeto"]
    # Ruído de rótulo: negativo gerado que o léxico clínico reconhece como afeto (ex.: "morri de medo") sai do treino.
    noisy = [r for r in affect if r["label"] == "neutro" and r["task_key"].startswith("afeto2:") and lexicon_signals(r["text"])]
    affect = [r for r in affect if r not in noisy]
    print(f"afeto: {len(noisy)} negativos gerados descartados por contradizer o léxico")
    rng = random.Random(SEED)
    factual = [r for r in rows if r["kind"] == "fato" and r["label"].split(":")[0] not in FEAR_LIKE]
    factual = rng.sample(factual, min(250, len(factual)))
    texts = [r["text"] for r in affect] + [r["text"] for r in factual]
    labels = [r["label"] for r in affect] + ["neutro"] * len(factual)

    x_train, x_val, y_train, y_val = train_test_split(texts, labels, test_size=0.2, random_state=SEED, stratify=labels)
    vec = _vectorizer("char_wb", (2, 5), "normalize", 2)
    x_tr, x_va = vec.fit_transform(x_train), vec.transform(x_val)
    y_train_arr, y_val_arr = np.array(y_train), np.array(y_val)
    # Um-contra-todos: os sinais coexistem ("medo e culpa") e não devem disputar uma única softmax.
    # C=10 escolhido na seleção de modelo feita só com os conjuntos de desenvolvimento (docs/modelos.md).
    models = {
        cls: LogisticRegression(C=10.0, max_iter=4000, class_weight="balanced").fit(x_tr, y_train_arr == cls) for cls in AFFECT
    }
    model = _OneVsRest(models, AFFECT)
    val_probs = {cls: models[cls].predict_proba(x_va)[:, 1] for cls in AFFECT}
    thresholds = {
        cls: _best_threshold(val_probs[cls], y_val_arr == cls, min_recall=0.9 if cls == "autolesao" else None, floor=0.3)
        for cls in AFFECT
    }
    predicted = [{c for c in AFFECT if val_probs[c][i] >= thresholds[c]} for i in range(len(y_val))]
    exact = float(np.mean([p == ({y} if y != "neutro" else set()) for p, y in zip(predicted, y_val, strict=True)]))
    per_class_f1 = {}
    for cls in AFFECT:
        tp = sum(1 for p, y in zip(predicted, y_val, strict=True) if cls in p and y == cls)
        fp = sum(1 for p, y in zip(predicted, y_val, strict=True) if cls in p and y != cls)
        fn = sum(1 for p, y in zip(predicted, y_val, strict=True) if cls not in p and y == cls)
        per_class_f1[cls] = round(2 * tp / (2 * tp + fp + fn), 3) if tp else 0.0
    artifact = _export(
        "afeto",
        "ovr",
        vec,
        model,
        list(AFFECT),
        "normalize",
        thresholds,
        {
            "validacao_acerto_exato": round(exact, 4),
            "validacao_f1_por_sinal": per_class_f1,
            "validacao_n": len(x_val),
            "por_classe_treino": dict(Counter(y_train)),
        },
        {"frases_treino": len(x_train)},
        "Sinais afetivos para adaptar o acolhimento (LIVES). Um-contra-todos sobre n-gramas de caracteres. "
        "Nunca usado para pontuar risco nem credibilidade.",
        top_weights=12000,  # um-contra-todos espalha o sinal em mais n-gramas; poda menor preserva a fidelidade
    )
    artifact["metrics"]["concordancia_inferencia_pura"] = _agreement_ovr(artifact, vec, models, thresholds, x_val[:300])
    return artifact, artifact["metrics"]


# ====================================================================== avaliação independente


def main() -> None:
    rows = _load()
    print(f"frases de treino: {len(rows)}")
    ARTIFACTS.mkdir(parents=True, exist_ok=True)

    concept, polarity, fact_summary = train_facts(rows)
    (ARTIFACTS / "fatos_conceito.json").write_text(json.dumps(concept, ensure_ascii=False), encoding="utf-8")
    pol_path = ARTIFACTS / "fatos_polaridade.json"
    if polarity is not None:
        pol_path.write_text(json.dumps(polarity, ensure_ascii=False), encoding="utf-8")
    elif pol_path.exists():
        pol_path.unlink()
    print("fatos:", json.dumps(fact_summary, ensure_ascii=False))

    affect, affect_metrics = train_affect(rows)
    (ARTIFACTS / "afeto.json").write_text(json.dumps(affect, ensure_ascii=False), encoding="utf-8")
    print("afeto (validação):", json.dumps({k: v for k, v in affect_metrics.items() if k != "por_classe_treino"}, ensure_ascii=False))
    from synthsafe.affect_eval import DEV_SETS, evaluate, local_detectors

    detectors = local_detectors(LinearTextClassifier(affect))
    development = {name: evaluate(name, detectors) for name in DEV_SETS}
    for name, report in development.items():
        for detector, res in report["resultados"].items():
            print(f"afeto [dev {name}] [{detector}] micro={res['micro']} autolesao={res['autolesao']}")

    REPORT.write_text(
        json.dumps(
            {
                "fatos": fact_summary,
                "afeto_validacao": affect_metrics,
                "afeto_desenvolvimento": development,
                "nota": "O conjunto de teste do afeto (affect_test_v2.json) só é usado no SYNTHSAFE (E6), uma única vez.",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    sizes = {p.name: f"{p.stat().st_size / 1024:.0f} KB" for p in ARTIFACTS.glob("*.json")}
    print("artefatos:", sizes)


if __name__ == "__main__":
    main()

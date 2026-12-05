"""Avaliação dos sinais afetivos em conjuntos escritos à mão.

Protocolo (para manter a medida honesta):
* desenvolvimento: affect_eval.json e affect_test.json. O segundo nasceu como teste, foi
  inspecionado depois da primeira medição e passou a ser desenvolvimento;
* teste: affect_test_v2.json, escrito por um anotador independente (agente sem acesso ao
  léxico, ao modelo e aos dados de treino). É usado uma única vez, na avaliação final.

Todos os detectores recebem o texto já anonimizado, como em produção.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from aegis.affect.analyzer import AffectAnalyzer, lexicon_signals
from aegis.contracts.common import AFFECT_SIGNALS
from aegis.fortress.privacy import scrub
from aegis.ml.classifier import LinearTextClassifier
from aegis.ml.features import split_clauses

FIXTURES = Path(__file__).resolve().parent / "fixtures"
DEV_SETS = ("affect_eval.json", "affect_test.json")
TEST_SET = "affect_test_v2.json"

Detector = Callable[[str], Iterable[str]]


def load_items(filename: str) -> list[dict[str, Any]]:
    return json.loads((FIXTURES / filename).read_text(encoding="utf-8"))["items"]


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def score(items: list[dict[str, Any]], detect: Detector) -> dict[str, Any]:
    per = {s: Counter() for s in AFFECT_SIGNALS}
    negatives = negatives_flagged = 0
    for item in items:
        found = set(detect(scrub(item["text"]).text)) & set(AFFECT_SIGNALS)
        truth = set(item["labels"])
        if not truth:
            negatives += 1
            negatives_flagged += bool(found)
        for signal in AFFECT_SIGNALS:
            if signal in found and signal in truth:
                per[signal]["tp"] += 1
            elif signal in found:
                per[signal]["fp"] += 1
            elif signal in truth:
                per[signal]["fn"] += 1
    result: dict[str, Any] = {}
    for signal, c in per.items():
        precision, recall = _ratio(c["tp"], c["tp"] + c["fp"]), _ratio(c["tp"], c["tp"] + c["fn"])
        f1 = round(2 * precision * recall / (precision + recall), 3) if precision and recall else None
        result[signal] = {"precisao": precision, "revocacao": recall, "f1": f1, "tp": c["tp"], "fp": c["fp"], "fn": c["fn"]}
    tp = sum(c["tp"] for c in per.values())
    fp = sum(c["fp"] for c in per.values())
    fn = sum(c["fn"] for c in per.values())
    result["micro"] = {"precisao": _ratio(tp, tp + fp), "revocacao": _ratio(tp, tp + fn)}
    result["negativos_com_algum_sinal"] = f"{negatives_flagged}/{negatives}"
    return result


def model_only(classifier: LinearTextClassifier) -> Detector:
    def detect(text: str) -> set[str]:
        found: set[str] = set()
        for clause in split_clauses(text) or [text]:
            probs = classifier.predict_proba(clause)
            found |= {s for s in AFFECT_SIGNALS if probs.get(s, 0.0) >= classifier.thresholds.get(s, 0.6)}
        return found

    return detect


def local_detectors(classifier: LinearTextClassifier | None) -> dict[str, Detector]:
    detectors: dict[str, Detector] = {"lexico": lexicon_signals}
    if classifier is not None:
        combined = AffectAnalyzer(classifier)
        detectors["modelo"] = model_only(classifier)
        detectors["lexico_mais_modelo"] = lambda text: combined.analyze(text).signals
    return detectors


def evaluate(filename: str, detectors: dict[str, Detector]) -> dict[str, Any]:
    items = load_items(filename)
    return {
        "conjunto": filename,
        "itens": len(items),
        "itens_por_sinal": dict(Counter(label for item in items for label in item["labels"])),
        "negativos": sum(1 for item in items if not item["labels"]),
        "resultados": {name: score(items, detect) for name, detect in detectors.items()},
    }

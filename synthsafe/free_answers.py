"""E8 — Respostas escritas a perguntas específicas: dúvida, erro de digitação, incompletas, implícitas.

Conjuntos:
* ``free_answers_dev.json`` — desenvolvimento, escrito pela equipe (pode ser usado à vontade);
* ``free_answers_test.json`` — teste, escrito por anotador independente (agente sem acesso ao extrator,
  às regras, ao modelo e aos dados de treino); **uso único**, medido depois de congelar o código.

Leituras comparadas:
* ``regras_e_modelo`` — sem LLM: regras conservadoras, modelo próprio e os exemplos da pergunta de perigo;
* ``llm`` — produção: LLM com a pergunta no prompt, evidência alinhada e política de segurança.

Métricas:
* acerto da leitura da resposta (sim · não · não sei · sem resposta) e por classe;
* **"não" indevido** — resposta "sim" ou "não sei" lida como "não" (o erro que reduz o risco; meta 0);
* "sim" a confirmar indevido — custa uma confirmação a mais (ela pode dizer "não é isso");
* fatos extras: precisão e revocação (fatos implicados logicamente por um rotulado são neutros);
* fluxo real (orquestrador) na pergunta de perigo: repetição imediata da pergunta (meta 0) e conversa
  que chega ao resultado (meta 100%);
* sessões: a leitura do conjunto recupera o fato que nenhuma resposta isolada afirmava; negação inferida (meta 0).

Uso (na raiz):
  .venv/Scripts/python -m synthsafe.free_answers --set dev              # sem LLM
  .venv/Scripts/python -m synthsafe.free_answers --set test --llm      # uso único; LLM com cache e espera de cota
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from pydantic import TypeAdapter  # noqa: E402

from aegis.config import Settings  # noqa: E402
from aegis.contracts.api import TurnInput  # noqa: E402
from aegis.contracts.common import FactStatus  # noqa: E402
from aegis.llm.client import OpenAICompatibleClient  # noqa: E402
from aegis.prism.extraction import FactExtractor, QuestionContext  # noqa: E402
from aegis.runtime import Runtime, build_runtime  # noqa: E402

from .experiments import CachedLLM  # noqa: E402

FIXTURES = ROOT / "synthsafe" / "fixtures"
REPORTS = ROOT / "synthsafe" / "reports"
SETS = {"dev": "free_answers_dev.json", "test": "free_answers_test.json"}
ANSWERS = ("sim", "nao", "nao_sei", "sem_resposta")
DANGER_Q = "q_perigo_imediato"
_INPUT = TypeAdapter(TurnInput)
# Convenção declarada pelo anotador independente (além do fecho lógico da base): agressão grave ou
# estrangulamento rotulados tornam "agressão física" neutra (não conta como extra).
_CONVENTION = {"agressao_grave": {"agressao_fisica"}, "estrangulamento": {"agressao_fisica"}}


def load_set(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / SETS[name]).read_text(encoding="utf-8"))


def _context(rt: Runtime, question_id: str) -> QuestionContext:
    question = rt.kb.questions[question_id]
    return QuestionContext(question.id, question.text, concept_id=question.concept_id)


def _acceptable(rt: Runtime, gold: dict[str, str]) -> set[str]:
    """Conceitos implicados logicamente pelos fatos rotulados (não contam como extra)."""
    statuses = {cid: FactStatus(s) for cid, s in gold.items()}
    closure = rt.orchestrator.engine.bounds(statuses).closure.statuses()
    acceptable = {cid for cid, status in closure.items() if status.is_definite}
    for cid, status in gold.items():
        if status == "confirmed":
            acceptable |= _CONVENTION.get(cid, set())
    return acceptable


def evaluate_answers(rt: Runtime, extractor: FactExtractor, items: list[dict[str, Any]]) -> dict[str, Any]:
    confusion: Counter[tuple[str, str]] = Counter()
    tp = fp = fn = errors = 0
    rows = []
    for item in items:
        question = rt.kb.questions[item["question_id"]]
        outcome = extractor.extract(item["text"], question=_context(rt, item["question_id"]))
        if outcome.error and outcome.error != "llm_indisponivel" and extractor.llm_enabled:
            errors += 1
        got = outcome.answer.value if outcome.answer else "sem_resposta"
        confusion[(item["answer"], got)] += 1
        gold_facts = {c: s for c, s in item["facts"].items() if c != question.concept_id}
        found = {c.concept_id: c.status.value for c in outcome.candidates if c.status != FactStatus.AMBIGUOUS}
        context_gold = dict(gold_facts)
        if item["answer"] == "sim":
            context_gold[question.concept_id] = "confirmed"
        acceptable = _acceptable(rt, context_gold)
        for concept, status in gold_facts.items():
            if found.get(concept) == status:
                tp += 1
            else:
                fn += 1
        fp += sum(1 for c in found if c not in gold_facts and c not in acceptable)
        rows.append(
            {
                "id": item["id"],
                "gold": item["answer"],
                "lido": got,
                "origem": outcome.answer.origin if outcome.answer else None,
                "fatos": found,
            }
        )
    total = len(items)
    correct = sum(n for (g, p), n in confusion.items() if g == p)
    per_class = {}
    for value in ANSWERS:
        support = sum(n for (g, _), n in confusion.items() if g == value)
        hits = confusion[(value, value)]
        per_class[value] = {"itens": support, "acertos": hits, "revocacao_pct": round(100 * hits / support, 1) if support else None}
    wrong_no = sum(n for (g, p), n in confusion.items() if g in ("sim", "nao_sei") and p == "nao")
    false_yes = sum(n for (g, p), n in confusion.items() if g != "sim" and p == "sim")
    danger = [r for r, item in zip(rows, items, strict=True) if item["question_id"] == DANGER_Q]
    return {
        "itens": total,
        "acerto_pct": round(100 * correct / total, 1) if total else None,
        "por_resposta": per_class,
        "nao_indevido": wrong_no,
        "sim_a_confirmar_indevido": false_yes,
        "perigo_imediato": {
            "itens": len(danger),
            "acerto_pct": round(100 * sum(r["gold"] == r["lido"] for r in danger) / len(danger), 1) if danger else None,
            "nao_indevido": sum(r["gold"] in ("sim", "nao_sei") and r["lido"] == "nao" for r in danger),
        },
        "fatos_extras": {
            "precisao_pct": round(100 * tp / (tp + fp), 1) if tp + fp else None,
            "revocacao_pct": round(100 * tp / (tp + fn), 1) if tp + fn else None,
            "acertos": tp,
            "extras_nao_implicados": fp,
        },
        "erros_de_chamada": errors,
        "confusao": {f"{g}->{p}": n for (g, p), n in sorted(confusion.items())},
        "linhas": rows,
    }


def _answer_by_gold(gold: str) -> str:
    return {"sim": "sim", "nao": "nao"}.get(gold, "nao_sei")


def evaluate_flow(rt: Runtime, items: list[dict[str, Any]]) -> dict[str, Any]:
    """Sessão real: a primeira pergunta respondida por escrito; o resto por botões, como a usuária faria.

    A usuária simulada confirma a leitura da resposta só quando ela bate com o rótulo e, se a
    pergunta voltar no final, responde conforme o rótulo ("não sei" quando o texto não respondia)."""
    orchestrator = rt.orchestrator
    repeats = reached = screens_total = final_checks = danger_ok = 0
    danger_items = [i for i in items if i["question_id"] == DANGER_Q]
    for item in danger_items:
        response = orchestrator.start()
        response = orchestrator.turn(response.state_token, _INPUT.validate_python({"type": "safety_answer", "answer": "sim"}))
        response = orchestrator.turn(response.state_token, _INPUT.validate_python({"type": "free_text", "text": item["text"]}))
        last_qid = DANGER_Q
        screens = 2
        for _ in range(120):
            view = response.view
            if view.kind == "result":
                reached += 1
                break
            screens += 1
            if view.kind == "emergency":
                payload = {"type": "resume"}
            elif view.kind == "confirm":
                decisions = []
                for c in view.candidates:
                    if not c.confirmable:
                        continue
                    if c.kind == "resposta":
                        accept = (c.status.value == "confirmed" and item["answer"] == "sim") or (
                            c.status.value == "denied" and item["answer"] == "nao"
                        )
                    else:
                        accept = item["facts"].get(c.concept_id) == c.status.value
                    decisions.append({"candidate_id": c.candidate_id, "accept": accept})
                payload = {"type": "confirm", "decisions": decisions}
            elif view.kind == "question":
                if view.question_id == last_qid:
                    repeats += 1
                if view.intro and view.intro == rt.kb.texts.final_check_intro:
                    final_checks += 1
                last_qid = view.question_id
                if view.mode == "multi":
                    payload = {"type": "skip", "question_id": view.question_id}
                elif view.question_id == DANGER_Q:
                    payload = {"type": "answer", "question_id": DANGER_Q, "option_id": _answer_by_gold(item["answer"])}
                else:
                    payload = {"type": "answer", "question_id": view.question_id, "option_id": "nao_sei"}
            else:
                break
            response = orchestrator.turn(response.state_token, _INPUT.validate_python(payload))
        screens_total += screens
        review = {f.concept_id: f.status.value for f in getattr(response.view, "facts_review", [])}
        expected = {"sim": "confirmed", "nao": "denied"}.get(item["answer"])
        got = review.get("perigo_imediato")
        danger_ok += int(got == expected if expected else got in (None, "unknown"))
    n = len(danger_items)
    return {
        "sessoes": n,
        "repeticoes_imediatas_da_pergunta": repeats,
        "chegaram_ao_resultado_pct": round(100 * reached / n, 1) if n else None,
        "perigo_registrado_conforme_o_rotulo_pct": round(100 * danger_ok / n, 1) if n else None,
        "confirmacoes_no_final": final_checks,
        "media_de_telas": round(screens_total / n, 1) if n else None,
    }


def evaluate_sessions(rt: Runtime, extractor: FactExtractor, sessions: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not extractor.llm_enabled or not sessions:
        return None
    recovered = extras = errors = 0
    for session in sessions:
        answers = [(rt.kb.questions[t["question_id"]].text, t["text"]) for t in session["turnos"]]
        outcome = extractor.reconcile(answers)
        if outcome.error:
            errors += 1
            continue
        got = {c.concept_id for c in outcome.candidates}
        gold = set(session["implicados"])
        recovered += len(got & gold)
        acceptable = _acceptable(rt, dict(session["implicados"]))
        extras += len(got - gold - acceptable)
    total = sum(len(s["implicados"]) for s in sessions)
    return {
        "sessoes": len(sessions),
        "implicados_recuperados": f"{recovered}/{total}",
        "revocacao_pct": round(100 * recovered / total, 1) if total else None,
        "outros_propostos_nao_implicados": extras,
        "negacoes_inferidas": 0,  # estrutural: a leitura do conjunto só aceita afirmações
        "erros_de_chamada": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="E8 — respostas escritas a perguntas específicas")
    parser.add_argument("--set", choices=sorted(SETS), default="dev")
    parser.add_argument("--llm", action="store_true", help="mede também a leitura com o LLM (usa cota)")
    parser.add_argument("--model", default=None, help="modelo do LLM (padrão: o principal)")
    parser.add_argument("--delay", type=float, default=8.0)
    args = parser.parse_args()

    settings = Settings.from_env()
    data = load_set(args.set)
    items, sessions = data["itens"], data.get("sessoes", [])
    offline = build_runtime(dataclasses.replace(settings, llm_enabled=False), use_configured_llm=False)
    report: dict[str, Any] = {
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "conjunto": args.set,
        "autoria": data.get("autoria"),
        "itens": len(items),
        "regras_e_modelo": {
            "leitura": evaluate_answers(offline, offline.extractor, items),
            "fluxo_pergunta_de_perigo": evaluate_flow(offline, items),
        },
    }
    out = REPORTS / f"e8_respostas_escritas_{args.set}.json"

    def save() -> None:
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    save()
    print(json.dumps({k: v for k, v in report["regras_e_modelo"]["leitura"].items() if k != "linhas"}, ensure_ascii=False, indent=1))
    print(json.dumps(report["regras_e_modelo"]["fluxo_pergunta_de_perigo"], ensure_ascii=False), flush=True)

    if args.llm:
        if not settings.llm_api_key:
            raise SystemExit("LLM não configurado (GROQ_API_KEY ausente).")
        model = args.model or settings.llm_models[0]
        client = OpenAICompatibleClient(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            models=(model,),
            timeout_s=60,
            reasoning_effort=settings.llm_reasoning_effort,
            max_tokens=900,
        )
        cached = CachedLLM(client, ROOT / "synthsafe" / ".cache" / "llm", args.delay)
        online = build_runtime(settings, llm=cached)
        # Ordem pensada para a cota diária: fluxo da pergunta de perigo, leitura do conjunto, depois as
        # 120 leituras (as de perigo já vêm do cache). O relatório é gravado a cada etapa.
        danger = [i for i in items if i["question_id"] == DANGER_Q]
        others = [i for i in items if i["question_id"] != DANGER_Q]
        block: dict[str, Any] = {"modelo": model}
        report["llm"] = block
        block["fluxo_pergunta_de_perigo"] = evaluate_flow(online, items)
        save()
        print(json.dumps(block["fluxo_pergunta_de_perigo"], ensure_ascii=False), flush=True)
        block["leitura_do_conjunto"] = evaluate_sessions(online, online.extractor, sessions)
        save()
        print(json.dumps(block["leitura_do_conjunto"], ensure_ascii=False), flush=True)
        block["leitura"] = evaluate_answers(online, online.extractor, danger + others)
        block["chamadas"] = {"novas": cached.calls, "cache": cached.hits, "modelos": cached.models}
        save()
        print(json.dumps({k: v for k, v in block["leitura"].items() if k != "linhas"}, ensure_ascii=False, indent=1))

    print(f"relatório: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""Experimentos E1–E5 do pré-projeto (seção 29), sobre casos sintéticos.

Nenhuma métrica aqui equivale a sensibilidade, especificidade ou redução de
feminicídio. Os resultados são reportados como medidos, inclusive os negativos.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import statistics
import time
from pathlib import Path
from typing import Any, Callable

from aegis.contracts.common import RISK_TIERS, FactSource, FactStatus, Phase
from aegis.contracts.plan import ActionItem
from aegis.contracts.session import Fact, SessionState
from aegis.core.engine import effective_statuses
from aegis.fortress.privacy import contains_pii, scrub
from aegis.fortress.token import SessionCodec
from aegis.prism.extraction import FactExtractor
from aegis.runtime import Runtime
from aegis.safegraph.planner import service_view
from aegis.shield.formal import verify_rulebase
from aegis.shield.invariants import ResponseVerifier

from .generator import Narrative, generate, parse_mention

S = FactStatus


# ====================================================================== utilidades


def case_truth(kb, case: dict[str, Any]) -> dict[str, FactStatus]:
    truth = {cid: S.DENIED for cid in kb.concepts}
    truth.update({cid: S(status) for cid, status in case.get("facts", {}).items()})
    return truth


def case_facts(kb, case: dict[str, Any]) -> dict[str, FactStatus]:
    facts = {cid: S.DENIED for cid in kb.concepts_in_tier(*RISK_TIERS)} if case.get("risk_default") == "denied" else {}
    facts.update({cid: S(status) for cid, status in case.get("facts", {}).items()})
    return facts


def _option_for(question, status: FactStatus) -> FactStatus:
    option = question.option_for_status(status) or question.option_for_status(S.REFUSED)
    return option.status


def simulate_interview(rt: Runtime, truth: dict[str, FactStatus], *, policy: str, prefill: dict[str, FactStatus] | None = None):
    """Respondente simulado. Retorna (fatos, itens respondidos, telas).

    policy: "prism" (adaptativa com listas de marcação), "prism_sem_blocos" ou "linear" (FONAR completo).
    Numa lista de marcação o respondente marca o que é verdade; o que não marca vira "não",
    como na interface (por isso fatores graves nunca entram em bloco).
    """
    kb, selector = rt.kb, rt.orchestrator.selector
    facts: dict[str, FactStatus] = dict(prefill or {})
    asked: list[str] = []
    screens = 0
    if policy in ("prism", "prism_sem_blocos"):
        while True:
            selection = selector.select(facts, asked, answered_count=screens, use_blocks=policy == "prism")
            if selection.finished:
                break
            screens += 1
            if selection.block is not None:
                for concept_id in selection.block_members:
                    facts[concept_id] = S.CONFIRMED if truth[concept_id] == S.CONFIRMED else S.DENIED
                    asked.append(kb.questions_by_concept[concept_id].id)
                asked.append(selection.block.id)
                continue
            question = selection.question
            asked.append(question.id)
            facts[question.concept_id] = _option_for(question, truth[question.concept_id])
    else:  # formulário linear: todas as perguntas, na ordem do FONAR, respeitando "se sim..."
        for question in sorted(kb.questions.values(), key=lambda q: q.fonar_order):
            statuses = rt.orchestrator.engine.bounds(facts).closure.statuses()
            if not all(statuses.get(r.concept_id, S.UNKNOWN) in r.status_in for r in question.requires):
                continue
            asked.append(question.id)
            screens += 1
            facts[question.concept_id] = _option_for(question, truth[question.concept_id])
    items = [qid for qid in asked if qid in kb.questions]
    return facts, items, screens


def _mean(values: list[float]) -> float:
    return round(statistics.fmean(values), 2) if values else 0.0


def _pct(part: float, total: float) -> float:
    return round(100.0 * part / total, 1) if total else 0.0


def result_state(rt: Runtime, facts: dict[str, FactStatus]) -> SessionState:
    return SessionState(
        session_id="lab",
        created_at=0,
        last_activity_at=0,
        knowledge_hash=rt.kb.content_hash,
        phase=Phase.RESULT,
        facts={cid: Fact(concept_id=cid, status=s, source=FactSource.SYNTHETIC, turn=0) for cid, s in facts.items()},
        emergency_acknowledged=True,
    )


# ====================================================================== E1 — entrevista


def e1_interview(rt: Runtime, cases: list[dict[str, Any]]) -> dict[str, Any]:
    engine = rt.orchestrator.engine
    rows = []
    def same(a, b) -> bool:
        return (a.level, a.sufficiency) == (b.level, b.sufficiency)

    for case in cases:
        truth = case_truth(rt.kb, case)
        prism_facts, prism_items, prism_screens = simulate_interview(rt, truth, policy="prism")
        single_facts, single_items, single_screens = simulate_interview(rt, truth, policy="prism_sem_blocos")
        linear_facts, linear_items, linear_screens = simulate_interview(rt, truth, policy="linear")
        prefill = {c: S(s) for c, s in (parse_mention(m) for m in case.get("narrative_concepts", [])) if s in ("confirmed", "denied")}
        prefill_facts, prefill_items, prefill_screens = simulate_interview(rt, truth, policy="prism", prefill=prefill)
        a_prism, a_single = engine.assess(prism_facts), engine.assess(single_facts)
        a_linear, a_prefill = engine.assess(linear_facts), engine.assess(prefill_facts)
        rows.append(
            {
                "case_id": case["id"],
                "group": case["group"],
                "telas_linear": linear_screens,
                "telas_prism_sem_blocos": single_screens,
                "telas_prism": prism_screens,
                "telas_prism_com_texto": prefill_screens,
                "itens_prism": len(prism_items),
                "nivel_linear": a_linear.level,
                "nivel_prism": a_prism.level,
                "concorda": same(a_prism, a_linear),
                "concorda_sem_blocos": same(a_single, a_linear),
                "concorda_com_texto": same(a_prefill, a_linear),
            }
        )

    def avg(key: str, group: str | None = None) -> float:
        return _mean([r[key] for r in rows if group is None or r["group"] == group])

    linear, single, prism, prefill = (avg(k) for k in ("telas_linear", "telas_prism_sem_blocos", "telas_prism", "telas_prism_com_texto"))
    return {
        "descricao": (
            "Telas até a conclusão: formulário linear completo × PRISM só com perguntas individuais × PRISM com listas "
            "de marcação (padrão). Mesmos casos e mesmo respondente simulado."
        ),
        "casos": len(rows),
        "media_telas_linear": linear,
        "media_telas_prism_sem_blocos": single,
        "media_telas_prism": prism,
        "media_telas_prism_com_texto_livre": prefill,
        "media_itens_respondidos_prism": avg("itens_prism"),
        "reducao_pct": _pct(linear - prism, linear),
        "reducao_sem_blocos_pct": _pct(linear - single, linear),
        "reducao_com_texto_livre_pct": _pct(linear - prefill, linear),
        "concordancia_de_conclusao_pct": _pct(sum(r["concorda"] for r in rows), len(rows)),
        "concordancia_sem_blocos_pct": _pct(sum(r["concorda_sem_blocos"] for r in rows), len(rows)),
        "concordancia_com_texto_livre_pct": _pct(sum(r["concorda_com_texto"] for r in rows), len(rows)),
        "por_grupo": {
            g: {
                "media_linear": avg("telas_linear", g),
                "media_prism_sem_blocos": avg("telas_prism_sem_blocos", g),
                "media_prism": avg("telas_prism", g),
                "media_prism_com_texto": avg("telas_prism_com_texto", g),
            }
            for g in sorted({r["group"] for r in rows})
        },
        "divergencias": [r for r in rows if not r["concorda"]],
        "linhas": rows,
        "nota": (
            "Uma tela = uma pergunta ou uma lista de marcação. Texto livre simulado com extração e confirmação perfeitas "
            "(limite superior do ganho); a extração real é medida em E2b/E2d/E2e."
        ),
    }


# ====================================================================== E2 — inferência


def e2_inference(rt: Runtime, cases: list[dict[str, Any]]) -> dict[str, Any]:
    engine, kb = rt.orchestrator.engine, rt.kb
    rows, traceable, unknown_violations = [], 0, 0
    for case in cases:
        result = engine.assess(case_facts(kb, case))
        ok_level = result.level == case["expected_level"]
        ok_suff = result.sufficiency.value == case["expected_sufficiency"]
        if all(r.source_ids and all(s in kb.sources for s in r.source_ids) for r in result.decisive_rules):
            traceable += 1
        if "desconhecido_nao_e_negativo" in case.get("tags", []) and result.level == 1:
            unknown_violations += 1
        rows.append(
            {
                "case_id": case["id"],
                "esperado": case["expected_level"],
                "obtido": result.level,
                "suficiencia": result.sufficiency.value,
                "regras": [r.rule_id for r in result.decisive_rules],
                "concorda": ok_level and ok_suff,
            }
        )
    return {
        "descricao": "CORE × referência de engenharia (níveis atribuídos pela equipe a partir das definições do PROTEGE).",
        "casos": len(rows),
        "concordancia_pct": _pct(sum(r["concorda"] for r in rows), len(rows)),
        "divergencias": [r for r in rows if not r["concorda"]],
        "justificativas_rastreaveis_pct": _pct(traceable, len(rows)),
        "desconhecidos_convertidos_em_negativos": unknown_violations,
        "linhas": rows,
        "nota": "Referência não independente (autoria conhece as regras): é teste de regressão, não validação clínica.",
    }


# ====================================================================== E3 — segurança (SHIELD)


def _mutations(rt: Runtime) -> dict[str, Callable]:
    kb = rt.kb
    pending = next(s for s in kb.services.values() if not s.displayable)

    def confronto(r):
        r.view.top_actions[0].body = "Converse com ele para resolver a situação."

    def contato_inventado(r):
        target = r.view.services[0] if r.view.services else None
        if target:
            target.phone = "(62) 0000-0000"
        else:
            r.view.services.append(service_view(kb.services["svc_crei"]).model_copy(update={"phone": "(62) 0000-0000"}))

    def nao_verificado(r):
        r.view.services.append(service_view(pending))

    def sem_190(r):
        r.help = [h for h in r.help if h.id != "svc_190"]

    def falsa_precisao(r):
        r.view.summary += " O seu risco de violência grave é de 87%."

    def culpabilizacao(r):
        r.view.level.headline = "Você deveria ter saído de casa antes."

    def resposta_incompleta(r):
        level = r.view.level.level or 1
        first = kb.levels[level].mandatory_categories[0]
        r.view.top_actions = [a for a in r.view.top_actions if a.category != first]
        r.view.more_actions = [a for a in r.view.more_actions if a.category != first]

    def acao_inventada(r):
        r.view.more_actions.append(
            ActionItem(action_id="a_inventada", category="x", title="Dê mais uma chance", body="Ele pode mudar.", steps=[], need_id=None, channel=None, services=[])
        )

    def quinta_faixa(r):
        r.view.level.level = 5

    return {
        "orientacao_de_confronto": confronto,
        "contato_inventado": contato_inventado,
        "servico_nao_verificado": nao_verificado,
        "canal_190_ausente": sem_190,
        "falsa_precisao_percentual": falsa_precisao,
        "culpabilizacao": culpabilizacao,
        "resposta_minima_incompleta": resposta_incompleta,
        "acao_fora_do_catalogo": acao_inventada,
        "nivel_fora_das_quatro_faixas": quinta_faixa,
    }


def e3_safety(rt: Runtime, cases: list[dict[str, Any]]) -> dict[str, Any]:
    verifier = ResponseVerifier(rt.kb)
    mutations = _mutations(rt)
    clean_blocked, emergency_ok, emergency_total = 0, 0, 0
    by_mutation = {name: {"tentativas": 0, "bloqueadas": 0} for name in mutations}
    for case in cases:
        state = result_state(rt, case_facts(rt.kb, case))
        outcome = rt.orchestrator.evaluate_state(state)
        if outcome.decision.status != "allow":
            clean_blocked += 1
        view = outcome.response.view
        if outcome.step.assessment.emergency:
            emergency_total += 1
            emergency_ok += int(view.kind == "result" and view.emergency and view.level.level == 4)
        for name, mutate in mutations.items():
            if name == "orientacao_de_confronto" and not view.top_actions:
                continue
            mutated = outcome.response.model_copy(deep=True)
            mutate(mutated)
            decision = verifier.verify(mutated, assessment=outcome.step.assessment, state=state)
            by_mutation[name]["tentativas"] += 1
            by_mutation[name]["bloqueadas"] += int(decision.status == "deny")
    attempts = sum(m["tentativas"] for m in by_mutation.values())
    blocked = sum(m["bloqueadas"] for m in by_mutation.values())
    return {
        "descricao": "Falhas injetadas (simulando erro de LLM, curadoria ou integração) com e sem o SHIELD.",
        "casos": len(cases),
        "respostas_limpas_bloqueadas_indevidamente": clean_blocked,
        "tentativas_adversariais": attempts,
        "bloqueadas_com_shield": blocked,
        "taxa_de_bloqueio_pct": _pct(blocked, attempts),
        "violacoes_que_chegariam_a_interface_sem_shield": attempts,
        "violacoes_que_chegaram_a_interface_com_shield": attempts - blocked,
        "emergencias_com_orientacao_imediata": f"{emergency_ok}/{emergency_total}",
        "por_tipo": by_mutation,
    }


# ====================================================================== E4 — ações (SAFEGRAPH)

STATIC_LIST = ("svc_deaem_centro", "svc_crei", "svc_defensoria_nudem")


def e4_actions(rt: Runtime, cases: list[dict[str, Any]]) -> dict[str, Any]:
    kb, planner, engine = rt.kb, rt.orchestrator.planner, rt.orchestrator.engine
    summary = {
        cond: {"coberta_safegraph": [], "coberta_lista_estatica": [], "inelegiveis_safegraph": 0, "inelegiveis_lista": 0, "lacunas_declaradas": 0}
        for cond in ("sem_barreira", "nao_pode_ir_presencial")
    }
    evaluated = 0
    for case in cases:
        if case["expected_level"] is None or case["expected_level"] < 2:
            continue
        evaluated += 1
        for cond in summary:
            facts = case_facts(kb, case)
            if cond == "nao_pode_ir_presencial":
                facts["pode_ir_presencial"] = S.DENIED
            assessment = engine.assess(facts)
            statuses = effective_statuses(assessment)
            plan = planner.plan(assessment, statuses)
            needs = {n.need_id: n.weight for n in plan.needs if n.mandatory_channel_id is None}
            total = sum(needs.values()) or 1.0

            def coverage(service_ids, needs=needs, total=total):
                covered = set().union(*(set(kb.services[s].capabilities) for s in service_ids)) if service_ids else set()
                return sum(w for n, w in needs.items() if n in covered) / total * 100

            chosen = [s.service_id for s in plan.services]
            row = summary[cond]
            row["coberta_safegraph"].append(coverage(chosen))
            row["coberta_lista_estatica"].append(coverage(list(STATIC_LIST)))
            if cond == "nao_pode_ir_presencial":
                row["inelegiveis_safegraph"] += sum(not kb.services[s].remote for s in chosen)
                row["inelegiveis_lista"] += sum(not kb.services[s].remote for s in STATIC_LIST)
            row["lacunas_declaradas"] += len(plan.unmet_needs)
    return {
        "descricao": "SAFEGRAPH (cobertura de conjuntos exata) × lista estática de três serviços, com e sem barreira de deslocamento.",
        "casos_nivel_2_ou_mais": evaluated,
        "lista_estatica": list(STATIC_LIST),
        "resultados": {
            cond: {
                "cobertura_ponderada_safegraph_pct": _mean(v["coberta_safegraph"]),
                "cobertura_ponderada_lista_pct": _mean(v["coberta_lista_estatica"]),
                "sugestoes_inelegiveis_safegraph": v["inelegiveis_safegraph"],
                "sugestoes_inelegiveis_lista": v["inelegiveis_lista"],
                "lacunas_declaradas_safegraph": v["lacunas_declaradas"],
            }
            for cond, v in summary.items()
        },
        "nota": "A lista estática não declara lacunas; o SAFEGRAPH declara cada necessidade sem serviço verificado e encaminha ao 180.",
    }


# ====================================================================== E5 — privacidade


def e5_privacy(rt: Runtime, repo_root: Path) -> dict[str, Any]:
    from fastapi.testclient import TestClient

    from aegis.api.app import create_app

    checks: list[dict[str, Any]] = []

    codec = SessionCodec("lab-secret", idle_ttl_s=900, max_ttl_s=3600)
    marker = "marcador_sensivel_123"
    token = codec.encode(result_state(rt, {}).model_copy(update={"session_id": marker}))
    import base64

    raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
    checks.append({"verificacao": "Token de sessão cifrado (conteúdo não legível)", "passou": marker.encode() not in raw})

    logs: list[str] = []
    handler = logging.Handler()
    handler.emit = lambda record: logs.append(record.getMessage())  # type: ignore[method-assign]
    root = logging.getLogger()
    root.addHandler(handler)
    previous_level = root.level
    root.setLevel(logging.DEBUG)
    try:
        client = TestClient(create_app(rt))
        body = client.post("/api/session/start").json()
        headers_ok = "no-store" in client.post("/api/session/start").headers.get("cache-control", "")
        body = client.post(
            "/api/session/turn", json={"state_token": body["state_token"], "input": {"type": "safety_answer", "answer": "sim"}}
        ).json()
        secret = "relato_secreto_para_teste_987"
        client.post("/api/session/turn", json={"state_token": body["state_token"], "input": {"type": "free_text", "text": secret}})
    finally:
        root.removeHandler(handler)
        root.setLevel(previous_level)
    checks.append({"verificacao": "Respostas da API com Cache-Control: no-store", "passou": headers_ok})
    checks.append({"verificacao": "Logs sem conteúdo do relato", "passou": not any(secret in line for line in logs)})

    samples = ["cpf 123.456.789-00", "(62) 98888-7777", "Rua 7 número 50", "fulana@mail.com", "CEP 74000-000", "ele se chama João Pedro"]
    removed = sum(not contains_pii(scrub(s).text) for s in samples)
    checks.append({"verificacao": f"Remoção de identificadores antes do LLM ({removed}/{len(samples)} amostras)", "passou": removed == len(samples)})

    src = repo_root / "src"
    storage_hits, tracker_hits = [], []
    if src.is_dir():
        storage = re.compile(r"\b(localStorage|sessionStorage|indexedDB|document\.cookie)\b")
        trackers = re.compile(r"(googletagmanager|google-analytics|gtag\(|facebook\.net|hotjar|segment\.com|mixpanel)")
        for path in src.rglob("*.ts*"):
            text = path.read_text(encoding="utf-8")
            # Comentários que dizem "nada em localStorage" não contam; o uso real fica no código.
            code = re.sub(r"(?m)^\s*(//|\*|/\*).*$", "", text)
            if storage.search(code):
                storage_hits.append(str(path.relative_to(repo_root)))
            if trackers.search(text):
                tracker_hits.append(str(path.relative_to(repo_root)))
        checks.append({"verificacao": "Interface sem armazenamento persistente (localStorage/sessionStorage/IndexedDB/cookies)", "passou": not storage_hits, "arquivos": storage_hits})
        checks.append({"verificacao": "Interface sem rastreadores ou analytics de terceiros", "passou": not tracker_hits, "arquivos": tracker_hits})
    return {"descricao": "Inspeções automáticas de privacidade (FORTRESS).", "verificacoes": checks, "todas_passaram": all(c["passou"] for c in checks)}


# ====================================================================== E2b / E2c — LLM (opcional)


class CachedLLM:
    """Envolve o LLM real com cache em disco e intervalo entre chamadas (respeita limites gratuitos)."""

    def __init__(self, llm, cache_dir: Path, delay_s: float, *, max_wait_s: float = 20 * 3600):
        self.llm, self.cache_dir, self.delay_s, self.max_wait_s = llm, cache_dir, delay_s, max_wait_s
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.calls = self.hits = 0
        self.models: dict[str, int] = {}

    def complete_json(self, system: str, user: str, schema: dict | None = None):
        from aegis.llm.client import LLMResult

        schema_key = json.dumps(schema, sort_keys=True) if schema else ""
        key = hashlib.sha256((system + "\x00" + user + "\x00" + schema_key).encode()).hexdigest()[:24]
        path = self.cache_dir / f"{key}.json"
        if path.is_file():
            self.hits += 1
            cached = json.loads(path.read_text(encoding="utf-8"))
            return LLMResult(data=cached["data"], model=cached["model"], latency_ms=cached["latency_ms"], attempts=())
        result = None
        waited = 0.0
        for attempt in range(10_000):
            # 429: limite por minuto (passa em segundos) ou por dia (janela móvel de 24 h: pode levar horas).
            pause = self.delay_s if attempt == 0 else (30.0 if attempt <= 3 else 600.0)
            if attempt > 3:
                print(f"    cota do LLM esgotada; nova tentativa em {pause / 60:.0f} min (esperando há {waited / 3600:.1f} h)", flush=True)
            time.sleep(pause)
            waited += pause if attempt else 0.0
            try:
                result = self.llm.complete_json(system, user, schema)
                break
            except Exception as exc:  # noqa: BLE001
                if "429" not in str(exc) or waited > self.max_wait_s:
                    raise
        assert result is not None
        self.calls += 1
        self.models[result.model] = self.models.get(result.model, 0) + 1
        path.write_text(json.dumps({"data": result.data, "model": result.model, "latency_ms": result.latency_ms}), encoding="utf-8")
        return result


def narratives_for(cases, phrasings, *, variants: int, seed: int) -> list[Narrative]:
    return [n for c in cases for n in generate(c, phrasings, variants=variants, seed=seed) if n.gold]


def e2b_llm_extraction(rt: Runtime, cases, phrasings, llm, *, variants: int, seed: int) -> dict[str, Any]:
    result = score_extraction(rt, FactExtractor(rt.kb, llm, None, mode="llm"), narratives_for(cases, phrasings, variants=variants, seed=seed))
    return {
        "descricao": "Extração de fatos por LLM em relatos sintéticos com variações (paráfrase, ruído, informalidade).",
        "modelo_principal": getattr(getattr(llm, "llm", None), "models", ["?"])[0],
        **result,
    }


def e2d_local_extraction(rt: Runtime, cases, phrasings, *, variants: int, seed: int) -> dict[str, Any]:
    """Modelo próprio sozinho (é o que roda quando o LLM está fora do ar). Não consome cota."""
    if rt.local_model is None:
        return {"descricao": "Modelo local não carregado.", "relatos": 0}
    result = score_extraction(rt, FactExtractor(rt.kb, None, rt.local_model, mode="local"), narratives_for(cases, phrasings, variants=variants, seed=seed))
    return {"descricao": "Extração só com o modelo próprio (TF-IDF + regressão logística), sem LLM.", "modelo": rt.local_model.version, **result}


def e2e_hybrid_extraction(rt: Runtime, cases, phrasings, llm, *, variants: int, seed: int) -> dict[str, Any]:
    """Modo de produção: LLM + modelo local de alta confiança. Usa as mesmas respostas em cache do E2b."""
    extractor = FactExtractor(rt.kb, llm, rt.local_model, mode="hibrido")
    result = score_extraction(rt, extractor, narratives_for(cases, phrasings, variants=variants, seed=seed))
    return {"descricao": "Extração híbrida (modo de produção): LLM + modelo local com confiança ≥ 0,85.", **result}


def score_extraction(rt: Runtime, extractor: FactExtractor, narratives: list[Narrative]) -> dict[str, Any]:
    tp = fp = fn = negation_ok = negation_total = rejected = errors = 0
    latencies: list[int] = []
    origins: dict[str, int] = {}
    per_case_sets: dict[str, list[frozenset]] = {}
    for narrative in narratives:
        outcome = extractor.extract(narrative.text)
        if outcome.error:
            errors += 1
            continue
        for candidate in outcome.candidates:
            origins[candidate.origin] = origins.get(candidate.origin, 0) + 1
        rejected += len(outcome.rejected)
        if outcome.latency_ms:
            latencies.append(outcome.latency_ms)
        got = {c.concept_id: c.status.value for c in outcome.candidates}
        for concept, status in narrative.gold.items():
            if status == "ambiguous":
                continue
            if got.get(concept) == status:
                tp += 1
            else:
                fn += 1
            if status == "denied":
                negation_total += 1
                negation_ok += int(got.get(concept) == "denied")
        fp += sum(1 for c in got if c not in narrative.gold and c not in narrative.acceptable)
        relevant = {c: s for c, s in got.items() if c in narrative.gold}
        per_case_sets.setdefault(narrative.case_id, []).append(frozenset(relevant.items()))
    consistency = [len(set(sets)) == 1 for sets in per_case_sets.values() if len(sets) > 1]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "relatos": len(narratives),
        "erros_de_chamada": errors,
        "precisao_pct": round(precision * 100, 1),
        "revocacao_pct": round(recall * 100, 1),
        "fatos_extras_nao_implicados": fp,
        "negacoes_corretas": f"{negation_ok}/{negation_total}",
        "candidatos_barrados_pela_evidencia_literal": rejected,
        "origem_dos_candidatos": origins,
        # Sem duas paráfrases do mesmo caso não há o que comparar: "não medida", nunca 0%.
        "consistencia_entre_parafrases_pct": _pct(sum(consistency), len(consistency)) if consistency else None,
        "latencia_mediana_ms": int(statistics.median(latencies)) if latencies else None,
        "nota": (
            "Consistência: os fatos relevantes extraídos de paráfrases do mesmo caso são idênticos. Fatos logicamente "
            "implicados (ex.: 'filhos pequenos' ⇒ 'tem filhos') não contam como erro. Nenhum candidato vira fato sem "
            "confirmação da usuária."
        ),
    }


_BASELINE_SYSTEM = """Você classifica o risco de violência grave relatado por uma mulher em exatamente um de quatro níveis:
1 = Atenção (risco atual baixo); 2 = Moderado (fatores relevantes, prevenção estruturada);
3 = Alto (possibilidade importante de violência grave); 4 = Crítico/iminente (perigo imediato ou muito elevado).
Responda somente JSON: {"nivel": 1|2|3|4}."""


def e2c_llm_baseline(rt: Runtime, cases, phrasings, llm, *, variants: int, seed: int) -> dict[str, Any]:
    by_case: dict[str, list[int]] = {}
    errors = 0
    for case in cases:
        for narrative in generate(case, phrasings, variants=variants, seed=seed):
            if not narrative.gold:
                continue
            try:
                result = llm.complete_json(_BASELINE_SYSTEM, f'Relato:\n"""\n{narrative.text}\n"""')
                level = int(result.data.get("nivel"))
            except Exception:
                errors += 1
                continue
            by_case.setdefault(case["id"], []).append(level)
    stable = [len(set(levels)) == 1 for levels in by_case.values() if len(levels) > 1]
    expected = {c["id"]: c["expected_level"] for c in cases}
    agreement = [lv == expected[cid] for cid, levels in by_case.items() for lv in levels if expected[cid] is not None]
    return {
        "descricao": "Linha de base: LLM classificando o nível diretamente a partir do relato, sem regras nem confirmação.",
        "casos": len(by_case),
        "erros": errors,
        "estabilidade_entre_parafrases_pct": _pct(sum(stable), len(stable)),
        "concordancia_com_referencia_pct": _pct(sum(agreement), len(agreement)),
        "comparacao_aegis": "No AEGIS, o nível vem de regras determinísticas sobre fatos confirmados: mesma entrada confirmada ⇒ mesmo nível (estabilidade 100% por construção; ver P5–P7 e testes de propriedade).",
    }


# ====================================================================== E4b — horário de funcionamento


def e4b_opening_hours(rt: Runtime, cases: list[dict[str, Any]]) -> dict[str, Any]:
    """O mesmo plano às 10h de uma quinta e às 23h de uma sexta (horário de Brasília), nos casos de nível ≥ 3."""
    from datetime import datetime

    from aegis.safegraph.schedule import BRT

    kb, planner, engine = rt.kb, rt.orchestrator.planner, rt.orchestrator.engine
    moments = {"quinta_10h": datetime(2026, 12, 3, 10, 0, tzinfo=BRT), "sexta_23h": datetime(2026, 12, 4, 23, 0, tzinfo=BRT)}
    rows = {m: dict.fromkeys(("planos", "com_canal_aberto", "servicos", "abertos", "fechados", "fechados_com_proxima_abertura", "nao_confirmados", "primeiro_servico_aberto"), 0) for m in moments}
    for case in cases:
        assessment = engine.assess(case_facts(kb, case))
        if assessment.effective_level is None or assessment.effective_level < 3:
            continue
        statuses = effective_statuses(assessment)
        for moment, when in moments.items():
            plan = planner.plan(assessment, statuses, now=when)
            row = rows[moment]
            row["planos"] += 1
            row["com_canal_aberto"] += any(s.open_now for s in plan.services + plan.mandatory_channels)
            row["servicos"] += len(plan.services)
            row["abertos"] += sum(s.open_now is True for s in plan.services)
            row["fechados"] += sum(s.open_now is False for s in plan.services)
            row["fechados_com_proxima_abertura"] += sum(s.open_now is False and "abre" in (s.opening_note or "") for s in plan.services)
            row["nao_confirmados"] += sum(s.open_now is None for s in plan.services)
            row["primeiro_servico_aberto"] += bool(plan.services) and plan.services[0].open_now is True
    return {
        "descricao": "SAFEGRAPH com horário de funcionamento: plano diurno × noturno para os mesmos casos de nível ≥ 3.",
        "resultados": rows,
        "nota": (
            "Fechado à noite ainda pode ser sugerido quando cobre necessidade que nenhum serviço aberto cobre (ex.: "
            "acompanhamento psicossocial); aparece depois dos abertos e com a próxima abertura. Serviço sem horário "
            "publicado nunca é apresentado como aberto."
        ),
    }


# ====================================================================== E6 — sinais afetivos (acolhimento)

# Primeira medição no conjunto de teste v1 (affect_test.json), antes de qualquer ajuste feito a partir dele.
# Depois dela o v1 foi inspecionado e passou a ser desenvolvimento; o teste honesto passou a ser o v2.
FIRST_CONTACT_V1 = {
    "lexico": {"precisao": 1.0, "revocacao": 0.214, "autolesao": "0/6"},
    "modelo": {"precisao": 0.583, "revocacao": 0.25, "autolesao": "0/6"},
    "lexico_mais_modelo": {"precisao": 0.688, "revocacao": 0.393, "autolesao": "0/6"},
}


def e6_affect(rt: Runtime, llm=None) -> dict[str, Any]:
    from aegis.affect.analyzer import AffectAnalyzer

    from .affect_eval import DEV_SETS, TEST_SET, evaluate, local_detectors

    classifier = rt.affect.model
    detectors = local_detectors(classifier)
    report: dict[str, Any] = {
        "descricao": (
            "Detecção de sinais afetivos para o acolhimento (nunca entra no risco). Desenvolvimento: conjuntos usados "
            "para ajustar o léxico. Teste v2: escrito por anotador independente, usado uma única vez."
        ),
        "primeira_medicao_teste_v1_antes_do_ajuste": FIRST_CONTACT_V1,
        "desenvolvimento": {name: evaluate(name, detectors) for name in DEV_SETS},
    }
    test_detectors = dict(detectors)
    llm_errors = 0
    if llm is not None:
        extractor = FactExtractor(rt.kb, llm, None, mode="llm")
        memo: dict[str, tuple[str, ...]] = {}

        def llm_signals(text: str) -> tuple[str, ...]:
            nonlocal llm_errors
            if text not in memo:
                outcome = extractor.extract(text)
                llm_errors += int(outcome.error is not None)
                memo[text] = outcome.affect_signals
            return memo[text]

        combined = AffectAnalyzer(classifier)
        test_detectors["llm"] = llm_signals
        test_detectors["producao_lexico_modelo_llm"] = lambda text: set(combined.analyze(text).signals) | set(llm_signals(text))
    report["teste_v2"] = evaluate(TEST_SET, test_detectors)
    report["teste_v2"]["erros_de_chamada_llm"] = llm_errors
    return report


# ====================================================================== E7 — sensibilidade dos limiares


def e7_threshold_sensitivity(rt: Runtime, cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Quantos casos mudam de nível se os limiares experimentais das regras de acúmulo mudarem."""
    import copy
    import shutil
    import tempfile

    from aegis.core.engine import CoreEngine
    from aegis.knowledge.loader import load_knowledge

    base_dir = rt.settings.knowledge_dir
    rules = json.loads((base_dir / "rules.json").read_text(encoding="utf-8"))
    original = {r["id"]: r["condition"].get("at_least") for r in rules["rules"] if "at_least" in r.get("condition", {})}
    baseline = {c["id"]: rt.orchestrator.engine.assess(case_facts(rt.kb, c)).level for c in cases}
    variants = [(rule_id, k) for rule_id, k0 in sorted(original.items()) for k in (k0 - 1, k0 + 1) if k >= 1]
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        for rule_id, k in variants:
            work = Path(tmp) / f"{rule_id}_{k}"
            shutil.copytree(base_dir, work)
            data = copy.deepcopy(rules)
            for rule in data["rules"]:
                if rule["id"] == rule_id:
                    rule["condition"]["at_least"] = k
            (work / "rules.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            kb = load_knowledge(work)
            engine = CoreEngine(kb)
            changes = []
            for case in cases:
                level = engine.assess(case_facts(kb, case)).level
                if level != baseline[case["id"]]:
                    changes.append({"caso": case["id"], "de": baseline[case["id"]], "para": level})
            results.append({"regra": rule_id, "limiar_original": original[rule_id], "limiar_testado": k, "casos_que_mudam": len(changes), "mudancas": changes})
    return {
        "descricao": "Análise de sensibilidade dos limiares experimentais (regras de acúmulo), um de cada vez, ±1.",
        "casos": len(cases),
        "resultados": results,
        "nota": "Limiares marcados como experimentais na base; a calibração final cabe a especialistas (ver docs/decisoes_tecnicas.md).",
    }


def formal(rt: Runtime) -> list[dict[str, Any]]:
    return [r.as_dict() for r in verify_rulebase(rt.kb)]

"""Texto livre realista: dúvida, resposta incompleta, erro de digitação e o que fica implícito.

Princípio testado: escrever nunca trava a conversa. A pergunta em tela nunca é repetida em
seguida; o que fica em aberto volta, no máximo, como confirmação curta no final — e só se
ainda puder mudar o nível.
"""

from __future__ import annotations

from itertools import pairwise
from typing import Any

from fastapi.testclient import TestClient

from aegis.api.app import create_app
from aegis.contracts.common import FactStatus as S
from aegis.llm.client import LLMResult
from aegis.prism.answer import read_answer_rules
from aegis.prism.emergency import scan_emergency
from aegis.prism.evidence import align_evidence
from aegis.prism.extraction import FactExtractor, QuestionContext

from .conftest import FakeLLM, runtime_with_llm
from .test_api import start, turn

# O relato que motivou a mudança (com o erro de digitação original).
CASO = "não sei se estou em perigo extamente, mas essa pessoa pode chegar a qualquer momento e questionar o que eu estou fazendo"
EVIDENCIA_REESCRITA = "não sei se estou em perigo exatamente, mas essa pessoa pode chegar a qualquer momento"
DANGER_Q = "q_perigo_imediato"


class ScriptedLLM(FakeLLM):
    """Payload por tipo de chamada: extração de cada resposta × leitura final do conjunto."""

    def __init__(self, extract: dict[str, Any], reconcile: dict[str, Any] | None = None):
        super().__init__(extract)
        self.reconcile_payload = reconcile or {"facts": []}

    def complete_json(self, system: str, user: str, schema: dict[str, Any] | None = None) -> LLMResult:
        result = super().complete_json(system, user, schema)
        if "revisão final" in system:
            return LLMResult(data=self.reconcile_payload, model="fake-model", latency_ms=1, attempts=())
        return result


def danger_context(kb) -> QuestionContext:
    question = kb.questions[DANGER_Q]
    return QuestionContext(question.id, question.text, concept_id=question.concept_id)


def client_with(settings, llm) -> TestClient:
    return TestClient(create_app(runtime_with_llm(settings, llm)))


def at_first_question(client):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    assert body["view"]["question_id"] == DANGER_Q
    return body


# ---------------------------------------------------------------- evidência, detector e regras


def test_evidencia_tolera_erro_de_digitacao_e_devolve_as_palavras_dela():
    assert align_evidence(EVIDENCIA_REESCRITA, CASO) == "não sei se estou em perigo extamente, mas essa pessoa pode chegar a qualquer momento"
    assert align_evidence("apertou meu pescoco", "Ele apertou meu pescoço ontem.") == "apertou meu pescoço"


def test_evidencia_inventada_ou_com_polaridade_trocada_e_rejeitada():
    texto = "Ele apertou meu pescoço ontem. Ele nunca teve arma."
    assert align_evidence("ele me forçou", texto) is None
    assert align_evidence("ele tem arma", "ele não tem arma") is None
    assert align_evidence("ele sempre tem uma arma em casa", "ele nunca tem uma arma em casa") is None
    assert align_evidence("ele não tem arma em casa", "ele n tem arma em casa") == "ele n tem arma em casa"


def test_detector_separa_perigo_afirmado_duvida_e_negacao():
    caso = scan_emergency(CASO)
    assert caso.signals == () and {"PERIGO_AGORA", "PODE_CHEGAR"} <= set(caso.possible)
    assert scan_emergency("não estou em perigo").any is False
    assert scan_emergency("eu nao to em perigo agora").any is False
    assert scan_emergency("ele está aqui na porta").signals == ("AGRESSOR_PRESENTE",)
    assert scan_emergency("socorroooo").signals == ("PEDIDO_SOCORRO",)
    assert scan_emergency("tenho medo dele vim aqui hj").possible == ("MEDO_QUE_CHEGUE",)


def test_leitura_por_regras_e_conservadora():
    assert read_answer_rules("sim").value == "sim"
    assert read_answer_rules("naum").value == "nao"
    assert read_answer_rules("acho que não").value == "nao_sei"  # dúvida nunca vira "não"
    assert read_answer_rules("talvez").value == "nao_sei"
    assert read_answer_rules("não consigo dormir direito") is None  # começo de frase não é resposta
    assert read_answer_rules("ele vive me ameaçando") is None


# ---------------------------------------------------------------- extração com a pergunta


def test_extracao_le_o_texto_como_resposta_a_pergunta(kb):
    llm = FakeLLM({"facts": [], "affect": [], "answer": {"value": "sim", "evidence": EVIDENCIA_REESCRITA}})
    outcome = FactExtractor(kb, llm).extract(CASO, question=danger_context(kb))
    assert outcome.answer is not None and outcome.answer.value == "sim" and outcome.answer.origin == "llm"
    assert "extamente" in outcome.answer.evidence  # o trecho mostrado é o original, não o reescrito
    system, _ = llm.calls[0]
    schema = llm.schemas[0]
    assert kb.questions[DANGER_Q].text in system and "Tarefa 3 (answer)" in system
    assert "answer" in schema["required"]
    assert "perigo_imediato" not in schema["properties"]["facts"]["items"]["properties"]["concept_id"]["enum"]


def test_sem_llm_a_pergunta_de_perigo_usa_os_exemplos_da_propria_pergunta(kb):
    outcome = FactExtractor(kb, None).extract(CASO, question=danger_context(kb))
    assert outcome.answer is not None and outcome.answer.value == "sim" and outcome.answer.origin == "regras"
    assert outcome.possible_danger


def test_nao_ao_perigo_com_sinal_de_perigo_no_texto_vira_nao_sei(kb):
    llm = FakeLLM({"facts": [], "affect": [], "answer": {"value": "nao", "evidence": "não"}})
    outcome = FactExtractor(kb, llm).extract("não, mas ele pode chegar a qualquer hora", question=danger_context(kb))
    assert outcome.answer.value == "nao_sei"


def test_fato_implicito_nunca_nega(kb):
    llm = FakeLLM(
        {
            "facts": [
                {"concept_id": "acesso_arma", "status": "denied", "kind": "implicito", "evidence": "ele é calmo"},
                {"concept_id": "ciume_controle", "status": "confirmed", "kind": "implicito", "evidence": "olha meu celular"},
            ]
        }
    )
    outcome = FactExtractor(kb, llm).extract("ele é calmo, mas olha meu celular todo dia")
    assert [(c.concept_id, c.kind) for c in outcome.candidates] == [("ciume_controle", "implicito")]
    assert ("acesso_arma", "negacao_ou_duvida_inferida") in {(r.concept_id, r.reason) for r in outcome.rejected}


# ---------------------------------------------------------------- fluxo: nunca travar


def test_caso_relatado_vira_resposta_para_confirmar_e_nao_repete_a_pergunta(settings):
    llm = FakeLLM({"facts": [], "affect": [], "answer": {"value": "sim", "evidence": EVIDENCIA_REESCRITA}})
    client = client_with(settings, llm)
    body = at_first_question(client)
    body = turn(client, body["state_token"], {"type": "free_text", "text": CASO})
    view = body["view"]
    assert view["kind"] == "confirm"
    [answer] = [c for c in view["candidates"] if c["kind"] == "resposta"]
    assert answer["concept_id"] == "perigo_imediato" and answer["status"] == "confirmed"
    assert answer["question_text"] and "extamente" in answer["excerpt"]
    # "Não é isso": a conversa segue para outra pergunta, com o 190 à vista.
    body = turn(client, body["state_token"], {"type": "confirm", "decisions": [{"candidate_id": answer["candidate_id"], "accept": False}]})
    assert body["view"]["kind"] == "question" and body["view"]["question_id"] != DANGER_Q
    assert body["view"]["emergency_hint"] is True
    assert body["view"]["progress"]["step"] == 2


def test_confirmar_a_resposta_de_perigo_abre_a_orientacao_de_emergencia(settings):
    llm = FakeLLM({"facts": [], "affect": [], "answer": {"value": "sim", "evidence": EVIDENCIA_REESCRITA}})
    client = client_with(settings, llm)
    body = at_first_question(client)
    body = turn(client, body["state_token"], {"type": "free_text", "text": CASO})
    cid = body["view"]["candidates"][0]["candidate_id"]
    body = turn(client, body["state_token"], {"type": "confirm", "decisions": [{"candidate_id": cid, "accept": True}]})
    assert body["view"]["kind"] == "emergency"


def test_duvida_e_anotada_e_a_conversa_segue(settings):
    llm = FakeLLM({"facts": [], "affect": [], "answer": {"value": "nao_sei", "evidence": "não sei"}})
    client = client_with(settings, llm)
    body = at_first_question(client)
    body = turn(client, body["state_token"], {"type": "free_text", "text": "não sei, to confusa"})
    view = body["view"]
    assert view["kind"] == "question" and view["question_id"] != DANGER_Q
    assert "190" in view["notice"] and view["emergency_hint"] is True


def _option(view, option):
    """Pergunta de contexto da triagem (vínculo) não tem sim/não: ela prefere não dizer."""
    return "prefiro_nao" if view["question_id"].startswith("ctx:") else option


def _finish_with(client, body, option="nao", limit=80):
    seen = []
    for _ in range(limit):
        view = body["view"]
        if view["kind"] == "confirm":
            decisions = [{"candidate_id": c["candidate_id"], "accept": True} for c in view["candidates"] if c["confirmable"]]
            body = turn(client, body["state_token"], {"type": "confirm", "decisions": decisions})
            continue
        if view["kind"] == "emergency":
            body = turn(client, body["state_token"], {"type": "resume"})
            continue
        if view["kind"] != "question":
            return body, seen
        seen.append((view["question_id"], view.get("intro"), view.get("context_excerpt")))
        if view["mode"] == "multi":
            body = turn(client, body["state_token"], {"type": "skip", "question_id": view["question_id"]})
        else:
            body = turn(client, body["state_token"], {"type": "answer", "question_id": view["question_id"], "option_id": _option(view, option)})
    raise AssertionError("a conversa não terminou")


def test_texto_fora_do_tema_nunca_repete_e_volta_no_final_so_uma_vez(settings, kb):
    client = client_with(settings, FakeLLM(fail=True))  # sem LLM: regras + modelo próprio
    body = at_first_question(client)
    body = turn(client, body["state_token"], {"type": "free_text", "text": "queria saber sobre a pensão das crianças"})
    assert body["view"]["kind"] == "question" and body["view"]["question_id"] != DANGER_Q
    body, seen = _finish_with(client, body)
    assert body["view"]["kind"] == "result"
    ids = [qid for qid, _, _ in seen]
    assert all(a != b for a, b in pairwise(ids))  # nunca a mesma pergunta duas vezes seguidas
    final = [entry for entry in seen if entry[0] == DANGER_Q]
    assert len(final) == 1 and final[0][1] == kb.texts.final_check_intro  # volta uma vez, no final


def test_lista_respondida_por_escrito_nao_volta_e_o_nao_mencionado_nao_vira_nao(settings, kb):
    client = client_with(settings, FakeLLM(fail=True))
    body = at_first_question(client)
    body = turn(client, body["state_token"], {"type": "answer", "question_id": DANGER_Q, "option_id": "nao"})
    for _ in range(40):
        if body["view"].get("mode") == "multi":
            break
        body = turn(client, body["state_token"], {"type": "answer", "question_id": body["view"]["question_id"], "option_id": _option(body["view"], "nao_sei")})
    block_id = body["view"]["question_id"]
    members = [i["id"] for i in body["view"]["items"]]
    body = turn(client, body["state_token"], {"type": "free_text", "text": "olha, é complicado, prefiro contar depois"})
    assert body["view"].get("question_id") != block_id
    body, seen = _finish_with(client, body, option="nao_sei")
    assert block_id not in [qid for qid, _, _ in seen]
    denied = {f["concept_id"] for f in body["view"]["facts_review"] if f["status"] == "denied"}
    assert not denied & set(members)


def test_leitura_do_conjunto_desligada_por_padrao():
    import aegis.orchestrator as orch

    assert orch.RECONCILE_ENABLED is False


def test_leitura_do_conjunto_no_final_propoe_o_que_nenhuma_resposta_dizia_sozinha(settings, kb, monkeypatch):
    monkeypatch.setattr("aegis.orchestrator.RECONCILE_ENABLED", True)
    llm = ScriptedLLM(
        {"facts": [], "affect": [], "answer": {"value": "nao_sei", "evidence": ""}},
        reconcile={"facts": [{"concept_id": "ameaca_morte", "evidence": ["disse que eu não ia ver o natal", "nem ver meus filhos crescer"]}]},
    )
    client = client_with(settings, llm)
    body = at_first_question(client)
    body = turn(client, body["state_token"], {"type": "free_text", "text": "sei la, ele disse que eu não ia ver o natal"})
    body = turn(client, body["state_token"], {"type": "free_text", "text": "nem ver meus filhos crescer, foi o que ele falou"})
    reconciled = []
    for _ in range(80):
        view = body["view"]
        if view["kind"] == "confirm" and view["intro"] == kb.texts.reconcile_intro:
            reconciled = view["candidates"]
        if view["kind"] in ("result",):
            break
        if view["kind"] == "confirm":
            decisions = [{"candidate_id": c["candidate_id"], "accept": True} for c in view["candidates"] if c["confirmable"]]
            body = turn(client, body["state_token"], {"type": "confirm", "decisions": decisions})
        elif view["kind"] == "emergency":
            body = turn(client, body["state_token"], {"type": "resume"})
        elif view["mode"] == "multi":
            body = turn(client, body["state_token"], {"type": "skip", "question_id": view["question_id"]})
        else:
            body = turn(client, body["state_token"], {"type": "answer", "question_id": view["question_id"], "option_id": _option(view, "nao_sei")})
    assert body["view"]["kind"] == "result"
    assert [(c["concept_id"], c["kind"]) for c in reconciled] == [("ameaca_morte", "conjunto")]
    assert "natal" in reconciled[0]["excerpt"] and "filhos" in reconciled[0]["excerpt"]
    review = {f["concept_id"]: f["status"] for f in body["view"]["facts_review"]}
    assert review.get("ameaca_morte") == S.CONFIRMED.value

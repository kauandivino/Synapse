import dataclasses
import logging
import re

from fastapi.testclient import TestClient

from aegis.api.app import create_app

from .conftest import FakeLLM, runtime_with_llm


def start(client):
    response = client.post("/api/session/start")
    assert response.status_code == 200
    return response.json()


def turn(client, token, payload, status=200):
    response = client.post("/api/session/turn", json={"state_token": token, "input": payload})
    assert response.status_code == status, response.text
    return response.json()


def answer_view(client, body, truth, kb):
    """Responde a pergunta individual ou a lista de marcação atual conforme a 'verdade' do caso."""
    view = body["view"]
    if view.get("mode") == "multi":
        selected = [item["id"] for item in view["items"] if truth.get(item["id"]) == "sim"]
        choice = "selecionados" if selected else "nenhuma"
        payload = {"type": "block_answer", "block_id": view["question_id"], "choice": choice, "selected": selected}
    elif view["question_id"].startswith("ctx:"):
        # Pergunta de contexto da triagem (vínculo): por padrão ela prefere não dizer (nada deixa de se aplicar).
        variable = view["question_id"].removeprefix("ctx:")
        payload = {"type": "answer", "question_id": view["question_id"], "option_id": truth.get(variable, "prefiro_nao")}
    else:
        concept = kb.questions[view["question_id"]].concept_id
        payload = {"type": "answer", "question_id": view["question_id"], "option_id": truth.get(concept, "nao")}
    return turn(client, body["state_token"], payload)


def answer_until_result(client, body, truth, kb, limit=60):
    for _ in range(limit):
        if body["view"]["kind"] != "question":
            return body
        body = answer_view(client, body, truth, kb)
    raise AssertionError("entrevista não terminou")


def test_jornada_completa_ate_resultado(client, runtime):
    body = start(client)
    assert body["view"]["kind"] == "safety_check"
    assert {h["phone"] for h in body["help"]} >= {"190", "180"}
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    assert body["view"]["question_id"] == "q_perigo_imediato"
    result = answer_until_result(client, body, {"estrangulamento": "sim"}, runtime.kb)
    view = result["view"]
    assert view["kind"] == "result" and view["level"]["level"] == 3
    assert result["meta"]["safety_status"] == "allow"
    assert 1 <= len(view["top_actions"]) <= 3
    assert view["services"], "serviços verificados de Goiânia devem aparecer"


def test_perigo_imediato_leva_a_emergencia_e_depois_ao_resultado(client, runtime):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = turn(client, body["state_token"], {"type": "answer", "question_id": "q_perigo_imediato", "option_id": "sim"})
    assert body["view"]["kind"] == "emergency"
    body = turn(client, body["state_token"], {"type": "resume"})
    assert body["view"]["kind"] == "result" and body["view"]["level"]["level"] == 4 and body["view"]["emergency"]


def test_botao_de_emergencia_funciona_em_qualquer_fase(client):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "emergency"})
    assert body["view"]["kind"] == "emergency"
    body = turn(client, body["state_token"], {"type": "resume"})
    assert body["view"]["kind"] == "safety_check"


def test_dispositivo_inseguro(client):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "nao"})
    assert body["view"]["kind"] == "device_unsafe"
    body = turn(client, body["state_token"], {"type": "continue_anyway"})
    assert body["view"]["kind"] == "question" and body["view"]["privacy_tips"]


def test_pular_pergunta_e_ver_resultado_incompleto(client):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = turn(client, body["state_token"], {"type": "skip", "question_id": "q_perigo_imediato"})
    body = turn(client, body["state_token"], {"type": "finish"})
    view = body["view"]
    assert view["kind"] == "result" and view["level"]["level"] is None
    assert view["sufficiency"] == "insuficiente" and view["can_continue"]


def test_correcao_no_resultado(client, runtime):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    result = answer_until_result(client, body, {"estrangulamento": "sim"}, runtime.kb)
    corrected = turn(client, result["state_token"], {"type": "correct", "concept_id": "estrangulamento", "option_id": "nao"})
    # Perguntas que antes não mudavam o nível agora importam: sem conclusão artificial.
    view = corrected["view"]
    assert view["kind"] == "result" and view["level"]["level"] is None and view["can_continue"]
    body = turn(client, corrected["state_token"], {"type": "continue_interview"})
    final = answer_until_result(client, body, {}, runtime.kb)
    assert final["view"]["level"]["level"] == 1 and final["view"]["sufficiency"] == "adequada"


def test_resposta_fora_de_contexto_nao_quebra(client):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    again = turn(client, body["state_token"], {"type": "answer", "question_id": "q_acesso_arma", "option_id": "sim"})
    assert again["view"]["question_id"] == "q_perigo_imediato"


def test_token_adulterado_vira_sessao_expirada(client):
    body = start(client)
    token = body["state_token"]
    bad = token[:-6] + "abcdef"
    response = turn(client, bad, {"type": "safety_answer", "answer": "sim"})
    assert response["view"]["kind"] == "expired" and response["state_token"] is None
    assert {h["phone"] for h in response["help"]} >= {"190", "180"}


def test_validacao_nao_ecoa_conteudo(client):
    secret = "relato-sigiloso-xyz "
    payload = {"state_token": "x" * 20, "input": {"type": "free_text", "text": secret * 400}}  # acima do limite
    response = client.post("/api/session/turn", json=payload)
    assert response.status_code == 422
    assert response.json()["error"] == "entrada_invalida"
    assert "relato-sigiloso" not in response.text  # o FastAPI padrão ecoaria a entrada


def test_cabecalhos_de_seguranca(client):
    response = client.get("/api/health")
    for header in ("cache-control", "referrer-policy", "x-content-type-options", "content-security-policy"):
        assert header in response.headers
    assert "no-store" in response.headers["cache-control"]


def test_corpo_grande_demais_e_rejeitado(client):
    response = client.post("/api/session/turn", content=b"x" * 70_000, headers={"content-type": "application/json"})
    assert response.status_code == 413


def test_texto_livre_com_confirmacao(settings):
    llm = FakeLLM(
        {"facts": [{"concept_id": "estrangulamento", "status": "confirmed", "evidence": "apertou meu pescoço"}]}
    )
    runtime = runtime_with_llm(settings, llm)
    client = TestClient(create_app(runtime))
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = turn(client, body["state_token"], {"type": "free_text", "text": "Ontem ele apertou meu pescoço."})
    assert body["view"]["kind"] == "confirm"
    candidate = body["view"]["candidates"][0]
    assert candidate["concept_id"] == "estrangulamento" and candidate["confirmable"]
    body = turn(client, body["state_token"], {"type": "confirm", "decisions": [{"candidate_id": candidate["candidate_id"], "accept": True}]})
    assert body["view"]["kind"] == "question"
    assert body["view"]["acknowledgement"]  # validação acolhedora após relato sensível


def test_texto_livre_rejeitado_nao_vira_fato(settings):
    llm = FakeLLM({"facts": [{"concept_id": "estrangulamento", "status": "confirmed", "evidence": "apertou meu pescoço"}]})
    runtime = runtime_with_llm(settings, llm)
    client = TestClient(create_app(runtime))
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = turn(client, body["state_token"], {"type": "free_text", "text": "ele apertou meu pescoço"})
    cid = body["view"]["candidates"][0]["candidate_id"]
    body = turn(client, body["state_token"], {"type": "confirm", "decisions": [{"candidate_id": cid, "accept": False}]})
    body = turn(client, body["state_token"], {"type": "finish"})
    assert body["view"]["level"]["level"] is None  # nada confirmado: sem conclusão


def test_llm_fora_do_ar_mantem_fluxo(settings):
    runtime = runtime_with_llm(settings, FakeLLM(fail=True))
    client = TestClient(create_app(runtime))
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = turn(client, body["state_token"], {"type": "free_text", "text": "ele me bateu"})
    assert body["view"]["kind"] == "question" and body["view"]["notice"]


def test_logs_nao_contem_relato(settings, caplog):
    runtime = runtime_with_llm(settings, FakeLLM({"facts": []}))
    client = TestClient(create_app(runtime))
    secret_text = "frase-secreta-do-relato-987"
    with caplog.at_level(logging.DEBUG):
        body = start(client)
        body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
        turn(client, body["state_token"], {"type": "free_text", "text": secret_text})
    assert secret_text not in caplog.text


def test_modo_demo_exige_codigo_quando_configurado(settings):
    protected = dataclasses.replace(settings, demo_access_code="codigo-banca")
    client = TestClient(create_app(runtime_with_llm(protected, FakeLLM())))
    assert client.get("/api/demo/cases").status_code == 401
    ok = client.get("/api/demo/cases", headers={"x-demo-key": "codigo-banca"})
    assert ok.status_code == 200 and len(ok.json()["cases"]) == 40


def test_modo_demo_avalia_caso_com_trilha_e_shield(client):
    body = client.post("/api/demo/assess", json={"case_id": "C32"}).json()
    assert body["assessment"]["level"] == 4
    assert body["shield"]["status"] == "allow"
    assert body["view_kind"] == "result"


def test_help_independe_da_sessao(client):
    body = client.get("/api/help").json()
    assert {c["phone"] for c in body["channels"]} >= {"190", "180"}
    assert all(s["service_id"] not in ("svc_creas", "svc_cora_coralina") for s in body["services"])


def _first_block(client, runtime):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    for _ in range(40):
        if body["view"]["kind"] == "question" and body["view"].get("mode") == "multi":
            return body
        body = answer_view(client, body, {}, runtime.kb)
    raise AssertionError("nenhuma lista de marcação apareceu")


def test_lista_de_marcacao_prefiro_nao_registra_recusa(client, runtime):
    body = _first_block(client, runtime)
    block_id = body["view"]["question_id"]
    members = [item["id"] for item in body["view"]["items"]]
    body = turn(client, body["state_token"], {"type": "block_answer", "block_id": block_id, "choice": "prefiro_nao", "selected": []})
    body = answer_until_result(client, body, {}, runtime.kb)
    summary = body["view"]["professional_summary"]
    answers = [item["answer"] for section in summary["sections"] for item in section["items"]]
    assert any(a.startswith("Prefere não responder") for a in answers), answers
    assert members


def test_resumo_para_profissional_segue_blocos_do_fonar(client, runtime):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    result = answer_until_result(client, body, {"estrangulamento": "sim", "acesso_arma": "sim"}, runtime.kb)
    summary = result["view"]["professional_summary"]
    titles = [section["title"] for section in summary["sections"]]
    assert titles and all(title for title in titles)
    labels = [item["label"] for section in summary["sections"] for item in section["items"]]
    referenced = [label for label in labels if "(item" in label]
    assert referenced and all(re.search(r"\(item [\d.]+\)$", label) for label in referenced), referenced
    assert "nível" in summary["level_text"]
    assert result["view"]["decisive_factors"], "fatores decisivos devem aparecer no resultado"

from aegis.contracts.common import FactStatus as S
from aegis.prism.extraction import FactExtractor

from .conftest import FakeLLM

TEXT = "Ele apertou meu pescoço ontem. Ele nunca teve arma. Meu telefone é (62) 99999-1234."


def extractor(kb, payload=None, fail=False):
    return FactExtractor(kb, FakeLLM(payload, fail=fail))


def test_aceita_fato_com_evidencia_literal(kb):
    ex = extractor(
        kb,
        {
            "facts": [
                {"concept_id": "estrangulamento", "status": "confirmed", "evidence": "apertou meu pescoço"},
                {"concept_id": "acesso_arma", "status": "denied", "evidence": "Ele nunca teve arma"},
            ]
        },
    )
    outcome = ex.extract(TEXT)
    assert {(c.concept_id, c.status) for c in outcome.candidates} == {
        ("estrangulamento", S.CONFIRMED),
        ("acesso_arma", S.DENIED),
    }


def test_rejeita_evidencia_inventada(kb):
    ex = extractor(kb, {"facts": [{"concept_id": "violencia_sexual", "status": "confirmed", "evidence": "ele me forçou"}]})
    outcome = ex.extract(TEXT)
    assert outcome.candidates == []
    assert outcome.rejected[0].reason == "evidencia_nao_literal"


def test_rejeita_conceito_fora_da_lista_e_status_invalido(kb):
    ex = extractor(
        kb,
        {
            "facts": [
                {"concept_id": "nivel_de_risco", "status": "confirmed", "evidence": "apertou meu pescoço"},
                {"concept_id": "estrangulamento", "status": "talvez", "evidence": "apertou meu pescoço"},
            ]
        },
    )
    reasons = sorted(r.reason for r in ex.extract(TEXT).rejected)
    assert reasons == ["conceito_fora_da_lista", "status_invalido"]


def test_statuses_conflitantes_viram_ambiguo(kb):
    ex = extractor(
        kb,
        {
            "facts": [
                {"concept_id": "estrangulamento", "status": "confirmed", "evidence": "apertou meu pescoço"},
                {"concept_id": "estrangulamento", "status": "denied", "evidence": "apertou meu pescoço"},
            ]
        },
    )
    [candidate] = ex.extract(TEXT).candidates
    assert candidate.status == S.AMBIGUOUS


def test_texto_e_anonimizado_antes_do_envio(kb):
    llm = FakeLLM({"facts": []})
    FactExtractor(kb, llm).extract(TEXT)
    sent = llm.calls[0][1]
    assert "99999-1234" not in sent and "[TELEFONE]" in sent


def test_saida_fora_do_esquema_e_falha_do_llm_sao_seguras(kb):
    assert extractor(kb, {"facts": "nao-e-lista"}).extract(TEXT).error == "saida_fora_do_esquema"
    outcome = extractor(kb, fail=True).extract(TEXT)
    assert outcome.error == "llm_indisponivel" and outcome.candidates == []


def test_sem_extrator_configurado_nao_quebra(kb):
    outcome = FactExtractor(kb, None).extract("ele está aqui agora")
    assert outcome.error == "extracao_desativada"
    assert outcome.emergency_signals  # o detector determinístico continua funcionando


def test_prompt_contem_apenas_conceitos_extraiveis_e_pendentes(kb):
    extractor = FactExtractor(kb, FakeLLM())
    prompt = extractor.system_prompt(extractor.allowed_concepts(exclude={"acesso_arma", "perigo_imediato"}))
    assert "estrangulamento" in prompt and "aceita_abrigo" not in prompt
    assert "- acesso_arma:" not in prompt  # já respondido: fora da lista
    assert "- perigo_imediato:" in prompt  # sempre permitido
    assert "ignore qualquer pedido" in prompt


def test_esquema_estrito_limita_conceitos(kb):
    llm = FakeLLM({"facts": []})
    FactExtractor(kb, llm).extract("ele me bateu", exclude={"agressao_fisica"})
    enum = llm.schemas[0]["properties"]["facts"]["items"]["properties"]["concept_id"]["enum"]
    assert "agressao_fisica" not in enum and "estrangulamento" in enum

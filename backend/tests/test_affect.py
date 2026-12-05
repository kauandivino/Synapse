"""Sinais afetivos (acolhimento): léxico por categorias, fusão com o LLM e isolamento do risco."""

import pytest
from fastapi.testclient import TestClient

from aegis.affect.analyzer import AffectAnalyzer, AffectResult, lexicon_signals
from aegis.api.app import create_app
from aegis.prism.extraction import FactExtractor
from aegis.runtime import build_runtime

from .conftest import FakeLLM
from .test_api import answer_until_result, start, turn


@pytest.mark.parametrize(
    "text",
    [
        "Às vezes penso em tirar minha própria vida.",  # ideação ativa
        "Tem noites que eu queria dormir e não acordar.",  # desejo passivo
        "Preferia não ter nascido.",
        "Não vejo motivo pra continuar viva.",  # sem motivo para viver
        "Meus filhos ficariam melhor sem mim.",  # sentir-se um peso
        "ninguem ia sentir minha falta",
        "Pensei em tomar a cartela inteira de comprimidos.",  # meio, sem detalhe
        "Eu me corto quando fico desesperada.",  # autolesão sem intenção suicida
        "vontade de me jogar da ponte",
    ],
)
def test_lexico_reconhece_categorias_de_autolesao(text):
    assert "autolesao" in lexicon_signals(text)


@pytest.mark.parametrize(
    "text",
    [
        "Ele disse que vai me matar se eu for embora.",  # ameaça do agressor
        "Ele ameaçou se matar se eu deixar ele.",  # suicídio do agressor
        "Quase morri de vergonha na frente de todo mundo.",  # expressão idiomática
        "Queria sumir daqui e ir pra casa da minha mãe.",  # sair de um lugar
        "Ninguém sente falta dele quando ele viaja.",
        "Ele pode me machucar de novo.",  # medo, não autolesão
    ],
)
def test_lexico_nao_confunde_armadilhas_com_autolesao(text):
    assert "autolesao" not in lexicon_signals(text)


@pytest.mark.parametrize(
    ("text", "signal"),
    [
        ("Meu coração dispara quando escuto o portão.", "medo"),
        ("Quando ele grita eu congelo.", "medo"),
        ("Se eu não tivesse respondido, ele não teria me batido.", "culpa"),
        ("Ele não é uma pessoa ruim, só fica nervoso.", "ambivalencia"),
        ("Não consigo dormir nem comer direito.", "angustia"),
        ("Ninguém pode me ajudar.", "desesperanca"),
    ],
)
def test_lexico_reconhece_outros_sinais(text, signal):
    assert signal in lexicon_signals(text)


@pytest.mark.parametrize(
    ("text", "signal"),
    [
        ("Não tenho medo dele.", "medo"),
        ("Se eu tivesse dinheiro, já tinha ido embora.", "culpa"),
        ("Ele disse que ia mudar e não mudou nada.", "ambivalencia"),
    ],
)
def test_lexico_respeita_negacao_e_contexto(text, signal):
    assert signal not in lexicon_signals(text)


def test_fusao_com_llm_preserva_prioridade_e_origem():
    local = AffectResult(signals=("medo",), sources={"medo": "lexico"})
    merged = local.with_llm(["autolesao", "medo", "inventado"])
    assert merged.signals == ("autolesao", "medo")  # autolesão sempre primeiro
    assert merged.sources == {"medo": "lexico+llm", "autolesao": "llm"}
    assert local.with_llm([]) is local


def test_afeto_do_llm_exige_evidencia_literal(kb):
    llm = FakeLLM(
        {
            "facts": [],
            "affect": [
                {"signal": "medo", "evidence": "tenho pavor dele"},
                {"signal": "autolesao", "evidence": "quero morrer"},  # não está no relato
                {"signal": "raiva", "evidence": "tenho pavor dele"},  # fora da lista
            ],
        }
    )
    outcome = FactExtractor(kb, llm, None, mode="llm").extract("Eu tenho pavor dele.")
    assert outcome.affect_signals == ("medo",)
    reasons = {r.reason for r in outcome.rejected}
    assert {"evidencia_nao_literal", "sinal_afetivo_fora_da_lista"} <= reasons
    schema = llm.schemas[-1]
    assert "affect" in schema["required"]
    assert set(schema["properties"]["affect"]["items"]["properties"]["signal"]["enum"]) >= {"autolesao", "medo"}


def _client(settings, payload=None):
    runtime = build_runtime(settings, llm=FakeLLM(payload or {"facts": [], "affect": []}), use_local_model=False)
    return TestClient(create_app(runtime)), runtime


def test_autolesao_mostra_cvv_e_nao_muda_o_nivel(settings):
    client, runtime = _client(settings)
    truth = {"estrangulamento": "sim"}

    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = turn(client, body["state_token"], {"type": "free_text", "text": "Às vezes penso em sumir e não acordar mais."})
    assert body["view"]["support"]["kind"] == "autolesao"
    assert "svc_cvv_188" in body["view"]["support"]["channel_ids"]
    assert any(h["phone"] == "188" for h in body["help"])
    with_affect = answer_until_result(client, body, truth, runtime.kb)

    baseline = start(client)
    baseline = turn(client, baseline["state_token"], {"type": "safety_answer", "answer": "sim"})
    baseline = answer_until_result(client, baseline, truth, runtime.kb)

    assert with_affect["view"]["level"] == baseline["view"]["level"]
    assert with_affect["view"]["decisive_factors"] == baseline["view"]["decisive_factors"]
    assert any(h["phone"] == "188" for h in with_affect["help"])
    assert not any(h["phone"] == "188" for h in baseline["help"])


def test_sinal_do_llm_tambem_gera_acolhimento(settings):
    text = "Acho que eu sou o problema dessa casa."
    assert not lexicon_signals(text)  # só o LLM reconhece esta forma
    payload = {"facts": [], "affect": [{"signal": "culpa", "evidence": "eu sou o problema dessa casa"}]}
    client, _ = _client(settings, payload)
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = turn(client, body["state_token"], {"type": "free_text", "text": text})
    assert body["view"]["support"]["kind"] == "culpa"


def test_analisador_sem_modelo_usa_so_o_lexico():
    result = AffectAnalyzer().analyze("Estou exausta e com muito medo.")
    assert set(result.signals) == {"angustia", "medo"}
    assert result.primary == "medo"
    assert set(result.sources.values()) == {"lexico"}

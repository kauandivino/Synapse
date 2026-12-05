"""RODA (D21): laboratório da fase 2 — convite de uso único, filtro de saída, mediação, apagar tudo."""

from __future__ import annotations

import dataclasses

import pytest
from fastapi.testclient import TestClient

from aegis.affect.analyzer import AffectAnalyzer, load_affect_analyzer
from aegis.api.app import create_app
from aegis.roda.guard import MAX_CHARS, MessageGuard
from aegis.roda.invites import InviteBook, InviteError
from aegis.roda.lab import RodaError, RodaLab
from aegis.shield.lexicon import SafetyLexicon

from .conftest import FakeLLM, runtime_with_llm


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture(scope="module")
def affect() -> AffectAnalyzer:
    return load_affect_analyzer()


@pytest.fixture
def guard(kb, affect) -> MessageGuard:
    return MessageGuard(SafetyLexicon(kb.safety), affect)


@pytest.fixture
def lab(kb, affect) -> RodaLab:
    return RodaLab(kb, affect, clock=Clock())


def _service(kb) -> str:
    return next(s for s in lab_services(kb))


def lab_services(kb):
    from aegis.roda.lab import INVITE_CAPABILITIES

    return [s.service_id for s in kb.services.values() if s.displayable and INVITE_CAPABILITIES & set(s.capabilities)]


def _member(lab: RodaLab, kb) -> dict:
    return lab.join(lab.issue_invite(_service(kb))["code"])


# ---------------------------------------------------------------- filtro de saída


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("Me liga no (62) 98888-7777", "TELEFONE"),
        ("Meu e-mail é teste@exemplo.com", "EMAIL"),
        ("Moro na Rua das Palmeiras, 40", "ENDERECO"),
        ("Ele se chama Carlos Souza", "NOME"),
        ("Me segue lá: @minhaconta_123", "PERFIL"),
        ("Olha esse site www.exemplo.com.br", "LINK"),
        ("O carro dele é placa abc1d23", "PLACA"),
        ("Fico no bairro Jardim das Flores", "BAIRRO"),
    ],
)
def test_identificador_bloqueia_e_sugere_versao_limpa(guard, text, kind):
    verdict = guard.check(text)
    assert verdict.outcome == "bloqueada"
    assert kind in verdict.reasons or (kind == "BAIRRO" and "BAIRRO" in verdict.reasons)
    assert verdict.text is None  # o original nunca é devolvido para publicar
    assert verdict.suggestion and "[" in verdict.suggestion


def test_nome_de_lei_nao_e_tratado_como_nome_de_pessoa(guard):
    verdict = guard.check("A Lei Maria da Penha vale para namoro também.")
    assert verdict.outcome == "publicada", verdict.reasons


def test_perigo_agora_retido_com_190(guard):
    verdict = guard.check("Socorro, ele está aqui na porta")
    assert verdict.outcome == "retida"
    assert "perigo_agora" in verdict.reasons and "190" in verdict.support and verdict.alert


def test_autolesao_com_evidencia_lexical_retida_com_188(guard):
    verdict = guard.check("Tem dia que penso em sumir de vez, não aguento mais.")
    assert verdict.outcome == "retida"
    assert "autolesao" in verdict.reasons and "188" in verdict.support and verdict.alert


def test_sinal_so_do_modelo_publica_com_cuidado(kb):
    class OnlyModel(AffectAnalyzer):
        def analyze(self, text):
            from aegis.affect.analyzer import AffectResult

            return AffectResult(signals=("autolesao",), sources={"autolesao": "modelo"})

    verdict = MessageGuard(SafetyLexicon(kb.safety), OnlyModel()).check("Hoje foi um dia comprido.")
    assert verdict.outcome == "publicada"
    assert verdict.reasons == ("cuidado",) and verdict.support == ("188",) and verdict.alert


def test_conselho_arriscado_vai_para_mediadora(guard):
    verdict = guard.check("Você deve confrontar o agressor.")
    assert verdict.outcome == "retida" and "conselho_arriscado" in verdict.reasons


def test_vazia_e_longa_bloqueadas(guard):
    assert guard.check("   ").outcome == "bloqueada"
    assert guard.check("a" * (MAX_CHARS + 1)).reasons == ("longa",)


def test_mensagem_comum_publicada(guard):
    verdict = guard.check("Obrigada, meninas. Ler vocês me ajuda muito.")
    assert verdict.outcome == "publicada" and verdict.reasons == ()


# ---------------------------------------------------------------- convites


def test_convite_uso_unico_e_aceita_digitacao_solta():
    book = InviteBook()
    invite = book.issue("svc_crei")
    book.redeem(invite.code.lower().replace("-", " "))
    with pytest.raises(InviteError, match="convite_invalido"):
        book.redeem(invite.code)


def test_convite_expira():
    clock = Clock()
    book = InviteBook(ttl_s=60, clock=clock)
    invite = book.issue("svc_crei")
    clock.now += 61
    with pytest.raises(InviteError, match="convite_invalido"):
        book.redeem(invite.code)


def test_convite_guardado_so_como_hash():
    book = InviteBook()
    invite = book.issue("svc_crei")
    stored = repr(book._open)
    assert invite.code not in stored and invite.code.replace("-", "") not in stored


def test_servico_pendente_ou_sem_acompanhamento_nao_convida(lab, kb):
    pending = next(s.service_id for s in kb.services.values() if not s.displayable)
    with pytest.raises(RodaError, match="servico_nao_habilitado"):
        lab.issue_invite(pending)
    with pytest.raises(RodaError, match="servico_nao_habilitado"):
        lab.issue_invite("svc_190")


# ---------------------------------------------------------------- sala


def test_sem_mediadora_nada_e_publicado(lab, kb):
    member = _member(lab, kb)
    result = lab.post(member["token"], "Oi, tudo bem?")
    assert result["outcome"] == "sala_fechada"
    assert lab.view()["feed"] == [] and lab.view()["queue"] == []


def test_participante_nao_guarda_servico_de_origem(lab, kb):
    member = _member(lab, kb)
    record = next(iter(lab._participants.values()))
    assert _service(kb) not in repr(record)
    assert member["token"] not in repr(lab._participants)  # só o hash do token


def test_fluxo_mediado_e_apagar_tudo(lab, kb):
    lab.set_mediator(True)
    a, b = _member(lab, kb), _member(lab, kb)
    assert a["pseudonym"] != b["pseudonym"]
    lab.post(a["token"], "Obrigada, meninas. Ler vocês me ajuda muito.")
    lab.post(a["token"], "Você deve confrontar o agressor.")
    lab.post(b["token"], "Também passei por isso.")
    view = lab.view()
    assert len(view["feed"]) == 2 and len(view["queue"]) == 1
    lab.moderate(view["queue"][0]["mid"], approve=False)
    assert lab.view()["queue"] == []
    removed = lab.leave(a["token"])
    assert removed["removed_messages"] == 1
    assert [m["pseudonym"] for m in lab.view()["feed"]] == [b["pseudonym"]]
    with pytest.raises(RodaError, match="participante_desconhecida"):
        lab.post(a["token"], "voltei")


def test_mensagens_expiram(kb, affect):
    clock = Clock()
    lab = RodaLab(kb, affect, clock=clock, message_ttl_s=60)
    lab.set_mediator(True)
    member = lab.join(lab.issue_invite(_service(kb))["code"])
    lab.post(member["token"], "Também passei por isso.")
    clock.now += 61
    assert lab.view()["feed"] == []


def test_roda_tem_limite_de_participantes(kb, affect):
    lab = RodaLab(kb, affect, clock=Clock(), max_participants=1)
    _member(lab, kb)
    with pytest.raises(RodaError, match="roda_cheia"):
        _member(lab, kb)


def test_simulacao_mostra_os_desfechos(lab):
    outcomes = {r["outcome"] for r in lab.simulate()["results"]}
    assert outcomes == {"publicada", "retida", "bloqueada"}


# ---------------------------------------------------------------- API


def test_rotas_da_roda_so_no_modo_demonstrativo(settings):
    production = dataclasses.replace(settings, env="production", demo_access_code=None)
    client = TestClient(create_app(runtime_with_llm(production, FakeLLM())))
    assert client.get("/api/demo/roda").status_code == 404


def test_rotas_da_roda_fluxo_completo(client):
    view = client.get("/api/demo/roda").json()
    assert view["synthetic_only"] is True and view["services"]
    service_id = view["services"][0]["service_id"]
    code = client.post("/api/demo/roda/convite", json={"service_id": service_id}).json()["code"]
    member = client.post("/api/demo/roda/entrar", json={"code": code}).json()
    assert client.post("/api/demo/roda/entrar", json={"code": code}).status_code == 403  # uso único
    client.post("/api/demo/roda/mediadora", json={"online": True})
    posted = client.post("/api/demo/roda/mensagem", json={"token": member["token"], "text": "Me liga: (62) 98888-7777"}).json()
    assert posted["outcome"] == "bloqueada" and "98888" not in (posted["suggestion"] or "")
    assert client.post("/api/demo/roda/mensagem", json={"token": "x", "text": "oi"}).status_code == 401
    assert client.post("/api/demo/roda/sair", json={"token": member["token"]}).json()["removed_messages"] == 0

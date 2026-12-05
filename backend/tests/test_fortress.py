import base64

import pytest

from aegis.contracts.common import Phase
from aegis.contracts.session import SessionState
from aegis.errors import SessionExpired, SessionInvalid
from aegis.fortress.privacy import contains_pii, scrub
from aegis.fortress.ratelimit import RateLimiter
from aegis.fortress.token import SessionCodec


def make_state(now=1_000_000, **extra):
    return SessionState(
        session_id="abc", created_at=now, last_activity_at=now, knowledge_hash="h", phase=Phase.INTERVIEW, **extra
    )


@pytest.fixture
def codec():
    return SessionCodec("segredo", idle_ttl_s=900, max_ttl_s=3600)


def test_token_ida_e_volta(codec):
    state = make_state()
    assert codec.decode(codec.encode(state), now=1_000_100) == state


def test_token_e_cifrado_nao_apenas_assinado(codec):
    state = make_state(asked=["q_estrangulamento"])
    raw = base64.urlsafe_b64decode(codec.encode(state) + "==")
    assert b"q_estrangulamento" not in raw


def test_token_adulterado_e_rejeitado(codec):
    token = codec.encode(make_state())
    tampered = token[:-4] + ("AAAA" if token[-4:] != "AAAA" else "BBBB")
    with pytest.raises(SessionInvalid):
        codec.decode(tampered, now=1_000_100)


def test_token_de_outro_segredo_e_rejeitado(codec):
    other = SessionCodec("outro", idle_ttl_s=900, max_ttl_s=3600)
    with pytest.raises(SessionInvalid):
        codec.decode(other.encode(make_state()), now=1_000_100)


def test_expiracao_por_inatividade_e_por_tempo_maximo(codec):
    token = codec.encode(make_state())
    with pytest.raises(SessionExpired):
        codec.decode(token, now=1_000_000 + 901)
    old = make_state(now=1_000_000)
    old.last_activity_at = 1_000_000 + 3500
    with pytest.raises(SessionExpired):
        codec.decode(codec.encode(old), now=1_000_000 + 3700)


@pytest.mark.parametrize("garbage", ["", "nao-e-base64!!", "AAAA", "x" * 50])
def test_lixo_e_rejeitado_sem_excecao_inesperada(codec, garbage):
    with pytest.raises(SessionInvalid):
        codec.decode(garbage, now=0)


@pytest.mark.parametrize(
    "text, kind",
    [
        ("meu cpf é 123.456.789-00", "CPF"),
        ("liga no (62) 99999-1234", "TELEFONE"),
        ("mora na Rua 10 numero 200", "ENDERECO"),
        ("email fulana@exemplo.com", "EMAIL"),
        ("CEP 74000-000", "CEP"),
        ("ele se chama Carlos Silva", "NOME"),
    ],
)
def test_scrub_remove_identificadores(text, kind):
    result = scrub(text)
    assert kind in result.counts
    assert not contains_pii(result.text)


def test_scrub_preserva_relato_sem_identificadores():
    text = "Ele apertou meu pescoço e disse que ia me matar."
    assert scrub(text).text == text


def test_rate_limiter_por_grupo():
    clock = {"t": 0.0}
    limiter = RateLimiter(window_s=60, clock=lambda: clock["t"])
    assert all(limiter.allow("1.2.3.4", "g", 3) for _ in range(3))
    assert not limiter.allow("1.2.3.4", "g", 3)
    assert limiter.allow("5.6.7.8", "g", 3)
    clock["t"] = 61
    assert limiter.allow("1.2.3.4", "g", 3)


# ---------------------------------------------------------------- prenomes


@pytest.mark.parametrize(
    "text",
    [
        "A Maria Eduarda disse que vai me ajudar.",
        "Liguei pra Ana ontem.",
        "o joao paulo me ameaçou",
    ],
)
def test_prenomes_sao_removidos(text):
    from aegis.fortress.privacy import scrub

    result = scrub(text)
    lowered = result.text.lower()
    assert "maria" not in lowered and "eduarda" not in lowered and " ana " not in f" {lowered} "
    assert "joao" not in lowered and "paulo" not in lowered


def test_palavras_comuns_nao_sao_tratadas_como_nome():
    from aegis.fortress.privacy import scrub

    text = "Ele bebe muito e fica agressivo quando chega em casa."
    assert scrub(text).text == text

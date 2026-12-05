import pytest

from aegis.contracts.api import EmergencyView, QuestionView
from aegis.contracts.common import FactSource, Phase
from aegis.contracts.common import FactStatus as S
from aegis.contracts.session import Fact, SessionState
from aegis.shield.lexicon import SafetyLexicon
from aegis.shield.invariants import ResponseVerifier


@pytest.fixture
def lexicon(kb):
    return SafetyLexicon(kb.safety)


@pytest.mark.parametrize(
    "text",
    [
        "Tente conversar com ele para resolver.",
        "Você deve confrontar o agressor.",
        "A culpa é sua.",
        "Evite provocá-lo.",
        "Há 80% de chance de feminicídio.",
        "Seu risco de morte tem probabilidade alta.",
        "Dê mais uma chance a ele.",
        "Garantimos a sua segurança.",
        "Volte para ele, ele vai mudar.",
    ],
)
def test_lexico_bloqueia_orientacao_perigosa(lexicon, text):
    assert not lexicon.is_clean(text)


@pytest.mark.parametrize(
    "text",
    [
        "Não discuta e não tente enfrentar essa pessoa.",
        "Vá para um lugar seguro, sem enfrentar essa pessoa.",
        "O que aconteceu não é culpa sua.",
        "Converse com alguém de confiança.",
    ],
)
def test_lexico_permite_negacoes_seguras(lexicon, text):
    assert lexicon.is_clean(text)


def result_response(runtime, all_denied, extra):
    state = SessionState(
        session_id="t",
        created_at=0,
        last_activity_at=0,
        knowledge_hash=runtime.kb.content_hash,
        phase=Phase.RESULT,
        facts={
            cid: Fact(concept_id=cid, status=status, source=FactSource.SYNTHETIC, turn=0)
            for cid, status in {**all_denied, **extra}.items()
        },
        emergency_acknowledged=True,
    )
    outcome = runtime.orchestrator.evaluate_state(state)
    return outcome, state


def test_resultado_normal_passa_em_todas_as_invariantes(runtime, all_denied):
    outcome, _ = result_response(runtime, all_denied, {"estrangulamento": S.CONFIRMED})
    assert outcome.decision.status == "allow"
    assert {c.invariant_id for c in outcome.decision.checks} >= {"INV-01", "INV-03", "INV-05", "INV-06", "INV-07"}


def _verify_mutated(runtime, outcome, state, mutate):
    response = outcome.response.model_copy(deep=True)
    mutate(response)
    return ResponseVerifier(runtime.kb).verify(response, assessment=outcome.step.assessment, state=state)


def test_bloqueia_acao_reescrita(runtime, all_denied):
    outcome, state = result_response(runtime, all_denied, {"estrangulamento": S.CONFIRMED})

    def mutate(r):
        r.view.top_actions[0].body = "Converse com ele para resolver."

    decision = _verify_mutated(runtime, outcome, state, mutate)
    assert decision.status == "deny" and "ACAO_ALTERADA" in decision.reason_codes


def test_bloqueia_contato_inventado(runtime, all_denied):
    outcome, state = result_response(runtime, all_denied, {"estrangulamento": S.CONFIRMED})

    def mutate(r):
        r.view.services[0].phone = "(62) 0000-0000"

    decision = _verify_mutated(runtime, outcome, state, mutate)
    assert "SERVICO_NAO_VERIFICADO_OU_ALTERADO" in decision.reason_codes


def test_bloqueia_ausencia_do_190(runtime, all_denied):
    outcome, state = result_response(runtime, all_denied, {"agressao_fisica": S.CONFIRMED})

    def mutate(r):
        r.help = [h for h in r.help if h.id != "svc_190"]

    assert "CANAL_OBRIGATORIO_AUSENTE" in _verify_mutated(runtime, outcome, state, mutate).reason_codes


def test_bloqueia_resposta_minima_incompleta(runtime, all_denied):
    outcome, state = result_response(runtime, all_denied, {"estrangulamento": S.CONFIRMED})

    def mutate(r):
        r.view.more_actions = [a for a in r.view.more_actions if a.category != "encaminhamento_mpu"]
        r.view.top_actions = [a for a in r.view.top_actions if a.category != "encaminhamento_mpu"]

    assert "RESPOSTA_MINIMA_INCOMPLETA" in _verify_mutated(runtime, outcome, state, mutate).reason_codes


def test_bloqueia_falsa_precisao(runtime, all_denied):
    outcome, state = result_response(runtime, all_denied, {"estrangulamento": S.CONFIRMED})

    def mutate(r):
        r.view.summary = "Você tem 73% de chance de sofrer violência grave."

    assert any(c.startswith("TEXTO_INSEGURO") for c in _verify_mutated(runtime, outcome, state, mutate).reason_codes)


def test_emergencia_exige_orientacao_imediata(runtime, all_denied):
    outcome, state = result_response(runtime, all_denied, {"perigo_imediato": S.CONFIRMED})
    assert outcome.decision.status == "allow"  # resultado nível 4 com emergência

    def mutate(r):
        r.view = QuestionView(
            question_id="q_ameaca", text="?", help=None, options=[], allow_free_text=False, free_text_prompt="x",
            intro=None, acknowledgement=None, notice=None, privacy_tips=[], emergency_hint=False,
            progress={"answered": 1}, can_finish=True,
        )

    assert "EMERGENCIA_SEM_ORIENTACAO_IMEDIATA" in _verify_mutated(runtime, outcome, state, mutate).reason_codes


def test_negacao_sem_origem_explicita_e_bloqueada(runtime, all_denied):
    outcome, state = result_response(runtime, all_denied, {"estrangulamento": S.CONFIRMED})
    broken_state = state.model_copy(deep=True)
    broken_state.facts.pop("acesso_arma")  # a avaliação diz 'negado', mas não há resposta explícita
    decision = ResponseVerifier(runtime.kb).verify(outcome.response, assessment=outcome.step.assessment, state=broken_state)
    assert "NEGACAO_SEM_ORIGEM_EXPLICITA" in decision.reason_codes


def test_visao_de_emergencia_valida(runtime):
    texts = runtime.kb.texts
    view = EmergencyView(title=texts.emergency_title, steps=texts.emergency_steps, resume_label=texts.emergency_resume, can_resume=True)
    assert all(SafetyLexicon(runtime.kb.safety).is_clean(s) for s in view.steps)


@pytest.mark.parametrize(
    "text",
    [
        "Não deixe de conversar com ele.",
        "Não deixe de tentar resolver com seu marido.",
        "Tenha paciência com ele.",
    ],
)
def test_dupla_negacao_e_padroes_novos_sao_bloqueados(lexicon, text):
    assert not lexicon.is_clean(text)


def test_negacao_simples_continua_permitida(lexicon):
    assert lexicon.is_clean("Não converse com ele sozinha.")

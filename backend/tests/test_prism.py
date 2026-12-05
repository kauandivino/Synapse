import pytest

from aegis.contracts.common import FactStatus as S
from aegis.prism.emergency import detect_emergency
from aegis.prism.selector import QuestionSelector


@pytest.fixture
def selector(kb, engine):
    return QuestionSelector(kb, engine)


def simulate(kb, selector, truth, *, use_blocks=True):
    """Respondente simulado: devolve fatos, telas exibidas e a seleção final."""
    facts, asked, screens = {}, [], []
    while True:
        selection = selector.select(facts, asked, answered_count=len(screens), use_blocks=use_blocks)
        if selection.finished:
            return facts, screens, selection
        if selection.block is not None:
            for cid in selection.block_members:
                facts[cid] = S.CONFIRMED if truth.get(cid) == S.CONFIRMED else S.DENIED
                asked.append(kb.questions_by_concept[cid].id)
            asked.append(selection.block.id)
            screens.append(selection.block.id)
            continue
        question = selection.question
        asked.append(question.id)
        screens.append(question.id)
        facts[question.concept_id] = truth.get(question.concept_id, S.DENIED)


def test_primeira_pergunta_e_perigo_imediato(selector):
    selection = selector.select({}, [])
    assert selection.question.concept_id == "perigo_imediato"
    assert selection.reason == "restricao_perigo_imediato_primeiro"


def test_perigo_imediato_encerra_a_entrevista(kb, selector):
    _, asked, selection = simulate(kb, selector, {"perigo_imediato": S.CONFIRMED})
    assert len(asked) == 1 and selection.reason == "nivel_maximo_atingido"


def test_conclusao_igual_ao_formulario_completo_com_menos_perguntas(kb, engine, selector):
    """Propriedade central do PRISM: mesma conclusão do formulário linear completo."""
    truths = [
        {},
        {"estrangulamento": S.CONFIRMED},
        {"ciume_controle": S.CONFIRMED, "separacao_recente": S.CONFIRMED},
        {"acesso_arma": S.CONFIRMED, "ameaca": S.CONFIRMED, "ameaca_morte": S.CONFIRMED},
        {"agressao_fisica": S.CONFIRMED, "violencia_sexual": S.REFUSED},
    ]
    for truth in truths:
        full = {q.concept_id: truth.get(q.concept_id, S.DENIED) for q in kb.questions.values()}
        full_result = engine.assess(full)
        for use_blocks in (True, False):
            facts, screens, _ = simulate(kb, selector, truth, use_blocks=use_blocks)
            prism_result = engine.assess(facts)
            assert (prism_result.level, prism_result.sufficiency) == (full_result.level, full_result.sufficiency), truth
            assert len(screens) <= len(kb.questions)


def test_blocos_reduzem_telas_sem_mudar_conclusao(kb, selector):
    _, with_blocks, _ = simulate(kb, selector, {})
    _, without_blocks, _ = simulate(kb, selector, {}, use_blocks=False)
    assert len(with_blocks) < len(without_blocks)
    assert any(screen.startswith("b_") for screen in with_blocks)


def test_fatores_graves_nunca_vao_para_bloco(kb):
    from aegis.contracts.common import Tier

    for block in kb.blocks.values():
        assert all(kb.concepts[c].tier not in (Tier.CRITICO, Tier.LETALIDADE) for c in block.concept_ids)


def test_requisito_impede_pergunta_sem_contexto(kb, selector):
    facts = {"perigo_imediato": S.DENIED, "registro_anterior": S.DENIED}
    asked = ["q_perigo_imediato", "q_registro_anterior"]
    eligible = {q.id for q in selector.eligible(facts, set(asked), selector.engine.bounds(facts))}
    assert "q_descumpriu_mpu" not in eligible


def test_conflito_gera_pergunta_de_esclarecimento(selector):
    facts = {"perigo_imediato": S.DENIED, "ameaca": S.DENIED, "ameaca_arma": S.CONFIRMED}
    selection = selector.select(facts, ["q_perigo_imediato", "q_ameaca"])
    assert selection.reason == "esclarecer_conflito_ou_ambiguidade"
    assert selection.question.concept_id == "ameaca"


def test_valor_de_informacao_exato(selector, all_denied):
    facts = {**all_denied, "estrangulamento": S.CONFIRMED}
    facts.pop("percepcao_risco")
    bounds = selector.engine.bounds(facts)
    score = selector.score(selector.kb.questions_by_concept["percepcao_risco"], facts, bounds)
    # confirmar eleva o mínimo de 3 para 4; negar reduz o máximo de 4 para 3
    assert score.information == 2.0


@pytest.mark.parametrize(
    "text",
    ["Ele está aqui agora, socorro", "ele ta chegando", "estou trancada no quarto", "ele vai me matar hoje"],
)
def test_detector_deterministico_de_emergencia(text):
    assert detect_emergency(text)


def test_detector_nao_dispara_em_relato_passado():
    assert detect_emergency("Ano passado ele me empurrou durante uma briga.") == []

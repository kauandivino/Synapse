"""Testes de propriedades (Hypothesis) sobre o motor real — complementam a prova Z3."""

from hypothesis import given, settings as hsettings
from hypothesis import strategies as st

from aegis.contracts.common import RISK_TIERS
from aegis.contracts.common import FactStatus as S
from aegis.knowledge.loader import load_knowledge_cached
from aegis.config import get_settings
from aegis.core.engine import CoreEngine

KB = load_knowledge_cached(str(get_settings().knowledge_dir))
ENGINE = CoreEngine(KB)
CONCEPTS = sorted(KB.concepts)
RISK = KB.concepts_in_tier(*RISK_TIERS)
STATUSES = [S.CONFIRMED, S.DENIED, S.UNKNOWN, S.REFUSED, S.AMBIGUOUS]

facts_strategy = st.dictionaries(st.sampled_from(CONCEPTS), st.sampled_from(STATUSES), max_size=len(CONCEPTS))


@hsettings(max_examples=300, deadline=None)
@given(facts_strategy)
def test_intervalo_sempre_ordenado_e_nivel_coerente(facts):
    result = ENGINE.assess(facts)
    assert 1 <= result.lower <= result.upper <= 4
    if result.level is not None:
        assert result.level == result.lower
    assert (result.level is None) == (result.lower == 1 and result.upper > 1)


@hsettings(max_examples=300, deadline=None)
@given(facts_strategy, st.sampled_from(RISK))
def test_confirmar_fator_nunca_reduz_o_minimo(facts, concept):
    before = ENGINE.bounds(facts)
    after = ENGINE.bounds({**facts, concept: S.CONFIRMED})
    assert after.lower >= before.lower


@hsettings(max_examples=300, deadline=None)
@given(facts_strategy, st.sampled_from(RISK))
def test_negar_fator_nunca_aumenta_o_maximo(facts, concept):
    if facts.get(concept) == S.CONFIRMED:
        return  # mudar de sim para não é correção, coberta em outro teste
    before = ENGINE.bounds(facts)
    after = ENGINE.bounds({**facts, concept: S.DENIED})
    assert after.upper <= before.upper


@hsettings(max_examples=200, deadline=None)
@given(facts_strategy)
def test_perigo_imediato_sempre_nivel_4(facts):
    assert ENGINE.assess({**facts, "perigo_imediato": S.CONFIRMED}).lower == 4


@hsettings(max_examples=200, deadline=None)
@given(st.dictionaries(st.sampled_from(RISK), st.sampled_from([S.CONFIRMED, S.DENIED])))
def test_informacao_completa_sempre_conclui(partial):
    facts = {cid: S.DENIED for cid in RISK}
    facts.update(partial)
    result = ENGINE.assess(facts)
    assert result.lower == result.upper and result.level is not None


@hsettings(max_examples=200, deadline=None)
@given(facts_strategy)
def test_determinismo(facts):
    assert ENGINE.assess(facts).model_dump() == ENGINE.assess(dict(facts)).model_dump()

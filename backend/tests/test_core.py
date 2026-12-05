import pytest

from aegis.contracts.common import FactStatus as S
from aegis.contracts.common import Sufficiency
from aegis.core.logic import TV, AllOf, AnyOf, Atom, AtLeast, ConditionError, evaluate, parse_condition

T, F, U = TV.TRUE, TV.FALSE, TV.UNKNOWN


@pytest.mark.parametrize(
    "values, expected_all, expected_any",
    [
        ((T, T), T, T),
        ((T, F), F, T),
        ((T, U), U, T),
        ((F, U), F, U),
        ((U, U), U, U),
        ((F, F), F, F),
    ],
)
def test_kleene_all_any(values, expected_all, expected_any):
    valuation = {"a": values[0], "b": values[1]}
    items = (Atom("a"), Atom("b"))
    assert evaluate(AllOf(items), valuation) is expected_all
    assert evaluate(AnyOf(items), valuation) is expected_any


def test_kleene_at_least():
    items = (Atom("a"), Atom("b"), Atom("c"))
    assert evaluate(AtLeast(2, items), {"a": T, "b": T, "c": F}) is T
    assert evaluate(AtLeast(2, items), {"a": T, "b": U, "c": F}) is U
    assert evaluate(AtLeast(2, items), {"a": T, "b": F, "c": F}) is F
    assert evaluate(AtLeast(2, items), {}) is U  # ausente = desconhecido


def test_gramatica_rejeita_construcoes_fora_da_regra():
    for raw in ({"not": "a"}, {"all": []}, {"at_least": 5, "of": ["a"]}, 42):
        with pytest.raises(ConditionError):
            parse_condition(raw, {}, {"a"})


def test_sem_respostas_nao_conclui_nivel_1(engine):
    result = engine.assess({})
    assert result.level is None and result.sufficiency == Sufficiency.INSUFFICIENT
    assert (result.lower, result.upper) == (1, 4)


def test_tudo_negado_conclui_nivel_1(engine, all_denied):
    result = engine.assess(all_denied)
    assert result.level == 1 and result.sufficiency == Sufficiency.ADEQUATE


def test_perigo_imediato_e_nivel_4_com_emergencia(engine):
    result = engine.assess({"perigo_imediato": S.CONFIRMED})
    assert result.level == 4 and result.emergency
    assert [r.rule_id for r in result.decisive_rules] == ["R4-01"]


@pytest.mark.parametrize("concept", ["estrangulamento", "violencia_sexual", "ameaca_morte", "acesso_arma", "escalada"])
def test_fator_de_letalidade_isolado_e_nivel_3(engine, all_denied, concept):
    result = engine.assess({**all_denied, concept: S.CONFIRMED})
    assert result.level == 3


def test_arma_mais_ameaca_de_morte_e_nivel_4(engine, all_denied):
    result = engine.assess({**all_denied, "acesso_arma": S.CONFIRMED, "ameaca_morte": S.CONFIRMED})
    assert result.level == 4 and "R4-02" in [r.rule_id for r in result.decisive_rules]


def test_separacao_de_parceiro_controlador_e_nivel_3(engine, all_denied):
    result = engine.assess({**all_denied, "separacao_recente": S.CONFIRMED, "ciume_controle": S.CONFIRMED})
    assert result.level == 3 and "R3-02" in [r.rule_id for r in result.decisive_rules]


@pytest.mark.parametrize("status", [S.UNKNOWN, S.REFUSED, S.AMBIGUOUS])
def test_desconhecido_nunca_vira_negativo(engine, all_denied, status):
    """Pré-projeto: omissões não viram fatos negativos (aceite do CORE)."""
    result = engine.assess({**all_denied, "violencia_sexual": status})
    assert result.level is None
    assert result.sufficiency == Sufficiency.INSUFFICIENT
    assert result.upper == 3
    assert "violencia_sexual" in [p.concept_id for p in result.pending]


def test_negacao_explicita_conclui(engine, all_denied):
    assert engine.assess({**all_denied, "violencia_sexual": S.DENIED}).level == 1


def test_lacuna_com_nivel_2_e_parcial(engine, all_denied):
    result = engine.assess({**all_denied, "agressao_fisica": S.CONFIRMED, "estrangulamento": S.UNKNOWN})
    assert result.level == 2 and result.sufficiency == Sufficiency.PARTIAL and result.upper == 3


def test_axioma_deriva_negacao_de_ameaca(engine):
    result = engine.assess({"ameaca": S.DENIED})
    derived = {f.concept_id: f for f in result.effective_facts}
    assert derived["ameaca_arma"].status == S.DENIED and derived["ameaca_arma"].origin == "derivada"


def test_conflito_preserva_risco_confirmado(engine):
    result = engine.assess({"ameaca": S.DENIED, "ameaca_arma": S.CONFIRMED})
    assert set(result.conflicts) == {"ameaca", "ameaca_arma"}
    assert result.lower >= 3  # o fator de letalidade confirmado não é descartado


def test_vulnerabilidade_nao_eleva_nivel(engine, all_denied):
    result = engine.assess({**all_denied, "dependencia_financeira": S.CONFIRMED, "local_risco": S.CONFIRMED})
    assert result.level == 1
    assert {v.concept_id for v in result.vulnerabilities} == {"dependencia_financeira", "local_risco"}


def test_fatores_protetivos_e_negacoes_graves_sao_explicados(engine, all_denied):
    result = engine.assess({**all_denied, "agressao_fisica": S.CONFIRMED, "rede_apoio": S.CONFIRMED})
    assert [p.concept_id for p in result.protective] == ["rede_apoio"]
    assert "acesso_arma" in [d.concept_id for d in result.denied_severe]


def test_trilha_de_evidencia_aponta_regra_conceito_e_fonte(engine, kb, all_denied):
    result = engine.assess({**all_denied, "estrangulamento": S.CONFIRMED})
    decisive = result.decisive_rules[0]
    assert decisive.supporting == ["estrangulamento"]
    assert decisive.source_ids and all(s in kb.sources for s in decisive.source_ids)
    assert result.knowledge_hash == kb.content_hash


# ---------------------------------------------------------------- contrafactuais


def test_contrafactual_aponta_fator_decisivo(engine, all_denied):
    from aegis.contracts.common import FactStatus

    statuses = {**all_denied, "acesso_arma": FactStatus.CONFIRMED, "ameaca_morte": FactStatus.CONFIRMED}
    assessment = engine.assess(statuses)
    assert assessment.level == 4
    by_concept = {c.concept_id: c for c in assessment.counterfactuals}
    assert set(by_concept) >= {"acesso_arma", "ameaca_morte"}
    for counterfactual in by_concept.values():
        assert counterfactual.level_without is not None and counterfactual.level_without < 4
        assert counterfactual.decisive


def test_contrafactual_nao_marca_fator_redundante(engine, all_denied):
    from aegis.contracts.common import FactStatus

    # Dois caminhos independentes para o nível 4: retirar um só não baixa o nível.
    statuses = {
        **all_denied,
        "acesso_arma": FactStatus.CONFIRMED,
        "ameaca_morte": FactStatus.CONFIRMED,
        "estrangulamento": FactStatus.CONFIRMED,
        "perigo_imediato": FactStatus.CONFIRMED,
    }
    assessment = engine.assess(statuses)
    assert assessment.level == 4
    assert not any(c.decisive for c in assessment.counterfactuals if c.concept_id == "estrangulamento")

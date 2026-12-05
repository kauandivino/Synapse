"""PANORAMA — contexto em oito eixos na análise completa.

Garantias testadas:
* todo fator do FONAR (exceto perigo imediato) pode ser respondido no aprofundamento;
* átomos de contexto: confirmado/negado/desconhecido; recusa e omissão nunca viram "não";
* "não se aplica" vem de axioma declarado e nunca derruba um "sim" explícito;
* regras de contexto só elevam com fator de risco e nunca rebaixam (propriedades com Hypothesis);
* o aprofundamento recalcula tudo e mostra o que mudou; o SHIELD confere a análise (INV-15).
"""

from __future__ import annotations

import pytest
from aegis.contracts.api import DeepenInput
from aegis.contracts.common import RISK_TIERS
from aegis.contracts.common import FactStatus as S
from aegis.contracts.session import ContextEntry, PersonEntry, SessionState
from aegis.core.closure import compute_closure
from aegis.core.engine import CoreEngine
from aegis.errors import InvalidInput
from aegis.panorama import apply_deepen, atom_statuses, merged_statuses
from hypothesis import given
from hypothesis import settings as hsettings
from hypothesis import strategies as st

from .test_api import answer_until_result, start, turn


def _state(**context) -> SessionState:
    state = SessionState(session_id="t", created_at=0, last_activity_at=0, knowledge_hash="x", phase="resultado")
    for vid, values in context.items():
        state.context[vid] = ContextEntry(values=list(values))
    return state


def to_result(client, kb, truth, vinculo="prefiro_nao"):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = answer_until_result(client, body, {**truth, "vinculo": vinculo}, kb)
    assert body["view"]["kind"] == "result" and body["meta"]["safety_status"] == "allow"
    return body


def deepen(client, body, axis, answers=(), people=None):
    payload = {"type": "deepen", "axis_id": axis, "answers": list(answers)}
    if people is not None:
        payload["people"] = people
    out = turn(client, body["state_token"], payload)
    assert out["view"]["kind"] == "result"
    assert out["meta"]["safety_status"] == "allow", out["meta"]
    return out


# ---------------------------------------------------------------- base de conhecimento


def test_todo_fator_do_fonar_pode_ser_respondido_no_aprofundamento(kb):
    assert set(kb.panorama.variable_of_concept) == set(kb.concepts) - {"perigo_imediato"}
    assert len(kb.panorama.axes) == 8
    assert all(len(kb.panorama.axis_variables(axis)) >= 3 for axis in kb.panorama.axes)


def test_formas_de_violencia_cobrem_o_art_7_da_lei_maria_da_penha(kb):
    assert {"fisica", "psicologica", "sexual", "patrimonial", "moral"} <= set(kb.panorama.forms)
    for form_id in ("fisica", "psicologica", "sexual", "patrimonial", "moral"):
        assert any(form_id in forms for forms in kb.panorama.behavior_forms.values()), form_id


def test_regras_de_contexto_exigem_fator_de_risco(kb):
    scoped = [r for r in kb.rules if r.scope]
    assert scoped, "deve haver regras de contexto"
    for rule in scoped:
        assert rule.atoms - rule.scope, rule.id
        assert rule.rule.review_status.startswith("proposta"), rule.id


# ---------------------------------------------------------------- derivação dos átomos


def test_atomo_de_resposta_simples_tem_tres_valores(kb):
    assert atom_statuses(kb, _state(idade=["60_mais"]))["vitima_idosa"] == S.CONFIRMED
    assert atom_statuses(kb, _state(idade=["30_59"]))["vitima_idosa"] == S.DENIED
    refused = _state()
    refused.context["idade"] = ContextEntry(refused=True)
    assert "vitima_idosa" not in atom_statuses(kb, refused)  # recusa nunca vira "não"
    assert "vitima_idosa" not in atom_statuses(kb, _state())


def test_lista_nao_marcada_continua_desconhecida_e_nada_disso_nega_so_o_contexto(kb):
    state = _state(atos_psicologicos=["psi_humilhar"])
    atoms = atom_statuses(kb, state)
    assert atoms["psi_humilhar"] == S.CONFIRMED and "psi_duvidar" not in atoms
    state.context["atos_morais"] = ContextEntry(none=True)
    atoms = atom_statuses(kb, state)
    assert atoms["mor_mentiras"] == S.DENIED


def test_mapa_de_pessoas_gera_atomos_sem_identificador(kb):
    state = _state()
    state.people = [PersonEntry(pid="p1", kind="crianca", roles=["em_risco"]), PersonEntry(pid="p2", kind="amizade", roles=["ajuda"])]
    atoms = atom_statuses(kb, state)
    assert atoms["criancas_em_risco"] == S.CONFIRMED and atoms["rede_pessoas"] == S.CONFIRMED
    assert "outras_pessoas_agressoras" not in atoms


# ---------------------------------------------------------------- não se aplica


def test_vinculo_familiar_tira_separacao_por_axioma(kb):
    state = _state(vinculo=["familia"])
    closure = compute_closure(merged_statuses(kb, state), kb.axioms)
    fact = closure.effective["separacao_recente"]
    assert fact.status == S.DENIED and fact.origin == "derivada" and "AX-15" in fact.via


def test_nao_se_aplica_nunca_derruba_sim_explicito(kb, engine):
    state = _state(vinculo=["familia"])
    explicit = {**merged_statuses(kb, state), "separacao_recente": S.CONFIRMED}
    closure = compute_closure(explicit, kb.axioms)
    assert "separacao_recente" in closure.conflicts
    assert closure.valuation()["separacao_recente"].value == "T"  # risco confirmado nunca é descartado
    assert engine.bounds(explicit).lower >= 2


# ---------------------------------------------------------------- regras de contexto


def test_pessoa_idosa_com_dependencia_eleva_para_alto(kb, engine):
    base = {"alcool_drogas": S.CONFIRMED}
    assert engine.bounds(base).lower == 2
    context = merged_statuses(kb, _state(idade=["60_mais"], agressor_depende=["dep_dinheiro"]))
    assessment = engine.assess({**base, **context})
    assert assessment.lower == 3
    assert any(r.rule_id == "R-CTX-IDOSA-01" and r.value == "T" for r in assessment.rules)


def test_regra_de_contexto_espera_o_contexto_sem_mudar_o_nivel(kb, engine):
    # Todos os outros fatores negados: a regra de adolescente (nível 3) espera contexto e não infla o máximo.
    facts = {cid: S.DENIED for cid in kb.concepts_in_tier(*RISK_TIERS)}
    facts["agressao_fisica"] = S.CONFIRMED
    assessment = engine.assess(facts)
    awaiting = {r.rule_id: r.awaiting for r in assessment.rules if r.awaiting}
    assert set(awaiting["R-CTX-ADOLESCENTE-01"]) == {"vitima_menor", "coabita"}
    assert assessment.lower == assessment.upper == 2


def _context_strategy(kb):
    singles = [v for v in kb.panorama.variables.values() if v.kind == "single"]
    return st.dictionaries(
        st.sampled_from([v.id for v in singles]),
        st.sampled_from(range(6)),
        max_size=len(singles),
    ).map(
        lambda picks: {
            vid: [opts[i % len(opts)]]
            for vid, i in picks.items()
            if (opts := [o.id for o in kb.panorama.variables[vid].options if not o.refusal])
        }
    )


@pytest.fixture(scope="module")
def kb_module():
    from aegis.config import get_settings
    from aegis.knowledge.loader import load_knowledge_cached

    return load_knowledge_cached(str(get_settings().knowledge_dir))


def test_propriedade_contexto_so_acrescenta_ao_minimo(kb_module):
    kb = kb_module
    engine = CoreEngine(kb)
    risk = kb.concepts_in_tier(*RISK_TIERS)
    facts_st = st.dictionaries(st.sampled_from(risk), st.sampled_from([S.CONFIRMED, S.DENIED, S.UNKNOWN]), max_size=len(risk))

    @hsettings(max_examples=200, deadline=None)
    @given(facts_st, _context_strategy(kb), _context_strategy(kb))
    def check(facts, first, extra):
        before = _state(**first)
        after = _state(**{**extra, **first})  # só acrescenta: o que já foi dito continua igual
        low_before = engine.bounds({**facts, **merged_statuses(kb, before)}).lower
        low_after = engine.bounds({**facts, **merged_statuses(kb, after)}).lower
        assert low_after >= low_before

    check()


def test_propriedade_contexto_puro_nunca_eleva_sozinho(kb_module):
    kb = kb_module
    engine = CoreEngine(kb)
    # Átomos que, por axioma declarado, SÃO um item do FONAR (ex.: documentos retidos) ficam de fora.
    mapped = {ax.if_concept for ax in kb.axioms if ax.if_concept in kb.atoms and ax.then_status == S.CONFIRMED}
    mapped_vars = {kb.atoms[a].variable for a in mapped}
    denied = {cid: S.DENIED for cid in kb.concepts_in_tier(*RISK_TIERS)}

    @hsettings(max_examples=200, deadline=None)
    @given(_context_strategy(kb))
    def check(context):
        context = {k: v for k, v in context.items() if k not in mapped_vars}
        bounds = engine.bounds({**denied, **merged_statuses(kb, _state(**context))})
        assert bounds.lower == 1

    check()


# ---------------------------------------------------------------- triagem: vínculo


def test_triagem_pergunta_o_vinculo_logo_apos_o_perigo(client):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = turn(client, body["state_token"], {"type": "answer", "question_id": "q_perigo_imediato", "option_id": "nao"})
    view = body["view"]
    assert view["question_id"] == "ctx:vinculo" and not view["allow_free_text"]
    assert "prefiro_nao" in [o["id"] for o in view["options"]]
    skipped = turn(client, body["state_token"], {"type": "skip", "question_id": "ctx:vinculo"})
    assert skipped["view"]["question_id"] != "ctx:vinculo"


def test_vinculo_familiar_encurta_a_triagem(client, runtime):
    kb = runtime.kb
    family = to_result(client, kb, {}, vinculo="familia")
    partner = to_result(client, kb, {}, vinculo="parceiro_atual")
    asked_family = {f["concept_id"] for f in family["view"]["facts_review"]}
    asked_partner = {f["concept_id"] for f in partner["view"]["facts_review"]}
    assert "separacao_recente" in asked_partner and "separacao_recente" not in asked_family
    assert family["view"]["panorama"]["not_applicable"]


# ---------------------------------------------------------------- aprofundamento na análise completa


def test_aprofundamento_eleva_o_nivel_e_mostra_o_que_mudou(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {"alcool_drogas": "sim"}, vinculo="familia")
    assert body["view"]["level"]["level"] == 2
    body = deepen(client, body, "voce", [{"variable_id": "idade", "values": ["60_mais"]}])
    assert body["view"]["level"]["level"] == 2
    assert any(f["frame_id"] == "estatuto_idosa" for f in body["view"]["panorama"]["legal"])
    body = deepen(client, body, "recursos", [{"variable_id": "agressor_depende", "values": ["dep_dinheiro"]}])
    view = body["view"]
    assert view["level"]["level"] == 3
    change = view["panorama"]["change"]
    assert change["level_before"] == 2 and change["level_after"] == 3
    assert {i["kind"] for i in change["items"]} >= {"nivel", "regra"}
    assert view["timeline"][-1]["origin"] == "aprofundamento"


def test_fator_marcado_no_aprofundamento_vira_fato_e_desmarcar_nao_nega(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {}, vinculo="parceiro_atual")
    body = deepen(client, body, "acontecimentos", [{"variable_id": "atos_psicologicos", "values": ["psi_humilhar", "ciume_controle"]}])
    review = {f["concept_id"]: f["status"] for f in body["view"]["facts_review"]}
    assert review["ciume_controle"] == "confirmed"
    forms = {f["form_id"]: f for f in body["view"]["panorama"]["forms"]}
    assert forms["psicologica"]["present"]
    body = deepen(client, body, "acontecimentos", [{"variable_id": "atos_psicologicos", "values": [], "none": False}])
    review = {f["concept_id"]: f["status"] for f in body["view"]["facts_review"]}
    assert review["ciume_controle"] == "confirmed"  # desmarcar não nega um fator do FONAR


def test_nada_disso_nao_nega_fatores_graves(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {"estrangulamento": "nao_sei"}, vinculo="parceiro_atual")
    body = deepen(client, body, "acontecimentos", [{"variable_id": "atos_fisicos", "values": [], "none": True}])
    review = {f["concept_id"]: f["status"] for f in body["view"]["facts_review"]}
    assert review.get("estrangulamento") == "unknown"


def test_mudar_resposta_aparece_como_correcao(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {}, vinculo="parceiro_atual")
    body = deepen(client, body, "vinculo", [{"variable_id": "coabitacao", "values": ["sim"]}])
    body = deepen(client, body, "vinculo", [{"variable_id": "coabitacao", "values": ["nunca"]}])
    kinds = [i["kind"] for i in body["view"]["panorama"]["change"]["items"]]
    assert "correcao" in kinds


def test_variavel_de_outro_eixo_e_rejeitada_sem_quebrar(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {}, vinculo="parceiro_atual")
    out = turn(client, body["state_token"], {"type": "deepen", "axis_id": "tempo", "answers": [{"variable_id": "idade", "values": ["60_mais"]}]})
    assert out["view"]["kind"] == "result"
    assert not any(a["variable_id"] == "idade" for a in out["view"]["panorama"]["answers"])


def test_pessoas_so_entram_por_tipo_e_papel(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {}, vinculo="parceiro_atual")
    bad = turn(client, body["state_token"], {"type": "deepen", "axis_id": "pessoas", "answers": [], "people": [{"kind": "Maria da Silva", "roles": ["ajuda"]}]})
    assert bad["view"]["panorama"]["ecomap"]["people"] == []
    good = deepen(client, body, "pessoas", people=[{"kind": "amizade", "roles": ["ajuda", "sabe"]}, {"kind": "crianca", "roles": ["em_risco"]}])
    people = good["view"]["panorama"]["ecomap"]["people"]
    assert [p["label"] for p in people] == ["Pessoa 1 · Amiga ou amigo", "Pessoa 2 · Criança"]
    assert any(s["strength_id"] == "f_rede" for s in good["view"]["panorama"]["strengths"])


def test_sentimento_de_se_machucar_abre_apoio_sem_mudar_o_nivel(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {"ciume_controle": "sim"}, vinculo="parceiro_atual")
    level = body["view"]["level"]["level"]
    body = deepen(client, body, "voce", [{"variable_id": "sentimentos", "values": ["pensamentos_se_machucar"]}])
    assert body["view"]["level"]["level"] == level
    assert body["view"]["support"]["kind"] == "autolesao"
    assert "188" in {h["phone"] for h in body["help"]}


def test_direitos_conforme_o_vinculo(client, runtime):
    kb = runtime.kb
    unknown = to_result(client, kb, {"ameaca": "sim"})
    legal = {f["frame_id"]: f["state"] for f in unknown["view"]["panorama"]["legal"]}
    assert legal["lmp"] == "pode_valer"
    outside = to_result(client, kb, {"ameaca": "sim"}, vinculo="conhecido")
    legal = {f["frame_id"]: f["state"] for f in outside["view"]["panorama"]["legal"]}
    assert "lmp" not in legal
    titles = [a["title"] for a in outside["view"]["top_actions"] + outside["view"]["more_actions"]]
    assert any("fora de casa" in t for t in titles)
    trans = deepen(client, to_result(client, kb, {}, vinculo="parceiro_atual"), "voce", [{"variable_id": "mulher_trans", "values": ["sim"]}])
    assert any(f["frame_id"] == "trans" and f["state"] == "vale" for f in trans["view"]["panorama"]["legal"])


def test_conexao_de_controle_coercitivo_junta_eixos(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {}, vinculo="parceiro_atual")
    body = deepen(client, body, "acontecimentos", [
        {"variable_id": "atos_psicologicos", "values": ["isolamento", "psi_trancar"]},
        {"variable_id": "atos_digitais", "values": ["dig_localizacao"]},
    ])
    patterns = {p["pattern_id"]: p for p in body["view"]["panorama"]["patterns"]}
    assert patterns["controle_coercitivo"]["state"] == "presente"
    links = body["view"]["panorama"]["constellation"]["links"]
    assert any(link["pattern_id"] == "controle_coercitivo" for link in links)


def test_voce_nao_precisa_ter_certeza_so_quando_ela_diz_que_nao_sabe(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {"ciume_controle": "sim"}, vinculo="parceiro_atual")
    assert not any(p["pattern_id"] == "reconhecer" for p in body["view"]["panorama"]["patterns"])
    body = deepen(client, body, "momento", [{"variable_id": "reconhece", "values": ["nao_sei"]}])
    assert any(p["pattern_id"] == "reconhecer" for p in body["view"]["panorama"]["patterns"])


def test_esquema_publico_nao_traz_dados_da_sessao(client, kb):
    schema = client.get("/api/panorama/schema").json()
    assert schema["knowledge_hash"] == kb.content_hash
    assert len(schema["axes"]) == 8
    facts = [v for v in schema["variables"] if v["kind"] == "fact"]
    assert facts
    for variable in facts:  # mesmas opções da pergunta do FONAR (a correção usa o mesmo caminho)
        question = kb.questions_by_concept[variable["concept_id"]]
        assert [o["id"] for o in variable["options"]] == [o.id for o in question.options]
    assert "state_token" not in str(schema)


# ---------------------------------------------------------------- SHIELD


def test_shield_reprova_direito_adulterado(client, runtime):
    kb = runtime.kb
    orchestrator = runtime.orchestrator
    body = to_result(client, kb, {"ameaca": "sim"}, vinculo="parceiro_atual")
    state = orchestrator.codec.decode(body["state_token"], now=int(orchestrator.clock()))
    step = orchestrator._result(state)
    view = step.view
    assert view.panorama is not None
    lmp = next(f for f in view.panorama.legal if f.frame_id == "lmp")
    tampered = lmp.model_copy(update={"rights": [r.model_copy(update={"text": "Texto inventado"}) for r in lmp.rights]})
    view.panorama.legal = [tampered]
    from aegis.contracts.api import TurnResponse

    response = TurnResponse(state_token="x", view=view, help=orchestrator.help_channels, meta=orchestrator._meta(state, "allow", False))
    decision = orchestrator.verifier.verify(response, assessment=step.assessment, state=state)
    assert decision.status == "deny" and "DIREITO_ALTERADO" in decision.reason_codes


def test_deepen_aplica_no_estado_so_ids_do_catalogo(kb):
    state = _state()
    with pytest.raises(InvalidInput):
        apply_deepen(kb, state, DeepenInput(type="deepen", axis_id="voce", answers=[{"variable_id": "idade", "values": ["99_anos"]}]))
    assert "idade" not in state.context


def test_resposta_especifica_vale_como_sim_mesmo_contra_nao_generico(client, runtime):
    """Documentos retidos = impedir acesso a documentos (FONAR). Contar mais nunca deixa o nível 'incompleto'."""
    kb = runtime.kb
    body = to_result(client, kb, {}, vinculo="familia")  # tudo "não" na triagem, inclusive o controle financeiro
    assert {f["concept_id"]: f["status"] for f in body["view"]["facts_review"]}["controle_financeiro"] == "denied"
    body = deepen(client, body, "recursos", [{"variable_id": "documentos", "values": ["retidos"]}])
    view = body["view"]
    review = {f["concept_id"]: f["status"] for f in view["facts_review"]}
    assert review["controle_financeiro"] == "confirmed"
    assert view["level"]["level"] == 2
    kinds = [i["kind"] for i in view["panorama"]["change"]["items"]]
    assert "equivalencia" in kinds and "conflito" not in kinds


def test_conflito_novo_aparece_no_que_mudou_e_o_risco_continua(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {"separacao_recente": "sim"}, vinculo="parceiro_atual")
    level = body["view"]["level"]["level"]
    body = deepen(client, body, "vinculo", [{"variable_id": "vinculo", "values": ["familia"]}])
    view = body["view"]
    assert "conflito" in [i["kind"] for i in view["panorama"]["change"]["items"]]
    assert view["level"]["level"] == level  # risco confirmado nunca é descartado por "não se aplica"


def test_resumo_para_atendimento_traz_contexto_sem_temas_sensiveis(client, runtime):
    kb = runtime.kb
    body = to_result(client, kb, {"ameaca": "sim"}, vinculo="parceiro_atual")
    body = deepen(client, body, "vinculo", [{"variable_id": "coabitacao", "values": ["sim"]}])
    body = deepen(client, body, "voce", [{"variable_id": "mulher_trans", "values": ["sim"]}, {"variable_id": "idade", "values": ["30_59"]}])
    sections = {s["title"]: s["items"] for s in body["view"]["professional_summary"]["sections"]}
    context = next(items for title, items in sections.items() if title.startswith("Contexto informado"))
    labels = {i["label"]: i["answer"] for i in context}
    assert labels["Moram juntos"] == "Sim, moramos juntos" and labels["Idade"] == "De 30 a 59 anos"
    assert "Mulher trans ou travesti" not in labels  # tema sensível: ela decide contar pessoalmente


def test_matriz_de_variaveis_gerada_da_base(kb):
    from aegis.panorama.docs import render

    text = render(kb)
    assert all(axis.title in text for axis in kb.panorama.axes.values())
    assert "R-CTX-IDOSA-01" in text and "Violência vicária" in text

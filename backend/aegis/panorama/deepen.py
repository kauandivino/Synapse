"""Aplica um aprofundamento (um eixo) ao estado da sessão.

Regras de segurança:

* só ids de opções do catálogo entram: nenhum texto livre, nenhum nome (o mapa de pessoas
  guarda só tipo e papéis);
* item do FONAR marcado numa lista vira fato confirmado; desmarcar não nega nada — corrigir
  um fator é feito em "Suas respostas", de forma explícita;
* "Nada disso" nega só os itens de contexto da lista, nunca fatores do FONAR;
* mudar uma resposta já dada é registrado como correção e aparece em "o que mudou";
* pergunta que não se aplica (condição falsa) é ignorada em silêncio;
* equivalência declarada (axioma do contexto para um item do FONAR, ex.: documentos retidos =
  impedir o acesso a documentos) vale na hora em que ela conta: se antes ela tinha dito "não" ao
  item genérico, a resposta específica e mais recente passa a valer como "sim" — registrado como
  correção e dito com todas as letras em "o que mudou" (nunca em silêncio).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..contracts.api import ContextAnswerInput, DeepenInput, PersonInput
from ..contracts.common import EventKind, FactSource, FactStatus
from ..contracts.knowledge import ContextVariable
from ..contracts.session import ContextEntry, PersonEntry, SessionState
from ..errors import InvalidInput
from ..knowledge.base import KnowledgeBase
from ..sentinel.state import record_context, record_fact
from .derive import atom_statuses, kleene_valuation, visible_variables

_SIGNAL_PRIORITY = ("autolesao", "desesperanca", "medo", "angustia", "culpa", "ambivalencia")


@dataclass
class DeepenOutcome:
    corrections: list[str] = field(default_factory=list)
    equivalences: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)


def apply_deepen(kb: KnowledgeBase, state: SessionState, deepen: DeepenInput) -> DeepenOutcome:
    panorama = kb.panorama
    axis = panorama.axes.get(deepen.axis_id)
    if axis is None:
        raise InvalidInput("eixo_inexistente")
    visible = visible_variables(kb, kleene_valuation(kb, state))
    outcome = DeepenOutcome()
    seen: set[str] = set()
    for answer in deepen.answers:
        variable = panorama.variables.get(answer.variable_id)
        if variable is None or variable.axis != axis.id:
            raise InvalidInput("variavel_fora_do_eixo")
        if variable.id in seen:
            raise InvalidInput("variavel_repetida")
        seen.add(variable.id)
        if not visible[variable.id]:
            continue
        if variable.kind == "fact":
            _apply_fact(kb, state, variable, answer, outcome)
        elif variable.kind == "single":
            _apply_single(state, variable, answer, outcome)
        else:
            _apply_multi(kb, state, variable, answer, outcome)
    if deepen.people is not None:
        if not axis.people:
            raise InvalidInput("pessoas_fora_do_eixo")
        _apply_people(kb, state, deepen.people)
    _apply_equivalences(kb, state, outcome)
    _apply_signals(state, outcome.signals)
    if axis.id not in state.axes_done:
        state.axes_done.append(axis.id)
    return outcome


def _record(kb: KnowledgeBase, state: SessionState, concept_id: str, status: FactStatus, outcome: DeepenOutcome) -> None:
    current = state.facts.get(concept_id)
    if current is not None and current.status == status:
        return
    correction = current is not None and current.status.is_definite
    question = kb.questions_by_concept[concept_id]
    record_fact(
        state,
        concept_id=concept_id,
        status=status,
        source=FactSource.DEEPENING,
        kind=EventKind.CORRECTED if correction else EventKind.ANSWERED,
        question_id=question.id,
    )
    if question.id not in state.asked:
        state.asked.append(question.id)
    if correction:
        outcome.corrections.append(kb.concepts[concept_id].label_simple)


def _apply_fact(kb: KnowledgeBase, state: SessionState, variable: ContextVariable, answer: ContextAnswerInput, outcome: DeepenOutcome) -> None:
    assert variable.concept_id is not None
    if len(answer.values) > 1:
        raise InvalidInput("resposta_multipla_em_pergunta_simples")
    option_id = "prefiro_nao" if answer.refused else (answer.values[0] if answer.values else None)
    if option_id is None:
        return  # sem resposta: nada muda
    option = kb.questions_by_concept[variable.concept_id].option(option_id)
    if option is None:
        raise InvalidInput("opcao_inexistente")
    _record(kb, state, variable.concept_id, option.status, outcome)


def _apply_single(state: SessionState, variable: ContextVariable, answer: ContextAnswerInput, outcome: DeepenOutcome) -> None:
    if answer.refused:
        new = ContextEntry(refused=True, turn=state.turn)
    else:
        if len(answer.values) != 1:
            if not answer.values:
                return
            raise InvalidInput("resposta_multipla_em_pergunta_simples")
        option = next((o for o in variable.options if o.id == answer.values[0]), None)
        if option is None:
            raise InvalidInput("opcao_inexistente")
        new = ContextEntry(refused=True, turn=state.turn) if option.refusal else ContextEntry(values=[option.id], turn=state.turn)
    old = state.context.get(variable.id)
    if old is not None and (old.values, old.refused) == (new.values, new.refused):
        return
    if old is not None and old.values and not old.refused:
        outcome.corrections.append(variable.label)
    state.context[variable.id] = new
    record_context(state, variable.id)


def _apply_multi(kb: KnowledgeBase, state: SessionState, variable: ContextVariable, answer: ContextAnswerInput, outcome: DeepenOutcome) -> None:
    options = {o.id: o for o in variable.options}
    values = list(dict.fromkeys(answer.values))
    if any(v not in options for v in values):
        raise InvalidInput("opcao_inexistente")
    if variable.max_selected is not None and len(values) > variable.max_selected:
        raise InvalidInput("itens_demais")
    if answer.none and values:
        raise InvalidInput("nada_disso_com_itens")
    for value in values:
        option = options[value]
        if option.concept_id is not None:
            _record(kb, state, option.concept_id, FactStatus.CONFIRMED, outcome)
        if option.signal is not None and option.signal not in outcome.signals:
            outcome.signals.append(option.signal)
    context_values = [v for v in values if options[v].concept_id is None]
    old = state.context.get(variable.id)
    new = ContextEntry(values=context_values, none=answer.none, refused=answer.refused, turn=state.turn)
    if old is not None and (old.values, old.none, old.refused) == (new.values, new.none, new.refused):
        return
    if old is not None:
        outcome.corrections.extend(options[v].label for v in old.values if v not in context_values and v in options)
    state.context[variable.id] = new
    record_context(state, variable.id)


def _apply_people(kb: KnowledgeBase, state: SessionState, people: list[PersonInput]) -> None:
    panorama = kb.panorama
    if len(people) > panorama.spec.max_people:
        raise InvalidInput("pessoas_demais")
    entries = []
    for index, person in enumerate(people, 1):
        roles = list(dict.fromkeys(person.roles))
        if person.kind not in panorama.person_kinds or not roles or any(r not in panorama.person_roles for r in roles):
            raise InvalidInput("pessoa_invalida")
        entries.append(PersonEntry(pid=f"p{index}", kind=person.kind, roles=roles))
    if [(p.kind, p.roles) for p in entries] != [(p.kind, p.roles) for p in state.people]:
        state.people = entries
        record_context(state, "pessoas")


def _apply_equivalences(kb: KnowledgeBase, state: SessionState, outcome: DeepenOutcome) -> None:
    """Resposta específica confirma o item equivalente do FONAR mesmo contra um "não" genérico anterior.

    Sem isso, o axioma criaria um conflito (o fator viraria "desconhecido" e o nível, "incompleto") justo
    quando ela contou mais. Só confirma, nunca nega; a negação continua exigindo resposta explícita.
    """
    atoms = atom_statuses(kb, state)
    for axiom in kb.axioms:
        if axiom.if_concept not in kb.atoms or axiom.then_status != FactStatus.CONFIRMED:
            continue
        if atoms.get(axiom.if_concept) != axiom.if_status:
            continue
        current = state.facts.get(axiom.then_concept)
        if current is None or current.status != FactStatus.DENIED:
            continue  # ausente ou não definido: o fecho lógico já completa como "sim"
        question = kb.questions_by_concept[axiom.then_concept]
        record_fact(
            state,
            concept_id=axiom.then_concept,
            status=FactStatus.CONFIRMED,
            source=FactSource.DEEPENING,
            kind=EventKind.CORRECTED,
            question_id=question.id,
        )
        outcome.equivalences.append(kb.concepts[axiom.then_concept].label_simple)


def _apply_signals(state: SessionState, signals: list[str]) -> None:
    """Sentimentos marcados adaptam o acolhimento (cartão de apoio, CVV) e nunca entram no CORE."""
    for signal in signals:
        if signal not in state.affect_flags:
            state.affect_flags.append(signal)
    ranked = [s for s in _SIGNAL_PRIORITY if s in signals]
    if ranked:
        state.pending_support = ranked[0]

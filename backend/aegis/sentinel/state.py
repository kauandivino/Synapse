"""SENTINEL — estado temporal da sessão por eventos (pré-projeto, eixo 03).

    S_{t+1} = T(S_t, evento_t)

Cada mudança de fato gera um ``ProtectionEvent`` (antes/depois, origem, turno).
Encaminhamentos simulados nunca alteram fatos: "encaminhado" não significa
"risco reduzido" (SHIELD INV-11).
"""

from __future__ import annotations

from ..contracts.assessment import Assessment
from ..contracts.common import EventKind, FactSource, FactStatus
from ..contracts.session import AssessmentSnapshot, Fact, ProtectionEvent, SessionState


def record_fact(
    state: SessionState,
    *,
    concept_id: str,
    status: FactStatus,
    source: FactSource,
    kind: EventKind,
    question_id: str | None = None,
) -> ProtectionEvent:
    previous = state.facts.get(concept_id)
    state.facts[concept_id] = Fact(
        concept_id=concept_id, status=status, source=source, turn=state.turn, question_id=question_id
    )
    event = ProtectionEvent(
        seq=len(state.events) + 1,
        kind=kind,
        turn=state.turn,
        concept_id=concept_id,
        status_before=previous.status if previous else None,
        status_after=status,
        source=source,
    )
    state.events.append(event)
    return event


def record_rejection(state: SessionState, concept_id: str) -> ProtectionEvent:
    """Candidato do texto livre rejeitado pela usuária: registra o evento, não cria fato."""
    event = ProtectionEvent(
        seq=len(state.events) + 1, kind=EventKind.TEXT_REJECTED, turn=state.turn, concept_id=concept_id
    )
    state.events.append(event)
    return event


def snapshot(state: SessionState, assessment: Assessment, *, origin: str = "triagem", axis_id: str | None = None) -> bool:
    """Acrescenta um ponto à linha do tempo quando a avaliação muda (marcando se veio da triagem ou do aprofundamento)."""
    point = AssessmentSnapshot(
        turn=state.turn,
        lower=assessment.lower,
        upper=assessment.upper,
        level=assessment.level,
        sufficiency=assessment.sufficiency,
        origin=origin,  # type: ignore[arg-type]
        axis_id=axis_id,
    )
    last = state.timeline[-1] if state.timeline else None
    if last and (last.lower, last.upper, last.level, last.sufficiency) == (
        point.lower,
        point.upper,
        point.level,
        point.sufficiency,
    ):
        return False
    state.timeline.append(point)
    return True


def record_context(state: SessionState, note: str) -> ProtectionEvent:
    """Mudança de contexto (PANORAMA): registra só qual variável mudou, nunca o conteúdo."""
    event = ProtectionEvent(seq=len(state.events) + 1, kind=EventKind.CONTEXT, turn=state.turn, note=note[:48])
    state.events.append(event)
    return event

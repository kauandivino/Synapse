"""Resumo para mostrar no atendimento, organizado pelos blocos do FONAR (Parte I).

Ponte com a rede de proteção sem integração: a própria mulher decide mostrar a tela
à profissional, evitando contar tudo de novo. Nada é gravado, baixado ou enviado.
"""

from __future__ import annotations

import re

from .contracts.api import ProfessionalSummary, SummaryItem, SummarySection
from .contracts.assessment import Assessment
from .contracts.common import FactSource, FactStatus
from .contracts.session import SessionState
from .knowledge.base import KnowledgeBase

_BLOCK = re.compile(r"Bloco (IV|III|II|I)\b")
_ITEM = re.compile(r"\bitem\s+[\d.]+")  # só "item 6": o detalhe entre parênteses já está no rótulo
_SECTIONS = {
    "I": "Bloco I — Histórico de violência",
    "II": "Bloco II — Sobre a pessoa que agride",
    "III": "Bloco III — Sobre a mulher",
    "IV": "Bloco IV — Outras informações",
    "complementar": "Itens complementares (não constam do FONAR)",
}
_ORDER = ("I", "II", "III", "IV", "complementar")
_ANSWER = {
    FactStatus.CONFIRMED: "Sim",
    FactStatus.DENIED: "Não",
    FactStatus.UNKNOWN: "Não sabe",
    FactStatus.REFUSED: "Prefere não responder",
    FactStatus.AMBIGUOUS: "Incerto",
}
_ORIGIN = {
    FactSource.FREE_TEXT: " · relatado com as próprias palavras",
    FactSource.BLOCK: " · lista de marcação",
    FactSource.CORRECTION: " · corrigido pela usuária",
    FactSource.DEEPENING: " · contado na análise completa",
}
_CONTEXT_TITLE = "Contexto informado (análise completa, não consta do FONAR)"


def build_professional_summary(kb: KnowledgeBase, state: SessionState, assessment: Assessment) -> ProfessionalSummary:
    sections: dict[str, list[SummaryItem]] = {}
    ordered_facts = sorted(state.facts.items(), key=lambda item: kb.questions_by_concept[item[0]].fonar_order)
    for concept_id, fact in ordered_facts:
        concept = kb.concepts[concept_id]
        match = _BLOCK.search(concept.fonar_ref or "")
        key = match.group(1) if match else "complementar"
        item = _ITEM.search(concept.fonar_ref or "")
        item_ref = item.group(0) if item else ""
        label = f"{concept.label_simple} ({item_ref})" if item_ref else concept.label_simple
        sections.setdefault(key, []).append(SummaryItem(label=label, answer=_ANSWER[fact.status] + _ORIGIN.get(fact.source, "")))

    if assessment.level is None:
        level_text = "Orientação do AEGIS: avaliação incompleta (faltaram respostas importantes)."
    else:
        level_text = (
            f"Orientação do AEGIS (protótipo experimental, sem validação clínica): nível {assessment.level} — "
            f"{kb.levels[assessment.level].name}."
        )
    blocks = [SummarySection(title=_SECTIONS[k], items=sections[k]) for k in _ORDER if k in sections]
    context = _context_items(kb, state)
    if context:
        blocks.append(SummarySection(title=_CONTEXT_TITLE, items=context))
    return ProfessionalSummary(
        title=kb.texts.professional_summary_title,
        intro=kb.texts.professional_summary_intro,
        level_text=level_text,
        sections=blocks,
    )


def _context_items(kb: KnowledgeBase, state: SessionState) -> list[SummaryItem]:
    """Respostas de contexto, sem temas sensíveis (ela conta pessoalmente, se quiser) e sem nomes."""
    items: list[SummaryItem] = []
    for variable in kb.panorama.variables.values():
        entry = state.context.get(variable.id)
        if entry is None or entry.refused or variable.sensitive or variable.kind == "fact":
            continue
        labels = {o.id: o.label for o in variable.options}
        chosen = [labels[v] for v in entry.values if v in labels]
        if chosen:
            items.append(SummaryItem(label=variable.label, answer="; ".join(chosen)))
    if state.people:
        kinds = kb.panorama.person_kinds
        roles = kb.panorama.person_roles
        described = [f"{kinds[p.kind].label} ({', '.join(roles[r].label.lower() for r in p.roles)})" for p in state.people]
        items.append(SummaryItem(label="Pessoas no mapa (sem nomes)", answer="; ".join(described)))
    return items

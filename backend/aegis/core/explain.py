"""Explicação em linguagem simples (requisito R05), gerada por modelo de texto.

Nenhum LLM participa daqui: a explicação é montada a partir da trilha de
inferência, com textos revisados da base de conhecimento.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..contracts.assessment import PendingItem, ReasonItem, RuleTrace
from ..contracts.common import FactStatus, Sufficiency, Tier
from .logic import TV

if TYPE_CHECKING:  # evita ciclo de importação em tempo de execução
    from ..knowledge.base import KnowledgeBase
    from .engine import Bounds

_TIER_ORDER = {Tier.CRITICO: 0, Tier.LETALIDADE: 1, Tier.VIOLENCIA: 2, Tier.AGRAVANTE: 3}


@dataclass(frozen=True)
class Explanation:
    increasing: list[ReasonItem]
    protective: list[ReasonItem]
    denied_severe: list[ReasonItem]
    vulnerabilities: list[ReasonItem]
    pending: list[PendingItem]
    summary: str


def _reason(kb: KnowledgeBase, concept_id: str) -> ReasonItem:
    concept = kb.concepts[concept_id]
    return ReasonItem(
        concept_id=concept.id,
        label=concept.label_simple,
        why=concept.why,
        tier=concept.tier,
        fonar_ref=concept.fonar_ref,
        source_ids=list(concept.source_ids),
    )


def _join(items: Sequence[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " e " + items[-1]


def build_explanation(
    kb: KnowledgeBase,
    bounds: Bounds,
    valuation: Mapping[str, TV],
    traces: Sequence[RuleTrace],
    decisive: Sequence[RuleTrace],
) -> Explanation:
    true_ids = [cid for cid, value in valuation.items() if value is TV.TRUE and cid in kb.concepts]
    increasing = sorted(
        (_reason(kb, cid) for cid in true_ids if kb.concepts[cid].tier in _TIER_ORDER),
        key=lambda r: (_TIER_ORDER[r.tier], r.concept_id),
    )
    protective = [_reason(kb, cid) for cid in sorted(true_ids) if kb.concepts[cid].tier == Tier.PROTECAO]
    vulnerabilities = [_reason(kb, cid) for cid in sorted(true_ids) if kb.concepts[cid].tier == Tier.VULNERABILIDADE]

    statuses = bounds.closure.statuses()
    denied_severe = [
        _reason(kb, cid)
        for cid in sorted(statuses)
        if statuses[cid] == FactStatus.DENIED
        and cid not in bounds.closure.conflicts
        and cid in kb.concepts
        and kb.concepts[cid].tier in (Tier.CRITICO, Tier.LETALIDADE)
    ]

    reach: dict[str, int] = {}
    for trace in traces:
        if trace.value == "U" and trace.level > bounds.lower:
            for cid in trace.pending:
                if cid in kb.concepts:
                    reach[cid] = max(reach.get(cid, 0), trace.level)
    pending = sorted(
        (PendingItem(concept_id=cid, label=kb.concepts[cid].label_simple, could_reach_level=lvl) for cid, lvl in reach.items()),
        key=lambda p: (-p.could_reach_level, p.concept_id),
    )

    summary = _summary(kb, bounds, decisive, increasing, pending)
    return Explanation(increasing, protective, denied_severe, vulnerabilities, pending, summary)


def _summary(
    kb: KnowledgeBase,
    bounds: Bounds,
    decisive: Sequence[RuleTrace],
    increasing: Sequence[ReasonItem],
    pending: Sequence[PendingItem],
) -> str:
    if bounds.sufficiency == Sufficiency.INSUFFICIENT:
        return (
            "Ainda não foi possível concluir: nenhum fator de risco foi confirmado, mas perguntas "
            "importantes ficaram sem resposta. Isso não significa que o risco seja baixo."
        )

    level_name = kb.levels[bounds.lower].name
    if bounds.lower == 1:
        return (
            f"Nível {level_name}: nenhum dos fatores de risco avaliados foi confirmado. "
            "Mesmo assim, vale manter atenção e buscar orientação se algo mudar."
        )

    text = f"Nível {level_name}. " + " ".join(d.explanation for d in decisive[:2])
    severe = [r.label for r in increasing if r.tier in (Tier.CRITICO, Tier.LETALIDADE)]
    if severe:
        text += f" Sinais de maior gravidade relatados: {_join(severe[:4]).lower()}."
    if bounds.sufficiency == Sufficiency.PARTIAL and pending:
        upper_name = kb.levels[bounds.upper].name
        text += f" Algumas respostas que faltaram podem elevar a avaliação até o nível {upper_name}."
    return text

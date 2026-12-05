"""Derivação dos átomos de contexto a partir das respostas (e do mapa de pessoas).

Três valores, como os fatos do CORE:

* confirmado: a resposta está no conjunto do átomo (ou alguém do mapa tem o papel);
* negado: ela respondeu outra coisa (ou marcou "Nada disso" numa lista);
* desconhecido: não respondeu, ou preferiu não dizer — nunca vira "não".
"""

from __future__ import annotations

from collections.abc import Mapping

from ..contracts.common import FactStatus
from ..contracts.session import SessionState
from ..core.closure import compute_closure
from ..core.logic import TV, evaluate
from ..knowledge.base import KnowledgeBase


def atom_statuses(kb: KnowledgeBase, state: SessionState) -> dict[str, FactStatus]:
    panorama = kb.panorama
    out: dict[str, FactStatus] = {}
    for atom in panorama.atoms.values():
        if atom.people is not None:
            roles, kinds = set(atom.people.roles), set(atom.people.kinds)
            if any(roles & set(p.roles) and (not kinds or p.kind in kinds) for p in state.people):
                out[atom.id] = FactStatus.CONFIRMED
            continue
        entry = state.context.get(atom.variable or "")
        if entry is None or entry.refused:
            continue
        variable = panorama.variables[atom.variable or ""]
        chosen = set(entry.values)
        if variable.kind == "single":
            if chosen:
                out[atom.id] = FactStatus.CONFIRMED if chosen & set(atom.values) else FactStatus.DENIED
        elif chosen & set(atom.values):
            out[atom.id] = FactStatus.CONFIRMED
        elif entry.none:
            out[atom.id] = FactStatus.DENIED
    return out


def merged_statuses(kb: KnowledgeBase, state: SessionState) -> dict[str, FactStatus]:
    """Fatos explícitos do FONAR + átomos de contexto: a entrada única do CORE, do PRISM e do SAFEGRAPH."""
    return {**state.explicit_statuses(), **atom_statuses(kb, state)}


def kleene_valuation(kb: KnowledgeBase, state: SessionState) -> dict[str, TV]:
    """Valoração completa (fatos derivados por axiomas incluídos), com desconhecido = ``U``."""
    return compute_closure(merged_statuses(kb, state), kb.axioms).valuation()


def closed_valuation(valuation: Mapping[str, TV], keys) -> dict[str, TV]:
    """Mundo fechado: o que ela não contou conta como falso (para direitos, forças e conexões)."""
    return {key: TV.TRUE if valuation.get(key) is TV.TRUE else TV.FALSE for key in keys}


def visible_variables(kb: KnowledgeBase, valuation: Mapping[str, TV]) -> dict[str, bool]:
    """Pergunta some só quando a condição é falsa (ex.: 'separação' quando o vínculo não é afetivo)."""
    out = {}
    for vid in kb.panorama.variables:
        cond = kb.panorama.show_if.get(vid)
        out[vid] = cond is None or evaluate(cond, valuation) is not TV.FALSE
    return out

"""Fecho ontológico: fatos derivados por axiomas e detecção de conflitos.

Regras de segurança:

* fato derivado nunca sobrescreve fato explícito;
* em conflito, um fator de risco confirmado explicitamente nunca é descartado;
  a negação conflitante vira incerteza (``UNKNOWN``) e gera pergunta de esclarecimento;
* "não sei", recusa e ambiguidade nunca viram negação.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from ..contracts.common import FactStatus
from ..contracts.knowledge import Axiom
from .logic import TV


@dataclass(frozen=True)
class EffectiveFact:
    concept_id: str
    status: FactStatus
    origin: str  # "explicita" | "derivada"
    via: tuple[str, ...]


@dataclass(frozen=True)
class ClosureResult:
    effective: dict[str, EffectiveFact]
    conflicts: frozenset[str]

    def status(self, concept_id: str) -> FactStatus:
        fact = self.effective.get(concept_id)
        return fact.status if fact else FactStatus.UNKNOWN

    def statuses(self) -> dict[str, FactStatus]:
        return {cid: fact.status for cid, fact in self.effective.items()}

    def valuation(self) -> dict[str, TV]:
        values: dict[str, TV] = {}
        for cid, fact in self.effective.items():
            if cid in self.conflicts:
                keep = fact.origin == "explicita" and fact.status == FactStatus.CONFIRMED
                values[cid] = TV.TRUE if keep else TV.UNKNOWN
            elif fact.status == FactStatus.CONFIRMED:
                values[cid] = TV.TRUE
            elif fact.status == FactStatus.DENIED:
                values[cid] = TV.FALSE
            else:
                values[cid] = TV.UNKNOWN
        return values


def compute_closure(explicit: Mapping[str, FactStatus], axioms: Sequence[Axiom]) -> ClosureResult:
    effective: dict[str, EffectiveFact] = {
        cid: EffectiveFact(cid, status, "explicita", ()) for cid, status in explicit.items()
    }
    conflicts: set[str] = set()

    def definite(cid: str) -> FactStatus | None:
        fact = effective.get(cid)
        return fact.status if fact and fact.status.is_definite else None

    changed = True
    while changed:
        changed = False
        for ax in axioms:
            if definite(ax.if_concept) != ax.if_status:
                continue
            antecedent = effective[ax.if_concept]
            current = effective.get(ax.then_concept)
            if current is not None and current.status.is_definite:
                if current.status != ax.then_status:
                    conflicts.update({ax.then_concept, ax.if_concept})
                continue
            # Ausente, "não sei", recusa ou ambíguo: a lógica completa o valor.
            effective[ax.then_concept] = EffectiveFact(
                ax.then_concept, ax.then_status, "derivada", antecedent.via + (ax.id,)
            )
            changed = True
    return ClosureResult(effective=effective, conflicts=frozenset(conflicts))

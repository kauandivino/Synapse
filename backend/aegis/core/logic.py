"""Lógica de três valores (Kleene) e gramática de condições do AEGIS CORE.

A gramática de regras não tem negação (só ``all``, ``any`` e ``at_least`` sobre
fatos confirmados). Isso garante monotonicidade por construção:

* confirmar um fator nunca reduz o nível;
* negar um fator nunca o aumenta;
* informação desconhecida nunca é tratada como negativa (vira ``UNKNOWN``).

Avaliar a mesma condição com ``UNKNOWN`` produz um intervalo honesto
[mínimo garantido, máximo possível] para o nível — sem probabilidades inventadas.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any, Union

from ..contracts.common import FactStatus


class TV(Enum):
    TRUE = "T"
    FALSE = "F"
    UNKNOWN = "U"


# ------------------------------------------------------------------ condições de regras


@dataclass(frozen=True)
class Atom:
    concept_id: str


@dataclass(frozen=True)
class AllOf:
    items: tuple[Cond, ...]


@dataclass(frozen=True)
class AnyOf:
    items: tuple[Cond, ...]


@dataclass(frozen=True)
class AtLeast:
    n: int
    items: tuple[Cond, ...]


Cond = Union[Atom, AllOf, AnyOf, AtLeast]


class ConditionError(ValueError):
    pass


def _expand_items(raw_items: Any, groups: Mapping[str, tuple[str, ...]], known: set[str]) -> tuple[Cond, ...]:
    if not isinstance(raw_items, list) or not raw_items:
        raise ConditionError("lista de condições vazia ou inválida")
    out: list[Cond] = []
    for item in raw_items:
        if isinstance(item, str) and item.startswith("@"):
            group = groups.get(item[1:])
            if not group:
                raise ConditionError(f"grupo de tier desconhecido ou vazio: {item}")
            out.extend(Atom(cid) for cid in group)
        else:
            out.append(parse_condition(item, groups, known))
    return tuple(out)


def parse_condition(raw: Any, groups: Mapping[str, tuple[str, ...]], known: set[str]) -> Cond:
    """Compila a condição JSON. Rejeita qualquer construção fora da gramática."""
    if isinstance(raw, str):
        if raw.startswith("@"):
            return AnyOf(_expand_items([raw], groups, known))
        if raw not in known:
            raise ConditionError(f"conceito desconhecido: {raw}")
        return Atom(raw)
    if isinstance(raw, dict):
        keys = set(raw)
        if keys == {"all"}:
            return AllOf(_expand_items(raw["all"], groups, known))
        if keys == {"any"}:
            return AnyOf(_expand_items(raw["any"], groups, known))
        if keys == {"at_least", "of"}:
            n = raw["at_least"]
            items = _expand_items(raw["of"], groups, known)
            if not isinstance(n, int) or not 1 <= n <= len(items):
                raise ConditionError(f"at_least inválido: {n} de {len(items)}")
            return AtLeast(n, items)
        raise ConditionError(f"construção não permitida (gramática sem negação): {sorted(keys)}")
    raise ConditionError(f"tipo de condição inválido: {type(raw).__name__}")


def atoms_of(cond: Cond) -> frozenset[str]:
    if isinstance(cond, Atom):
        return frozenset({cond.concept_id})
    return frozenset().union(*(atoms_of(item) for item in cond.items))


def evaluate(cond: Cond, valuation: Mapping[str, TV]) -> TV:
    """Avaliação de Kleene. Conceitos ausentes da valoração são ``UNKNOWN``."""
    if isinstance(cond, Atom):
        return valuation.get(cond.concept_id, TV.UNKNOWN)
    values = [evaluate(item, valuation) for item in cond.items]
    if isinstance(cond, AllOf):
        if TV.FALSE in values:
            return TV.FALSE
        return TV.TRUE if all(v is TV.TRUE for v in values) else TV.UNKNOWN
    if isinstance(cond, AnyOf):
        if TV.TRUE in values:
            return TV.TRUE
        return TV.FALSE if all(v is TV.FALSE for v in values) else TV.UNKNOWN
    true_count = sum(v is TV.TRUE for v in values)
    unknown_count = sum(v is TV.UNKNOWN for v in values)
    if true_count >= cond.n:
        return TV.TRUE
    if true_count + unknown_count < cond.n:
        return TV.FALSE
    return TV.UNKNOWN


def supporting_atoms(cond: Cond, valuation: Mapping[str, TV]) -> list[str]:
    """Átomos verdadeiros que sustentam a condição (para a trilha de evidência)."""
    return sorted(cid for cid in atoms_of(cond) if valuation.get(cid) is TV.TRUE)


def pending_atoms(cond: Cond, valuation: Mapping[str, TV]) -> list[str]:
    return sorted(cid for cid in atoms_of(cond) if valuation.get(cid, TV.UNKNOWN) is TV.UNKNOWN)


# ------------------------------------------------------------------ gatilhos de necessidades e ações


@dataclass(frozen=True)
class LevelGte:
    n: int


@dataclass(frozen=True)
class IsConfirmed:
    concept_id: str


@dataclass(frozen=True)
class IsDenied:
    concept_id: str


@dataclass(frozen=True)
class Always:
    pass


@dataclass(frozen=True)
class HasSignal:
    """Sinal de acolhimento (ex.: 'autolesao'). Só dispara ações de apoio; o CORE nunca o lê."""

    name: str


@dataclass(frozen=True)
class TAll:
    items: tuple[Trigger, ...]


@dataclass(frozen=True)
class TAny:
    items: tuple[Trigger, ...]


Trigger = Union[LevelGte, IsConfirmed, IsDenied, Always, HasSignal, TAll, TAny]


def parse_trigger(raw: Any, known: set[str], signals: frozenset[str] = frozenset()) -> Trigger:
    if not isinstance(raw, dict) or len(raw) != 1:
        raise ConditionError(f"gatilho inválido: {raw!r}")
    (key, value), = raw.items()
    if key == "always":
        if value is not True:
            raise ConditionError("'always' deve ser true")
        return Always()
    if key == "signal":
        if value not in signals:
            raise ConditionError(f"sinal desconhecido: {value}")
        return HasSignal(value)
    if key == "level_gte":
        if not isinstance(value, int) or not 1 <= value <= 4:
            raise ConditionError(f"level_gte inválido: {value}")
        return LevelGte(value)
    if key in ("confirmed", "denied"):
        if value not in known:
            raise ConditionError(f"conceito desconhecido no gatilho: {value}")
        return IsConfirmed(value) if key == "confirmed" else IsDenied(value)
    if key in ("all", "any"):
        if not isinstance(value, list) or not value:
            raise ConditionError(f"lista vazia em '{key}'")
        items = tuple(parse_trigger(item, known, signals) for item in value)
        return TAll(items) if key == "all" else TAny(items)
    raise ConditionError(f"chave de gatilho desconhecida: {key}")


def eval_trigger(
    trigger: Trigger,
    level: int,
    statuses: Mapping[str, FactStatus],
    signals: frozenset[str] = frozenset(),
) -> bool:
    """Gatilhos são bivalentes: só fatos efetivamente confirmados/negados contam."""
    if isinstance(trigger, Always):
        return True
    if isinstance(trigger, LevelGte):
        return level >= trigger.n
    if isinstance(trigger, IsConfirmed):
        return statuses.get(trigger.concept_id) == FactStatus.CONFIRMED
    if isinstance(trigger, IsDenied):
        return statuses.get(trigger.concept_id) == FactStatus.DENIED
    if isinstance(trigger, HasSignal):
        return trigger.name in signals
    if isinstance(trigger, TAll):
        return all(eval_trigger(t, level, statuses, signals) for t in trigger.items)
    return any(eval_trigger(t, level, statuses, signals) for t in trigger.items)

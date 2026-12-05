"""Resultado do AEGIS CORE: nível, intervalo, suficiência e trilha de evidência."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from .common import FactStatus, Sufficiency, Tier


class RuleTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str
    level: int
    title: str
    explanation: str
    value: Literal["T", "F", "U"]
    supporting: list[str]
    pending: list[str]
    source_ids: list[str]
    scoped: bool = False  # regra de contexto (PANORAMA)
    awaiting: list[str] = []  # átomos de contexto que ela ainda não informou e de que a regra depende


class ReasonItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept_id: str
    label: str
    why: str | None
    tier: Tier
    fonar_ref: str | None
    source_ids: list[str]


class PendingItem(BaseModel):
    """Conceito ainda sem resposta que poderia elevar o nível até ``could_reach_level``."""

    model_config = ConfigDict(extra="forbid")

    concept_id: str
    label: str
    could_reach_level: int


class Counterfactual(BaseModel):
    """Se este fator confirmado fosse negado, qual seria o nível mínimo?"""

    model_config = ConfigDict(extra="forbid")

    concept_id: str
    label: str
    level_without: int
    decisive: bool


class EffectiveFactView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept_id: str
    status: FactStatus
    origin: Literal["explicita", "derivada"]
    via: list[str]
    conflict: bool


class Assessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    level: int | None
    lower: int
    upper: int
    sufficiency: Sufficiency
    emergency: bool
    decisive_rules: list[RuleTrace]
    rules: list[RuleTrace]
    increasing: list[ReasonItem]
    protective: list[ReasonItem]
    denied_severe: list[ReasonItem]
    vulnerabilities: list[ReasonItem]
    pending: list[PendingItem]
    conflicts: list[str]
    effective_facts: list[EffectiveFactView]
    counterfactuals: list[Counterfactual]
    summary: str
    knowledge_version: str
    rules_version: str
    knowledge_hash: str

    @property
    def effective_level(self) -> int:
        """Nível usado para planejar ações: o nível concluído ou o mínimo garantido."""
        return self.level if self.level is not None else self.lower

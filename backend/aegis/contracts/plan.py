"""Plano de ação do SAFEGRAPH: ações do catálogo e serviços verificados."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict


class NeedItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    need_id: str
    label: str
    weight: float
    mandatory_channel_id: str | None


class ServiceView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service_id: str
    name: str
    type: str
    scope: str
    channels: list[str]
    phone: str | None
    whatsapp: str | None
    address: str | None
    website: str | None
    hours: str | None
    is_24h: bool
    covers: list[str]
    source_url: str | None
    verified_at: date | None
    open_now: bool | None = None
    opening_note: str | None = None


class UnmetNeed(BaseModel):
    model_config = ConfigDict(extra="forbid")

    need_id: str
    label: str
    fallback_text: str


class ActionItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_id: str
    category: str
    title: str
    body: str
    steps: list[str]
    need_id: str | None
    channel: ServiceView | None
    services: list[ServiceView]


class ExcludedService(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service_id: str
    reason: str


class SolverTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method: str
    optimal: bool
    objective: float
    candidates_considered: int
    subsets_evaluated: int
    max_services: int
    excluded: list[ExcludedService]


class ActionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    level_used: int
    needs: list[NeedItem]
    top_actions: list[ActionItem]
    more_actions: list[ActionItem]
    services: list[ServiceView]
    mandatory_channels: list[ServiceView]
    unmet_needs: list[UnmetNeed]
    solver: SolverTrace

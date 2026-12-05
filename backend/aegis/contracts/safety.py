"""Decisão do SHIELD sobre uma resposta antes de chegar à interface."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class CheckResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invariant_id: str
    passed: bool
    reason_code: str | None = None
    detail: str | None = None


class SafetyDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["allow", "deny", "needs_review"]
    reason_codes: list[str]
    checks: list[CheckResult]
    policy_version: str

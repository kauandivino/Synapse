from __future__ import annotations

import dataclasses
from typing import Any

import pytest
from fastapi.testclient import TestClient

from aegis.api.app import create_app
from aegis.config import Settings
from aegis.contracts.common import RISK_TIERS, FactStatus
from aegis.core.engine import CoreEngine
from aegis.errors import LLMUnavailable
from aegis.knowledge.loader import load_knowledge
from aegis.llm.client import LLMResult
from aegis.runtime import Runtime, build_runtime


class FakeLLM:
    """LLM determinístico para testes: devolve o payload configurado ou falha."""

    def __init__(self, payload: dict[str, Any] | None = None, *, fail: bool = False):
        self.payload = payload or {"facts": []}
        self.fail = fail
        self.calls: list[tuple[str, str]] = []

    def complete_json(self, system: str, user: str, schema: dict[str, Any] | None = None) -> LLMResult:
        self.calls.append((system, user))
        self.schemas = getattr(self, "schemas", []) + [schema]
        if self.fail:
            raise LLMUnavailable("fake:erro")
        return LLMResult(data=self.payload, model="fake-model", latency_ms=1, attempts=())


@pytest.fixture(scope="session")
def settings() -> Settings:
    base = Settings.from_env()
    return dataclasses.replace(
        base,
        env="test",
        session_secret="segredo-de-teste-123456789",
        llm_enabled=False,
        demo_access_code=None,
        rate_limit_per_minute=10_000,
    )


@pytest.fixture(scope="session")
def kb(settings):
    return load_knowledge(settings.knowledge_dir)


@pytest.fixture(scope="session")
def engine(kb):
    return CoreEngine(kb)


@pytest.fixture
def runtime(settings) -> Runtime:
    return build_runtime(settings, use_configured_llm=False)


def runtime_with_llm(settings: Settings, llm: FakeLLM) -> Runtime:
    return build_runtime(settings, llm=llm)


@pytest.fixture
def client(runtime) -> TestClient:
    return TestClient(create_app(runtime))


@pytest.fixture(scope="session")
def all_denied(kb) -> dict[str, FactStatus]:
    return {cid: FactStatus.DENIED for cid in kb.concepts_in_tier(*RISK_TIERS)}

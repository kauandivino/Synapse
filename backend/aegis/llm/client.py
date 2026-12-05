"""Cliente para APIs compatíveis com OpenAI (Groq por padrão), com failover entre modelos.

Usado exclusivamente para extrair candidatos a fatos em JSON. Nunca recebe
ferramentas, nunca executa ações e nunca gera texto exibido como orientação.
Logs registram modelo, desfecho e latência — nunca conteúdo.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from ..errors import LLMUnavailable

logger = logging.getLogger("aegis.llm")


@dataclass(frozen=True)
class LLMAttempt:
    model: str
    outcome: str
    latency_ms: int


@dataclass(frozen=True)
class LLMResult:
    data: dict[str, Any]
    model: str
    latency_ms: int
    attempts: tuple[LLMAttempt, ...]


class JsonLLM(Protocol):
    def complete_json(self, system: str, user: str, schema: dict[str, Any] | None = None) -> LLMResult: ...


class OpenAICompatibleClient:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        models: tuple[str, ...],
        timeout_s: float = 9.0,
        reasoning_effort: str | None = "low",
        max_tokens: int = 1500,
        transport: httpx.BaseTransport | None = None,
    ):
        if not models:
            raise ValueError("ao menos um modelo é necessário")
        self._base_url = base_url.rstrip("/")
        self._models = models
        self._reasoning_effort = reasoning_effort
        self._max_tokens = max_tokens
        self._http = httpx.Client(
            timeout=httpx.Timeout(timeout_s, connect=min(4.0, timeout_s)),
            headers={"Authorization": f"Bearer {api_key}", "User-Agent": "aegis-prototype/0.1"},
            transport=transport,
        )

    @property
    def models(self) -> tuple[str, ...]:
        return self._models

    def complete_json(self, system: str, user: str, schema: dict[str, Any] | None = None) -> LLMResult:
        attempts: list[LLMAttempt] = []
        for model in self._models:
            started = time.perf_counter()
            outcome, data = self._try_model(model, system, user, schema)
            if outcome == "http_400" and schema is not None:
                # Modelo sem suporte a esquema estrito: repete em modo JSON simples (validado depois por Pydantic).
                attempts.append(LLMAttempt(model, "esquema_nao_suportado", int((time.perf_counter() - started) * 1000)))
                outcome, data = self._try_model(model, system, user, None)
            latency_ms = int((time.perf_counter() - started) * 1000)
            attempts.append(LLMAttempt(model, outcome, latency_ms))
            logger.info("llm_call model=%s outcome=%s latency_ms=%d", model, outcome, latency_ms)
            if outcome == "ok" and data is not None:
                return LLMResult(data=data, model=model, latency_ms=latency_ms, attempts=tuple(attempts))
        raise LLMUnavailable(", ".join(f"{a.model}:{a.outcome}" for a in attempts))

    def _try_model(
        self, model: str, system: str, user: str, schema: dict[str, Any] | None
    ) -> tuple[str, dict[str, Any] | None]:
        response_format: dict[str, Any] = (
            {"type": "json_schema", "json_schema": {"name": "saida", "strict": True, "schema": schema}}
            if schema is not None
            else {"type": "json_object"}
        )
        payload: dict[str, Any] = {
            "model": model,
            "temperature": 0,
            "response_format": response_format,
            "max_completion_tokens": self._max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        if self._reasoning_effort:
            payload["reasoning_effort"] = self._reasoning_effort
        try:
            response = self._http.post(f"{self._base_url}/chat/completions", json=payload)
        except httpx.TimeoutException:
            return "timeout", None
        except httpx.HTTPError:
            return "erro_de_rede", None
        if response.status_code != 200:
            return f"http_{response.status_code}", None
        try:
            content = response.json()["choices"][0]["message"]["content"]
            data = json.loads(content)
        except (KeyError, IndexError, TypeError, ValueError):
            return "json_invalido", None
        if not isinstance(data, dict):
            return "json_nao_objeto", None
        return "ok", data

    def close(self) -> None:
        self._http.close()

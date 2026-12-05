"""FORTRESS — middleware ASGI de segurança e privacidade.

* cabeçalhos: no-store, no-referrer, nosniff, frame DENY, CSP restritiva, sem
  câmera/microfone/geolocalização;
* limite de corpo da requisição (protege contra abuso e evita relatos enormes);
* log de acesso mínimo: método, rota, status e latência — nunca corpo, consulta
  ou IP.
"""

from __future__ import annotations

import json
import logging
import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("aegis.access")

_BASE_HEADERS: tuple[tuple[bytes, bytes], ...] = (
    (b"cache-control", b"no-store, max-age=0"),
    (b"pragma", b"no-cache"),
    (b"referrer-policy", b"no-referrer"),
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
    (b"cross-origin-resource-policy", b"same-origin"),
)
_API_CSP = (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
_DOCS_PREFIXES = ("/api/docs", "/api/openapi.json")


class SecurityMiddleware:
    def __init__(self, app: ASGIApp, *, max_body_bytes: int):
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path: str = scope.get("path", "")
        started = time.perf_counter()
        status_holder = {"status": 500}

        declared = next((v for k, v in scope.get("headers", []) if k == b"content-length"), None)
        if declared is not None and declared.isdigit() and int(declared) > self.max_body_bytes:
            await self._reject(send, 413, "corpo_grande_demais")
            self._log(scope, 413, started)
            return

        received = {"bytes": 0}

        async def limited_receive() -> Message:
            message = await receive()
            if message["type"] == "http.request":
                received["bytes"] += len(message.get("body", b""))
                if received["bytes"] > self.max_body_bytes:
                    raise _BodyTooLarge()
            return message

        async def secured_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                status_holder["status"] = message["status"]
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"cache-control"]
                headers.extend(_BASE_HEADERS)
                if not path.startswith(_DOCS_PREFIXES):
                    headers.append(_API_CSP)
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, limited_receive, secured_send)
        except _BodyTooLarge:
            await self._reject(send, 413, "corpo_grande_demais")
            status_holder["status"] = 413
        self._log(scope, status_holder["status"], started)

    @staticmethod
    async def _reject(send: Send, status: int, code: str) -> None:
        body = json.dumps({"error": code}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), *_BASE_HEADERS],
            }
        )
        await send({"type": "http.response.body", "body": body})

    @staticmethod
    def _log(scope: Scope, status: int, started: float) -> None:
        logger.info(
            "%s %s status=%d ms=%d",
            scope.get("method", "-"),
            scope.get("path", "-"),
            status,
            int((time.perf_counter() - started) * 1000),
        )


class _BodyTooLarge(Exception):
    pass

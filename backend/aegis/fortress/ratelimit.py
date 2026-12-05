"""Limite de requisições por cliente, em memória (melhor esforço por instância).

O IP nunca é armazenado em claro: vira um hash com sal aleatório por processo,
mantido só pela janela de tempo do limite.
"""

from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections import deque


class RateLimiter:
    def __init__(self, window_s: float = 60.0, clock=time.monotonic):
        self._window = window_s
        self._clock = clock
        self._salt = secrets.token_bytes(16)
        self._hits: dict[tuple[str, str], deque[float]] = {}
        self._lock = threading.Lock()

    def _key(self, client: str) -> str:
        return hashlib.sha256(self._salt + client.encode()).hexdigest()[:16]

    def allow(self, client: str, group: str, limit: int) -> bool:
        now = self._clock()
        key = (self._key(client), group)
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] > self._window:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            if len(self._hits) > 10_000:  # poda simples para não crescer sem limite
                for stale in [k for k, v in self._hits.items() if not v or now - v[-1] > self._window]:
                    self._hits.pop(stale, None)
            return True

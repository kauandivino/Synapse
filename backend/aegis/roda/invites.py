"""Convites de uso único para a roda (fase 2, laboratório).

Só um serviço verificado da rede emite convite; a mulher digita o código para entrar. O servidor guarda
apenas o *hash* do código (SHA-256), o prazo e o serviço emissor; o código em si só existe na tela de
quem emitiu. Resgatar apaga o registro: o mesmo código nunca entra duas vezes, e depois da entrada não
sobra vínculo entre a participante e o serviço que a convidou.
"""

from __future__ import annotations

import hashlib
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass

# Sem 0/O, 1/I/L: fácil de ditar e de digitar.
_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
_GROUPS, _GROUP_LEN = 3, 4


class InviteError(ValueError):
    """Código inválido, expirado ou já usado (o motivo não é revelado a quem tenta)."""


@dataclass(frozen=True)
class Invite:
    code: str
    service_id: str
    expires_at: float


def normalize_code(code: str) -> str:
    return "".join(ch for ch in code.upper() if ch in _ALPHABET)


def _digest(code: str) -> str:
    return hashlib.sha256(normalize_code(code).encode()).hexdigest()


class InviteBook:
    def __init__(self, *, ttl_s: float = 72 * 3600, max_open: int = 500, clock: Callable[[], float] = time.monotonic):
        self.ttl_s = ttl_s
        self.max_open = max_open
        self.clock = clock
        self._open: dict[str, tuple[str, float]] = {}  # hash → (serviço, prazo)

    def issue(self, service_id: str) -> Invite:
        self._purge()
        if len(self._open) >= self.max_open:
            raise InviteError("limite_de_convites")
        raw = "".join(secrets.choice(_ALPHABET) for _ in range(_GROUPS * _GROUP_LEN))
        code = "-".join(raw[i : i + _GROUP_LEN] for i in range(0, len(raw), _GROUP_LEN))
        expires = self.clock() + self.ttl_s
        self._open[_digest(code)] = (service_id, expires)
        return Invite(code=code, service_id=service_id, expires_at=expires)

    def redeem(self, code: str) -> None:
        """Consome o convite. Erro único para inválido, expirado ou usado: não ajuda quem tenta adivinhar."""
        if len(normalize_code(code)) != _GROUPS * _GROUP_LEN:
            raise InviteError("convite_invalido")
        entry = self._open.pop(_digest(code), None)
        if entry is None or entry[1] < self.clock():
            raise InviteError("convite_invalido")

    @property
    def open_count(self) -> int:
        self._purge()
        return len(self._open)

    def _purge(self) -> None:
        now = self.clock()
        for key in [k for k, (_, exp) in self._open.items() if exp < now]:
            del self._open[key]

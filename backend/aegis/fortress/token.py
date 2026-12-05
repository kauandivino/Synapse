"""FORTRESS — sessão sem estado no servidor, cifrada e autenticada no cliente.

O estado da sessão viaja como token opaco (AES-256-GCM): o servidor não guarda
nada entre requisições, o navegador mantém o token apenas em memória e qualquer
adulteração é detectada. A expiração por inatividade (padrão 15 min) e por tempo
máximo é verificada no servidor a cada turno.
"""

from __future__ import annotations

import base64
import hashlib
import os
import zlib

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import ValidationError

from ..contracts.session import SessionState
from ..errors import SessionExpired, SessionInvalid

_VERSION = b"\x01"
_AAD = b"aegis-session-v1"
_MAX_PLAINTEXT = 256 * 1024


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class SessionCodec:
    def __init__(self, secret: str, *, idle_ttl_s: int, max_ttl_s: int):
        self._aead = AESGCM(hashlib.sha256(("aegis-session|" + secret).encode()).digest())
        self.idle_ttl_s = idle_ttl_s
        self.max_ttl_s = max_ttl_s

    def encode(self, state: SessionState) -> str:
        plaintext = zlib.compress(state.model_dump_json().encode("utf-8"), level=6)
        nonce = os.urandom(12)
        return _b64e(_VERSION + nonce + self._aead.encrypt(nonce, plaintext, _AAD))

    def decode(self, token: str, *, now: int) -> SessionState:
        try:
            raw = _b64d(token)
        except (ValueError, TypeError) as exc:
            raise SessionInvalid("token_mal_formado") from exc
        if len(raw) < 1 + 12 + 16 or raw[:1] != _VERSION:
            raise SessionInvalid("token_versao_invalida")
        try:
            compressed = self._aead.decrypt(raw[1:13], raw[13:], _AAD)
        except InvalidTag as exc:
            raise SessionInvalid("token_adulterado") from exc
        decompressor = zlib.decompressobj()
        try:
            plaintext = decompressor.decompress(compressed, _MAX_PLAINTEXT)
        except zlib.error as exc:
            raise SessionInvalid("token_corrompido") from exc
        if decompressor.unconsumed_tail:
            raise SessionInvalid("token_grande_demais")
        try:
            state = SessionState.model_validate_json(plaintext)
        except ValidationError as exc:
            raise SessionInvalid("estado_fora_do_esquema") from exc
        if now - state.last_activity_at > self.idle_ttl_s or now - state.created_at > self.max_ttl_s:
            raise SessionExpired("sessao_expirada")
        return state

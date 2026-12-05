"""Filtro de mensagens da roda (fase 2, laboratório): nada que identifique sai, crise vai para a mediadora.

Ordem das checagens (a primeira que decide vale, mas todas as razões são registradas):

1. **Forma**: vazia ou longa demais → bloqueada.
2. **Identificadores** (mesmo depurador da FORTRESS + links, @perfis, placas, bairro): bloqueada, com uma
   versão sugerida sem os identificadores. Nunca publica e nunca guarda o texto original.
3. **Perigo agora** (ele está aqui, vai me matar, socorro): retida e a autora vê 190 na hora.
4. **Autolesão** (detector de afeto do AEGIS): com evidência no léxico, retida, a autora vê 188 e a mediadora
   recebe alerta; só pelo modelo estatístico, publicada com 188 para a autora e alerta leve (não cala ninguém
   por um sinal fraco).
5. **Conselho arriscado** (léxico do SHIELD: confronto, culpa da vítima): retida para a mediadora decidir.

Só o que passa por tudo é publicado. O filtro não aprende com as mensagens e não guarda nada.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from ..affect.analyzer import AffectAnalyzer
from ..fortress.privacy import scrub
from ..shield.lexicon import SafetyLexicon
from ..textutil import normalize

Outcome = Literal["publicada", "retida", "bloqueada"]

MAX_CHARS = 600

# Nomes de leis e serviços públicos não identificam ninguém: protegidos antes do depurador de nomes.
_PUBLIC_NAMES = ("Lei Maria da Penha", "Maria da Penha", "Casa da Mulher Brasileira", "Cora Coralina")


def _marker(i: int) -> str:
    # Separador invisível (U+2063) em volta do índice: não casa com nenhum padrão do depurador.
    return f"⁣{i}⁣"

_EXTRA_PII: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("LINK", re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|br|net|org|me|ly)(?:/\S*)?\b", re.IGNORECASE), "[LINK]"),
    ("PERFIL", re.compile(r"(?<![\w.])@[A-Za-z0-9_.]{3,}"), "[PERFIL]"),
    ("PLACA", re.compile(r"\b[A-Z]{3}-?\d[A-Z0-9]\d{2}\b", re.IGNORECASE), "[PLACA]"),
    ("BAIRRO", re.compile(r"\b(?:bairro|jardim|vila|condom[ií]nio|residencial)\s+[^\n,.;]{2,40}", re.IGNORECASE), "[LOCAL]"),
)

_DANGER_NOW = re.compile(
    r"\b(?:ele|ela)\s+(?:esta|ta)\s+(?:aqui|vindo|na porta|chegando|batendo)\b"
    r"|\bvai me matar\b|\bsocorro\b|\bme ajud[ae]m? agora\b|\bestou trancada\b",
)

REASON_TEXT: dict[str, str] = {
    "vazia": "A mensagem está vazia.",
    "longa": f"A mensagem passou de {MAX_CHARS} caracteres. Tente dividir em partes.",
    "TELEFONE": "Tinha um número de telefone.",
    "EMAIL": "Tinha um e-mail.",
    "CPF": "Tinha um número de documento.",
    "CEP": "Tinha um CEP.",
    "ENDERECO": "Tinha um endereço.",
    "ENDEREÇO": "Tinha um endereço.",
    "NOME": "Tinha um nome de pessoa.",
    "NUMERO": "Tinha um número longo que pode identificar alguém.",
    "NÚMERO": "Tinha um número longo que pode identificar alguém.",
    "LINK": "Tinha um link.",
    "PERFIL": "Tinha um perfil de rede social.",
    "PLACA": "Tinha uma placa de veículo.",
    "BAIRRO": "Tinha o nome de um lugar.",
    "perigo_agora": "Parece que você pode estar em perigo agora. Ligue 190. A mediadora também foi avisada.",
    "autolesao": "Você não está sozinha. O CVV atende 24 horas no 188. A mediadora vai falar com você.",
    "conselho_arriscado": "A mediadora vai ler antes de publicar, para cuidar de todas no grupo.",
    "cuidado": "Mensagem publicada. Se estiver difícil, o CVV atende 24 horas no 188.",
}


@dataclass(frozen=True)
class Verdict:
    outcome: Outcome
    reasons: tuple[str, ...]
    text: str | None  # o que pode ser publicado (None se bloqueada)
    suggestion: str | None = None  # versão sem identificadores, quando bloqueada por eles
    support: tuple[str, ...] = field(default_factory=tuple)  # canais a mostrar para a autora (ex.: "190", "188")
    alert: bool = False  # avisar a mediadora

    @property
    def reason_texts(self) -> list[str]:
        return [REASON_TEXT.get(r, r) for r in self.reasons]


class MessageGuard:
    def __init__(self, lexicon: SafetyLexicon, affect: AffectAnalyzer):
        self.lexicon = lexicon
        self.affect = affect

    def check(self, raw: str) -> Verdict:
        text = (raw or "").strip()
        if not text:
            return Verdict("bloqueada", ("vazia",), None)
        if len(text) > MAX_CHARS:
            return Verdict("bloqueada", ("longa",), None)

        shielded = text
        for i, name in enumerate(_PUBLIC_NAMES):
            shielded = re.sub(re.escape(name), _marker(i), shielded, flags=re.IGNORECASE)
        scrubbed = scrub(shielded)
        clean = scrubbed.text
        kinds = [k for k, n in scrubbed.counts.items() if n]
        for kind, pattern, replacement in _EXTRA_PII:
            clean, n = pattern.subn(replacement, clean)
            if n:
                kinds.append(kind)
        for i, name in enumerate(_PUBLIC_NAMES):
            clean = clean.replace(_marker(i), name)
        if kinds:
            # Nunca devolve nem guarda o original: só a versão sem identificadores, como sugestão.
            return Verdict("bloqueada", tuple(dict.fromkeys(kinds)), None, suggestion=clean)

        folded = normalize(text)
        reasons: list[str] = []
        support: list[str] = []
        alert = False
        if _DANGER_NOW.search(folded):
            reasons.append("perigo_agora")
            support.append("190")
            alert = True
        affect = self.affect.analyze(text)
        soft_care = False
        if "autolesao" in affect.signals:
            if affect.sources.get("autolesao") == "modelo":
                # Só o modelo estatístico viu: não cala a mensagem, mas cuida (188 para ela, alerta leve à mediadora).
                soft_care = True
            else:
                reasons.append("autolesao")
                support.append("188")
            alert = True
        if self.lexicon.scan(text):
            reasons.append("conselho_arriscado")
        if reasons:
            return Verdict("retida", tuple(reasons), text, support=tuple(support), alert=alert)
        if soft_care:
            return Verdict("publicada", ("cuidado",), text, support=("188",), alert=True)
        return Verdict("publicada", (), text)

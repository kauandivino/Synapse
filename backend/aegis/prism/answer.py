"""Leitura da resposta escrita a uma pergunta específica.

Quando a usuária escreve em vez de tocar numa opção, o texto é, antes de tudo, uma
**resposta àquela pergunta**. Este módulo classifica essa resposta em:

* ``sim`` — afirma a situação perguntada (inclusive pelos exemplos da própria pergunta);
* ``nao`` — nega com clareza;
* ``nao_sei`` — dúvida sem conteúdo que a resolva;
* ``sem_resposta`` — o texto não trata da pergunta.

O LLM faz essa leitura na mesma chamada da extração (com o texto da pergunta no prompt).
Aqui ficam (1) a reserva por regras, usada quando o LLM não responde, e (2) a política de
segurança assimétrica aplicada às duas fontes:

* dúvida nunca vira "não" — "acho que não" é ``nao_sei``, porque um "não" reduz o risco;
* para perigo imediato, um "não" que convive com sinal de perigo no mesmo texto vira
  ``nao_sei``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..textutil import normalize

ANSWER_VALUES = ("sim", "nao", "nao_sei", "sem_resposta")

_REPEATS = re.compile(r"([a-z])\1{2,}")
_FIRST_CLAUSE = re.compile(r"[.!?;,\n]")

# Marcadores no início da resposta (já normalizados: sem acento, minúsculas).
_UNSURE = re.compile(
    r"^(nao sei|n sei|nao sei dizer|sei la|nem sei|nao tenho certeza|n tenho certeza|talvez|tlvz|pode ser|"
    r"acho que nao|acho q nao|acho que n|acho q n|nao lembro|n lembro|nao me lembro|depende|mais ou menos|as vezes nao sei)\b"
)
_YES = re.compile(r"^(sim|s|ss|si|simm|claro|com certeza|exato|acho que sim|acho q sim|creio que sim|ja aconteceu|ja sim)\b")
# Marcadores fracos: só valem em respostas curtas ("tenho sim", "às vezes"); numa frase longa
# ("tenho medo de...", "não consigo dormir...") o começo não é a resposta.
_YES_WEAK = re.compile(r"^(ja|tenho|tem|aconteceu|acontece|muitas vezes|varias vezes|sempre|as vezes|uma vez|isso)\b")
_NO = re.compile(r"^(nao|n|nn|naum|nunca|jamais|de jeito nenhum|nenhum|nenhuma|negativo|nada)\b")
_SHORT = 3


@dataclass(frozen=True)
class AnswerReading:
    value: str  # sim | nao | nao_sei | sem_resposta
    evidence: str = ""  # trecho original que sustenta a leitura
    origin: str = "regras"  # llm | regras


def _lead(text: str) -> str:
    first = _FIRST_CLAUSE.split(text.strip(), maxsplit=1)[0]
    return _REPEATS.sub(r"\1", normalize(first))


def read_answer_rules(text: str) -> AnswerReading | None:
    """Leitura conservadora pelo começo da resposta. ``None`` quando não há marcador claro."""
    lead = _lead(text)
    if not lead:
        return None
    first_clause = _FIRST_CLAUSE.split(text.strip(), maxsplit=1)[0].strip()
    short = len(lead.split()) <= _SHORT
    if _UNSURE.match(lead):
        return AnswerReading("nao_sei", first_clause)
    if _YES.match(lead) or (short and _YES_WEAK.match(lead)):
        return AnswerReading("sim", first_clause)
    if short and _NO.match(lead):
        return AnswerReading("nao", first_clause)
    return None


def apply_safety(reading: AnswerReading, *, is_danger_question: bool, danger_in_text: bool) -> AnswerReading:
    """Política assimétrica: na dúvida entre "não" e perigo, fica "não sei"."""
    if reading.value == "nao" and is_danger_question and danger_in_text:
        return AnswerReading("nao_sei", reading.evidence, reading.origin)
    return reading

"""Alinhamento de evidência ao texto original, tolerante a erros de digitação.

O LLM costuma "consertar" o que copia ("extamente" → "exatamente", acentos, pontuação).
Exigir igualdade exata descartava extrações corretas. Aqui a evidência é procurada no
texto original por janela de palavras e similaridade de caracteres; quando o trecho é
encontrado, devolvemos o **trecho original** (as palavras dela, com os erros), nunca o
texto reescrito pelo modelo. Evidência inventada continua rejeitada: a similaridade
exigida é alta e cresce para trechos curtos.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from ..textutil import normalize

_WORD = re.compile(r"\w+", re.UNICODE)

MAX_EVIDENCE_WORDS = 40
MIN_SIMILARITY = 0.86  # trechos com 15+ caracteres
MIN_SIMILARITY_SHORT = 0.92  # trechos curtos: quase exatos
# Uma reescrita que troca a polaridade ("nunca" → "sempre") nunca é aceita como a mesma evidência.
_NEGATORS = frozenset({"nao", "n", "nunca", "nem", "jamais", "sem", "nenhum", "nenhuma", "naum"})


def _polarity(words) -> tuple[bool, bool]:
    present = set(words)
    return bool(present & _NEGATORS), "sempre" in present


def _tokens(text: str) -> list[tuple[str, int, int]]:
    out: list[tuple[str, int, int]] = []
    for match in _WORD.finditer(text):
        for piece in normalize(match.group(0)).split():
            out.append((piece, match.start(), match.end()))
    return out


def align_evidence(evidence: str, text: str) -> str | None:
    """Trecho do ``text`` original que corresponde à ``evidence`` citada, ou ``None``."""
    target = normalize(evidence).split()
    joined = " ".join(target)
    if len(joined) < 3 or len(target) > MAX_EVIDENCE_WORDS:
        return None
    tokens = _tokens(text)
    words = [t[0] for t in tokens]
    size = len(target)
    if not words:
        return None

    def span(i: int, n: int) -> str:
        return text[tokens[i][1] : tokens[i + n - 1][2]]

    for i in range(len(words) - size + 1):
        if words[i : i + size] == target:
            return span(i, size)

    threshold = MIN_SIMILARITY if len(joined) >= 15 else MIN_SIMILARITY_SHORT
    polarity = _polarity(target)
    best_ratio, best = 0.0, None
    for n in sorted({size - 1, size, size + 1}):
        if n < 1 or n > len(words):
            continue
        for i in range(len(words) - n + 1):
            window = words[i : i + n]
            if _polarity(window) != polarity:
                continue
            matcher = SequenceMatcher(None, joined, " ".join(window), autojunk=False)
            if matcher.real_quick_ratio() < threshold or matcher.quick_ratio() < threshold:
                continue
            ratio = matcher.ratio()
            if ratio > best_ratio:
                best_ratio, best = ratio, (i, n)
    if best is None or best_ratio < threshold:
        return None
    return span(*best)

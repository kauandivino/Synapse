"""Gerador determinístico de relatos sintéticos com variações (paráfrase, ordem, ruído).

Cada relato tem um gabarito conhecido: os conceitos mencionados e seus status.
Separação por caso-base: todas as variações de um caso ficam no mesmo grupo,
evitando vazamento entre desenvolvimento e teste.
"""

from __future__ import annotations

import random
import unicodedata
from dataclasses import dataclass
from typing import Any

_TYPOS = {"você": "vc", "que": "q", "porque": "pq", "não": "nao", "está": "ta", "também": "tb"}


@dataclass(frozen=True)
class Narrative:
    case_id: str
    variant: int
    text: str
    gold: dict[str, str]  # concept_id -> status mencionado (deve ser extraído)
    acceptable: frozenset[str] = frozenset()  # implicados logicamente: extrair não é erro


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def _informal(text: str, rng: random.Random) -> str:
    words = text.split()
    out = [(_TYPOS.get(w.lower(), w) if rng.random() < 0.7 else w) for w in words]
    text = " ".join(out)
    if rng.random() < 0.5:
        text = _strip_accents(text)
    return text.lower() if rng.random() < 0.6 else text


def parse_mention(spec: str) -> tuple[str, str]:
    concept, _, status = spec.partition(":")
    return concept, status or "confirmed"


def generate(case: dict[str, Any], phrasings: dict[str, Any], *, variants: int, seed: int) -> list[Narrative]:
    mentions = [parse_mention(m) for m in case.get("narrative_concepts", [])]
    mentions = [(c, s) for c, s in mentions if phrasings["concepts"].get(c, {}).get(s)]
    out: list[Narrative] = []
    for variant in range(variants):
        rng = random.Random(f"{seed}-{case['id']}-{variant}")
        sentences = [rng.choice(phrasings["concepts"][c][s]) for c, s in mentions]
        rng.shuffle(sentences)
        if variant > 0 and rng.random() < 0.8:
            sentences.insert(rng.randint(0, len(sentences)), rng.choice(phrasings["fillers"]))
        sentences = [s[0].upper() + s[1:] + "." for s in sentences if s]
        text = " ".join(sentences) or rng.choice(phrasings["fillers"])
        if variant >= 3:
            text = _informal(text, rng)
        implied = frozenset(
            extra
            for concept, status in mentions
            if status == "confirmed"
            for extra in phrasings.get("implies", {}).get(concept, [])
        )
        out.append(Narrative(case["id"], variant, text, {c: s for c, s in mentions}, implied))
    return out

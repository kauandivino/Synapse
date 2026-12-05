"""FORTRESS — minimização de dados antes de qualquer envio externo.

Remove identificadores diretos (CPF, e-mail, telefone, CEP, endereço, nome
precedido de "se chama"/"nome dele é", prenomes brasileiros comuns e números
longos) do texto livre antes de enviá-lo ao modelo de linguagem e antes de ecoar
trechos na interface.

Limitação declarada: apelidos e nomes raros, fora da lista e sem marcador, não são detectados.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

_NAME_WORD = r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-zà-ÿ]+"
_NAMES_FILE = Path(__file__).with_name("first_names.txt")
_CUE = r"(?:\b(?:o|a|do|da|meu|minha|seu|sua|pro|pra|com o|com a|marido|ex|namorado|companheiro|filho|filha)\s+)"


def _fold(word: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", word.lower()) if not unicodedata.combining(c))


@lru_cache(maxsize=1)
def _first_names() -> frozenset[str]:
    lines = _NAMES_FILE.read_text(encoding="utf-8").splitlines()
    return frozenset(line.strip() for line in lines if line.strip() and not line.startswith("#"))


_WORDLIKE = re.compile(r"[A-Za-zÀ-ÿ]+")


def _scrub_first_names(text: str) -> tuple[str, int]:
    """Prenome da lista: maiúsculo em qualquer posição, ou minúsculo depois de 'o/a/meu/minha…'."""
    names = _first_names()
    count = 0
    out: list[str] = []
    last = 0
    for match in _WORDLIKE.finditer(text):
        word = match.group(0)
        if _fold(word) not in names:
            continue
        capitalized = word[0].isupper()
        cued = re.search(_CUE + r"$", text[max(0, match.start() - 20) : match.start()], re.IGNORECASE) is not None
        compound = count > 0 and not text[last : match.start()].strip()  # "joao paulo": colado ao prenome anterior
        if not (capitalized or cued or compound):
            continue
        out.append(text[last : match.start()])
        out.append("[NOME]")
        last = match.end()
        count += 1
    out.append(text[last:])
    merged = "".join(out)
    merged = re.sub(rf"\[NOME\](\s+{_NAME_WORD})+", "[NOME]", merged)  # sobrenomes logo após o prenome
    merged = re.sub(r"\[NOME\](\s+\[NOME\])+", "[NOME]", merged)  # nomes compostos
    return merged, count

_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    ("CPF", re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), "[CPF]"),
    ("CEP", re.compile(r"\b\d{5}-\d{3}\b"), "[CEP]"),
    (
        "TELEFONE",
        re.compile(r"(?:\+?55\s?)?(?:\(\d{2}\)\s?|\b\d{2}\s)?\b9?\d{4}[-\s]?\d{4}\b"),
        "[TELEFONE]",
    ),
    (
        "ENDERECO",
        re.compile(
            r"\b(?:rua|r\.|avenida|av\.|travessa|alameda|rodovia|estrada|quadra|qd\.?|lote|lt\.?|setor)\s+[^\n,.;]{1,60}",
            re.IGNORECASE,
        ),
        "[ENDEREÇO]",
    ),
    (
        "NOME",
        re.compile(rf"\b(se chama|chamad[oa]|nome dele é|nome dela é|nome é)\s+{_NAME_WORD}(?:\s+{_NAME_WORD})*"),
        r"\1 [NOME]",
    ),
    ("NUMERO", re.compile(r"\b\d{6,}\b"), "[NÚMERO]"),
)


@dataclass(frozen=True)
class ScrubResult:
    text: str
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def removed_anything(self) -> bool:
        return any(self.counts.values())


def scrub(text: str) -> ScrubResult:
    counts: dict[str, int] = {}
    for kind, pattern, replacement in _PATTERNS:
        text, n = pattern.subn(replacement, text)
        if n:
            counts[kind] = n
    text, n = _scrub_first_names(text)
    if n:
        counts["NOME"] = counts.get("NOME", 0) + n
    return ScrubResult(text=text, counts=counts)


def contains_pii(text: str) -> bool:
    """True se ainda houver identificador detectável (usado pelo SHIELD, INV-10)."""
    for kind, pattern, _ in _PATTERNS:
        for match in pattern.finditer(text):
            if kind == "NOME" and match.group(0).endswith("[NOME]"):
                continue
            return True
    return _scrub_first_names(text)[1] > 0

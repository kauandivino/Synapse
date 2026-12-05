"""Pré-processamento e vetorização TF-IDF compatíveis com o scikit-learn (char_wb e word n-grams)."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence

from ..textutil import normalize

NEGATORS = frozenset({"nao", "nunca", "jamais", "nem", "nenhum", "nenhuma", "ninguem", "sem"})
_WORD = re.compile(r"(?u)\b\w\w+\b")
_SPACES = re.compile(r"\s\s+")
_CLAUSES = re.compile(r"[.!?;\n]+|,\s*(?:mas|porem|porém|so que|só que)\s+|\s+mas\s+", re.IGNORECASE)


def preprocess(text: str) -> str:
    return normalize(text)


def preprocess_neg(text: str) -> str:
    """Marca os três tokens após uma negação com o prefixo 'neg_' (escopo de negação)."""
    out: list[str] = []
    scope = 0
    for token in normalize(text).split():
        if token in NEGATORS:
            out.append(token)
            scope = 3
        elif scope > 0:
            out.append("neg_" + token)
            scope -= 1
        else:
            out.append(token)
    return " ".join(out)


PREPROCESSORS: dict[str, Callable[[str], str]] = {"normalize": preprocess, "normalize_neg": preprocess_neg}


def split_clauses(text: str) -> list[str]:
    return [c.strip(" ,") for c in _CLAUSES.split(text) if c and len(c.strip(" ,")) >= 3]


def char_wb_ngrams(doc: str, min_n: int, max_n: int) -> list[str]:
    """Réplica de sklearn.feature_extraction.text.CountVectorizer._char_wb_ngrams."""
    grams: list[str] = []
    for word in _SPACES.sub(" ", doc).split():
        w = " " + word + " "
        w_len = len(w)
        for n in range(min_n, max_n + 1):
            offset = 0
            grams.append(w[offset : offset + n])
            while offset + n < w_len:
                offset += 1
                grams.append(w[offset : offset + n])
            if offset == 0:
                break
    return grams


def word_ngrams(doc: str, min_n: int, max_n: int) -> list[str]:
    """Réplica de CountVectorizer._word_ngrams com o token_pattern padrão."""
    tokens = _WORD.findall(doc)
    grams: list[str] = []
    for n in range(min_n, min(max_n, len(tokens)) + 1):
        grams.extend(" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1))
    return grams


class TfidfFeaturizer:
    def __init__(
        self,
        *,
        vocabulary: Mapping[str, int],
        idf: Sequence[float],
        analyzer: str,
        ngram_range: Sequence[int],
        sublinear_tf: bool,
        preprocessor: str,
    ):
        if analyzer not in ("char_wb", "word"):
            raise ValueError(f"analisador não suportado: {analyzer}")
        self.vocabulary = dict(vocabulary)
        self.idf = list(idf)
        self.analyzer = analyzer
        self.min_n, self.max_n = int(ngram_range[0]), int(ngram_range[1])
        self.sublinear_tf = sublinear_tf
        self.preprocess = PREPROCESSORS[preprocessor]

    def grams(self, text: str) -> list[str]:
        doc = self.preprocess(text)
        if self.analyzer == "char_wb":
            return char_wb_ngrams(doc, self.min_n, self.max_n)
        return word_ngrams(doc, self.min_n, self.max_n)

    def transform(self, text: str) -> dict[int, float]:
        counts = Counter(idx for gram in self.grams(text) if (idx := self.vocabulary.get(gram)) is not None)
        vector = {
            idx: ((1.0 + math.log(count)) if self.sublinear_tf else float(count)) * self.idf[idx]
            for idx, count in counts.items()
        }
        norm = math.sqrt(sum(v * v for v in vector.values()))
        return {idx: v / norm for idx, v in vector.items()} if norm > 0 else {}

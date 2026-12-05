"""Detector determinístico de sinais de emergência em texto livre (sem LLM).

Defesa em profundidade: funciona mesmo com o modelo de linguagem fora do ar.
Não cria fatos e nunca bloqueia a conversa. Separa três situações:

* **sinal** — perigo afirmado agora ("ele está na porta", "estou em perigo"): a interface
  mostra o 190 e o orquestrador propõe "perigo agora" para ela confirmar;
* **possível** — perigo dito com dúvida ou como possibilidade ("não sei se estou em
  perigo", "ele pode chegar a qualquer momento"): o 190 fica visível em todas as telas;
* **negado** — "não estou em perigo": nada acontece.

O escopo de negação e de dúvida é a oração (texto entre pontuações e conectivos como
"mas"), olhando poucas palavras antes do padrão. Letras repetidas são reduzidas
("socorroooo") para tolerar a escrita apressada.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..textutil import normalize

_SUBJECT = (
    r"(ele|ela|essa pessoa|esse homem|o agressor|a agressora|meu marido|meu ex marido|meu ex|meu companheiro|"
    r"meu namorado|meu ex namorado|o pai dos meus filhos|o pai do meu filho|o pai da minha filha)"
)
_ARRIVE = r"(chegar|aparecer|vir|voltar|entrar|bater na porta)"

_SIGNALS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AGRESSOR_PRESENTE", re.compile(rf"\b{_SUBJECT} (esta|ta|tah) (aqui|em casa|na porta|no portao|la fora|chegando|vindo|entrando)\b")),
    ("AGRESSAO_EM_CURSO", re.compile(r"\b(me )?(batendo|agredindo|ameacando|enforcando|sufocando|esfaqueando) (agora|neste momento|nesse momento)\b")),
    ("PEDIDO_SOCORRO", re.compile(r"\bsocoro\b|\bsocorro\b|\bme ajud\w* (agora|rapido|urgente)\b")),
    ("AMEACA_IMINENTE", re.compile(r"\bvai me matar (hoje|agora|ja)\b")),
    ("CARCERE", re.compile(r"\b(estou|to|tou) trancad[ao]\b|\bme trancou\b")),
    ("ARMADO_AGORA", re.compile(rf"\b{_SUBJECT} (esta|ta) armad[oa]\b|\bcom (uma )?(arma|faca|revolver) na mao\b")),
    ("PERIGO_AGORA", re.compile(r"\b(estou|to|tou|eu estou|eu to|ta|esta) em perigo\b|\bperigo agora\b|\bcorr(o|endo) perigo\b")),
)

# Perigo como possibilidade: nunca é emergência confirmada, mas mantém o 190 à vista.
_POSSIBLE: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PODE_CHEGAR", re.compile(rf"\b{_SUBJECT} (pode|podia|vai|deve) {_ARRIVE}\b|\b(pode|vai) {_ARRIVE} a qualquer (momento|hora)\b")),
    ("A_QUALQUER_MOMENTO", re.compile(r"\ba qualquer (momento|hora|instante)\b")),
    ("MEDO_QUE_CHEGUE", re.compile(r"\bmedo (que|de que|dele|de ele) (chegue|apareca|volte|venha|vim|vir)\b")),
    ("ESTA_PARA_CHEGAR", re.compile(rf"\b{_SUBJECT} (esta|ta) (para|pra|pr) chegar\b|\b(chega|volta) (daqui a pouco|logo|ja ja)\b")),
)

_PUNCT_BREAK = re.compile(r"[.!?;,\n]+")
_CONJ_BREAK = re.compile(r"\b(?:mas|porem|so que|entao|mais)\b")
_HEDGE = re.compile(
    r"\b(nao sei se|n sei se|nao sei|n sei|sei la|acho que|talvez|tlvz|sera que|pode ser que|nao tenho certeza|"
    r"nao sei dizer|nem sei se|nem sei)\b"
)
_NEGATION = re.compile(r"\b(nao|n|nunca|nem|jamais)\b")
_REPEATS = re.compile(r"([a-z])\1{2,}")
_SCOPE_WORDS = 6


@dataclass(frozen=True)
class EmergencyScan:
    signals: tuple[str, ...] = ()
    possible: tuple[str, ...] = ()
    evidence: str | None = None  # trecho normalizado do primeiro sinal (para alinhar ao original)

    @property
    def any(self) -> bool:
        return bool(self.signals or self.possible)


def _clauses(text: str) -> list[str]:
    clauses = []
    for part in _PUNCT_BREAK.split(text):
        normalized = _REPEATS.sub(r"\1", normalize(part))
        clauses += [c.strip() for c in _CONJ_BREAK.split(normalized) if c and c.strip()]
    return clauses


def _scope(clause: str, start: int) -> str:
    return " ".join(clause[:start].split()[-_SCOPE_WORDS:])


def scan_emergency(text: str) -> EmergencyScan:
    signals: list[str] = []
    possible: list[str] = []
    evidence: str | None = None
    for clause in _clauses(text):
        for signal_id, pattern in _SIGNALS:
            match = pattern.search(clause)
            if not match:
                continue
            scope = _scope(clause, match.start())
            if _HEDGE.search(scope):
                if signal_id not in possible:
                    possible.append(signal_id)
            elif _NEGATION.search(" ".join(scope.split()[-2:])):
                continue
            elif signal_id not in signals:
                signals.append(signal_id)
                evidence = evidence or match.group(0)
        for signal_id, pattern in _POSSIBLE:
            match = pattern.search(clause)
            negated = match is not None and _NEGATION.search(" ".join(_scope(clause, match.start()).split()[-2:]))
            if match and not negated and signal_id not in possible:
                possible.append(signal_id)
    return EmergencyScan(tuple(signals), tuple(possible), evidence)


def detect_emergency(text: str) -> list[str]:
    """Sinais de perigo afirmado agora (compatível com a versão anterior)."""
    return list(scan_emergency(text).signals)

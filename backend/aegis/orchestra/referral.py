"""ORCHESTRA — ciclo de vida de encaminhamento (pré-projeto, eixo 07, Figura 10).

    recomendado → autorizado → recebido → concluído
    pendente, indisponível ou cancelado acionam replanejamento no SAFEGRAPH.

Somente simulado no MVP: nenhum dado é enviado a órgãos públicos. Um
encaminhamento recomendado não equivale a atendimento realizado, e nenhuma
transição altera o nível de risco (SHIELD INV-11).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..contracts.common import ReferralStatus as R
from ..errors import InvalidTransition

ALLOWED: dict[R, frozenset[R]] = {
    R.RECOMENDADO: frozenset({R.AUTORIZADO, R.CANCELADO, R.INDISPONIVEL}),
    R.AUTORIZADO: frozenset({R.RECEBIDO, R.PENDENTE, R.INDISPONIVEL, R.CANCELADO}),
    R.RECEBIDO: frozenset({R.CONCLUIDO, R.PENDENTE, R.CANCELADO}),
    R.PENDENTE: frozenset({R.RECEBIDO, R.INDISPONIVEL, R.CANCELADO}),
    R.CONCLUIDO: frozenset(),
    R.INDISPONIVEL: frozenset(),
    R.CANCELADO: frozenset(),
}
REPLAN_TRIGGERS = frozenset({R.PENDENTE, R.INDISPONIVEL, R.CANCELADO})
TERMINAL = frozenset({R.CONCLUIDO, R.INDISPONIVEL, R.CANCELADO})


@dataclass(frozen=True)
class Referral:
    referral_id: str
    need_id: str
    service_id: str
    status: R
    history: tuple[tuple[str, str], ...]

    @classmethod
    def recommend(cls, referral_id: str, need_id: str, service_id: str, at: str) -> "Referral":
        return cls(referral_id, need_id, service_id, R.RECOMENDADO, ((at, R.RECOMENDADO.value),))

    def transition(self, new_status: R, at: str) -> "Referral":
        if new_status not in ALLOWED[self.status]:
            raise InvalidTransition(f"{self.status.value} → {new_status.value}")
        return Referral(
            self.referral_id, self.need_id, self.service_id, new_status, self.history + ((at, new_status.value),)
        )

    @property
    def needs_replan(self) -> bool:
        return self.status in REPLAN_TRIGGERS

    @property
    def terminal(self) -> bool:
        return self.status in TERMINAL

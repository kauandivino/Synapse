"""Enumerações compartilhadas por todos os módulos (contrato comum do pré-projeto, seção 19)."""

from __future__ import annotations

from enum import StrEnum


class FactStatus(StrEnum):
    CONFIRMED = "confirmed"
    DENIED = "denied"
    UNKNOWN = "unknown"
    REFUSED = "refused"
    AMBIGUOUS = "ambiguous"

    @property
    def is_definite(self) -> bool:
        return self in (FactStatus.CONFIRMED, FactStatus.DENIED)


class Tier(StrEnum):
    """Papel do conceito na avaliação. Só os tiers de risco entram nas regras."""

    CRITICO = "critico"
    LETALIDADE = "letalidade"
    VIOLENCIA = "violencia"
    AGRAVANTE = "agravante"
    VULNERABILIDADE = "vulnerabilidade"
    PROTECAO = "protecao"
    CONTEXTUAL = "contextual"


RISK_TIERS: tuple[Tier, ...] = (Tier.CRITICO, Tier.LETALIDADE, Tier.VIOLENCIA, Tier.AGRAVANTE)
SEVERE_TIERS: tuple[Tier, ...] = (Tier.CRITICO, Tier.LETALIDADE)


class FactSource(StrEnum):
    ANSWER = "resposta_direta"
    BLOCK = "lista_de_marcacao"
    FREE_TEXT = "texto_livre_confirmado"
    CORRECTION = "correcao"
    SYNTHETIC = "caso_sintetico"
    DEEPENING = "aprofundamento"


# Sinais afetivos: adaptam o acolhimento e ações de apoio. Nunca entram no CORE.
AFFECT_SIGNALS: tuple[str, ...] = ("autolesao", "medo", "angustia", "desesperanca", "culpa", "ambivalencia")


class Sufficiency(StrEnum):
    ADEQUATE = "adequada"
    PARTIAL = "parcial"
    INSUFFICIENT = "insuficiente"


class Phase(StrEnum):
    SAFETY_CHECK = "checagem_seguranca"
    DEVICE_UNSAFE = "dispositivo_inseguro"
    INTERVIEW = "entrevista"
    CONFIRM = "confirmacao"
    RESULT = "resultado"
    EMERGENCY = "emergencia"


class EventKind(StrEnum):
    ANSWERED = "resposta"
    TEXT_CONFIRMED = "texto_confirmado"
    TEXT_REJECTED = "texto_rejeitado"
    CORRECTED = "correcao"
    REFERRAL = "encaminhamento"
    CONTEXT = "contexto"


class ReferralStatus(StrEnum):
    """Ciclo de vida de encaminhamento (pré-projeto, Figura 10). Somente simulado no MVP."""

    RECOMENDADO = "recomendado"
    AUTORIZADO = "autorizado"
    RECEBIDO = "recebido"
    CONCLUIDO = "concluido"
    PENDENTE = "pendente"
    INDISPONIVEL = "indisponivel"
    CANCELADO = "cancelado"

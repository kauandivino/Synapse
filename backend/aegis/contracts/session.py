"""Estado de sessão: efêmero, cifrado no cliente, nunca persistido no servidor."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import EventKind, FactSource, FactStatus, Phase, Sufficiency


class Fact(BaseModel):
    """Fato explícito: só nasce de resposta direta, texto confirmado ou correção."""

    model_config = ConfigDict(extra="forbid")

    concept_id: str
    status: FactStatus
    source: FactSource
    turn: int
    question_id: str | None = None


class Candidate(BaseModel):
    """Candidato neural extraído de texto livre. Não é fato até ser confirmado."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    concept_id: str
    status: FactStatus
    excerpt: str = Field(max_length=200)
    origin: str = "llm"  # llm | modelo_local | ambos | regras
    # resposta (à pergunta em tela) | explicito | implicito | conjunto (leitura final) | regra (detector de emergência)
    kind: str = "explicito"


class NarrativeEntry(BaseModel):
    """Resposta escrita, já anonimizada, guardada só no token cifrado para a leitura do conjunto no final."""

    model_config = ConfigDict(extra="forbid")

    question_id: str | None = None
    text: str = Field(max_length=600)


class ProtectionEvent(BaseModel):
    """Evento do SENTINEL. Guarda transições, não o conteúdo relatado."""

    model_config = ConfigDict(extra="forbid")

    seq: int
    kind: EventKind
    turn: int
    concept_id: str | None = None
    status_before: FactStatus | None = None
    status_after: FactStatus | None = None
    source: FactSource | None = None
    note: str | None = None


class AssessmentSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    turn: int
    lower: int
    upper: int
    level: int | None
    sufficiency: Sufficiency
    origin: Literal["triagem", "aprofundamento"] = "triagem"
    axis_id: str | None = None


class ContextEntry(BaseModel):
    """Resposta de contexto (PANORAMA). Só ids de opções do catálogo: nenhum texto livre."""

    model_config = ConfigDict(extra="forbid")

    values: list[str] = Field(default_factory=list, max_length=12)
    none: bool = False  # "Nada disso" em listas
    refused: bool = False  # "Prefiro não dizer"
    turn: int = 0


class PersonEntry(BaseModel):
    """Pessoa do mapa (ecomapa): só tipo e papéis, nunca nome ou identificador."""

    model_config = ConfigDict(extra="forbid")

    pid: str = Field(pattern=r"^p\d{1,2}$")
    kind: str = Field(max_length=32)
    roles: list[str] = Field(default_factory=list, max_length=5)


class SessionState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["0.1"] = "0.1"
    session_id: str
    created_at: int
    last_activity_at: int
    knowledge_hash: str
    demo_mode: bool = True
    phase: Phase
    resume_phase: Phase | None = None
    device_safety: Literal["sim", "nao_sei", "nao"] | None = None
    facts: dict[str, Fact] = Field(default_factory=dict)
    asked: list[str] = Field(default_factory=list)
    clarified: list[str] = Field(default_factory=list)
    ambiguous: list[str] = Field(default_factory=list)
    pending_candidates: list[Candidate] = Field(default_factory=list)
    current_question_id: str | None = None
    events: list[ProtectionEvent] = Field(default_factory=list)
    timeline: list[AssessmentSnapshot] = Field(default_factory=list)
    turn: int = 0
    answered_count: int = 0
    ack_index: int = 0
    pending_ack: bool = False
    emergency_acknowledged: bool = False
    emergency_signal: bool = False
    current_block_members: list[str] = Field(default_factory=list)
    affect_flags: list[str] = Field(default_factory=list)
    pending_support: str | None = None
    # Pontos em aberto deixados para o final (conceito -> trecho que ela escreveu). Só voltam
    # como pergunta se ainda puderem mudar o nível; nunca travam a conversa.
    deferred: dict[str, str] = Field(default_factory=dict)
    final_checks: int = 0
    narrative: list[NarrativeEntry] = Field(default_factory=list)
    reconciled: bool = False
    # PANORAMA: contexto em oito eixos (aprofundamento opcional na análise completa).
    context: dict[str, ContextEntry] = Field(default_factory=dict)
    people: list[PersonEntry] = Field(default_factory=list, max_length=20)
    axes_done: list[str] = Field(default_factory=list)

    def explicit_statuses(self) -> dict[str, FactStatus]:
        return {cid: fact.status for cid, fact in self.facts.items()}

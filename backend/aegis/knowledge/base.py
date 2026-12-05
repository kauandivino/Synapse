"""Base de conhecimento carregada, validada e compilada (imutável)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from ..contracts.common import Tier
from ..contracts.knowledge import (
    CommunitySpec,
    MythSet,
    Action,
    AtomSpec,
    Axiom,
    AxisSpec,
    Concept,
    ConnectionPattern,
    ContextSpec,
    ContextVariable,
    FormSpec,
    LegalFrame,
    LegalRight,
    LevelSpec,
    Manifest,
    Need,
    PersonKind,
    PersonRole,
    PrismPolicy,
    Question,
    QuestionBlock,
    Rule,
    RuleSet,
    SafetyPolicy,
    ServiceCatalog,
    ServiceRecord,
    Source,
    StrengthSpec,
    Texts,
)
from ..core.logic import Cond, Trigger


@dataclass(frozen=True)
class CompiledRule:
    rule: Rule
    condition: Cond
    atoms: frozenset[str]
    # Átomos de contexto (PANORAMA) usados pela regra: valem dois valores (verdadeiro só quando informados).
    scope: frozenset[str] = frozenset()

    @property
    def id(self) -> str:
        return self.rule.id

    @property
    def level(self) -> int:
        return self.rule.level


@dataclass(frozen=True)
class CompiledRight:
    right: LegalRight
    when: Cond | None


@dataclass(frozen=True)
class CompiledFrame:
    frame: LegalFrame
    applies: Cond
    rights: tuple[CompiledRight, ...]


@dataclass(frozen=True)
class CompiledStrength:
    strength: StrengthSpec
    when: Cond


@dataclass(frozen=True)
class Panorama:
    """Contexto em oito eixos (PANORAMA): variáveis, átomos derivados, formas de violência, padrões e leis."""

    spec: ContextSpec
    axes: Mapping[str, AxisSpec]
    variables: Mapping[str, ContextVariable]
    variable_of_concept: Mapping[str, str]  # fator do FONAR → variável (pergunta ou lista) que o responde
    atoms: Mapping[str, AtomSpec]  # declarados + um por item de lista que não é fator do FONAR
    show_if: Mapping[str, Cond]
    forms: Mapping[str, FormSpec]
    behavior_forms: Mapping[str, tuple[str, ...]]  # fator ou átomo → formas de violência que caracteriza
    strengths: tuple[CompiledStrength, ...]
    patterns: Mapping[str, ConnectionPattern]
    frames: tuple[CompiledFrame, ...]
    person_kinds: Mapping[str, PersonKind]
    person_roles: Mapping[str, PersonRole]

    def axis_variables(self, axis_id: str) -> list[ContextVariable]:
        return [v for v in self.variables.values() if v.axis == axis_id]


@dataclass(frozen=True)
class KnowledgeBase:
    manifest: Manifest
    sources: Mapping[str, Source]
    concepts: Mapping[str, Concept]
    questions: Mapping[str, Question]
    questions_by_concept: Mapping[str, Question]
    blocks: Mapping[str, QuestionBlock]
    block_of: Mapping[str, str]
    ruleset: RuleSet
    rules: tuple[CompiledRule, ...]
    axioms: tuple[Axiom, ...]
    levels: Mapping[int, LevelSpec]
    actions: Mapping[str, Action]
    action_triggers: Mapping[str, Trigger | None]
    needs: Mapping[str, Need]
    need_triggers: Mapping[str, Trigger]
    catalog: ServiceCatalog
    services: Mapping[str, ServiceRecord]
    texts: Texts
    safety: SafetyPolicy
    prism: PrismPolicy
    tier_groups: Mapping[str, tuple[str, ...]]
    content_hash: str
    panorama: Panorama
    community: CommunitySpec
    myths: MythSet
    warnings: tuple[str, ...] = field(default=())

    @property
    def version(self) -> str:
        return self.manifest.knowledge_version

    @property
    def rules_version(self) -> str:
        return self.ruleset.rules_version

    @property
    def atoms(self) -> Mapping[str, AtomSpec]:
        return self.panorama.atoms

    def concepts_in_tier(self, *tiers: Tier) -> list[str]:
        return [cid for cid, c in self.concepts.items() if c.tier in tiers]

    def label(self, ident: str) -> str:
        """Rótulo simples de um fator do FONAR ou de um átomo de contexto."""
        concept = self.concepts.get(ident)
        if concept is not None:
            return concept.label_simple
        atom = self.panorama.atoms.get(ident)
        return atom.label if atom is not None else ident

    def displayable_service(self, service_id: str | None) -> ServiceRecord | None:
        if service_id is None:
            return None
        service = self.services.get(service_id)
        return service if service and service.displayable else None

"""Carga e validação de integridade da base de conhecimento.

A carga falha (``KnowledgeError``) se houver qualquer inconsistência: referência a
conceito/fonte inexistente, regra fora da gramática, nível sem ação obrigatória,
texto do catálogo reprovado pelo léxico de segurança, entre outras.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from ..contracts.common import AFFECT_SIGNALS, Tier
from ..contracts.knowledge import (
    Action,
    AnswerOption,
    AtomSpec,
    Axiom,
    Concept,
    ContextSpec,
    CommunitySpec,
    MythSet,
    LegalSet,
    LevelSpec,
    Manifest,
    Need,
    PatternSet,
    PrismPolicy,
    Question,
    QuestionBlock,
    RuleSet,
    SafetyPolicy,
    ServiceCatalog,
    Source,
    Texts,
)
from ..core.logic import (
    TV,
    ConditionError,
    atoms_of,
    evaluate,
    parse_condition,
    parse_trigger,
)
from ..errors import KnowledgeError
from ..shield.lexicon import SafetyLexicon
from .base import (
    CompiledFrame,
    CompiledRight,
    CompiledRule,
    CompiledStrength,
    KnowledgeBase,
    Panorama,
)

REQUIRED_FILES = (
    "manifest.json",
    "sources.json",
    "levels.json",
    "concepts.json",
    "axioms.json",
    "questions.json",
    "rules.json",
    "needs.json",
    "actions.json",
    "services.json",
    "texts.json",
    "safety_policy.json",
    "prism_policy.json",
    "context.json",
    "patterns.json",
    "legal.json",
    "community.json",
    "myths.json",
)

M = TypeVar("M", bound=BaseModel)


def _validate(model: type[M], data: Any, where: str, problems: list[str]) -> M | None:
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        details = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        problems.append(f"{where}: {details}")
        return None


def _index(items: list[Any], key: str, kind: str, problems: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for item in items:
        if item is None:
            continue
        ident = getattr(item, key)
        if ident in out:
            problems.append(f"{kind} duplicado: {ident}")
        out[ident] = item
    return out


def _content_hash(directory: Path) -> str:
    digest = hashlib.sha256()
    for name in REQUIRED_FILES:
        digest.update(name.encode())
        digest.update((directory / name).read_bytes())
    return digest.hexdigest()[:16]


def load_knowledge(directory: Path) -> KnowledgeBase:
    problems: list[str] = []
    warnings: list[str] = []

    missing = [name for name in REQUIRED_FILES if not (directory / name).is_file()]
    if missing:
        raise KnowledgeError([f"arquivo ausente: {name}" for name in missing])
    raw = {name: json.loads((directory / name).read_text(encoding="utf-8")) for name in REQUIRED_FILES}

    manifest = _validate(Manifest, raw["manifest.json"], "manifest", problems)
    sources: dict[str, Source] = _index(
        [_validate(Source, s, f"fonte[{i}]", problems) for i, s in enumerate(raw["sources.json"])], "id", "fonte", problems
    )
    concepts: dict[str, Concept] = _index(
        [_validate(Concept, c, f"conceito[{i}]", problems) for i, c in enumerate(raw["concepts.json"])],
        "id",
        "conceito",
        problems,
    )
    known = set(concepts)

    for concept in concepts.values():
        for sid in concept.source_ids:
            if sid not in sources:
                problems.append(f"conceito {concept.id}: fonte inexistente {sid}")

    # ---------------------------------------------------------------- perguntas
    qraw = raw["questions.json"]
    option_sets = {
        name: [o.model_dump() for o in (_validate(AnswerOption, opt, f"option_set {name}", problems) for opt in opts) if o]
        for name, opts in qraw.get("option_sets", {}).items()
    }
    question_items = []
    for i, q in enumerate(qraw.get("questions", [])):
        if isinstance(q.get("options"), str):
            if q["options"] not in option_sets:
                problems.append(f"pergunta {q.get('id')}: conjunto de opções inexistente {q['options']}")
                continue
            q = {**q, "options": option_sets[q["options"]]}
        question_items.append(_validate(Question, q, f"pergunta[{i}]", problems))
    questions: dict[str, Question] = _index(question_items, "id", "pergunta", problems)
    questions_by_concept: dict[str, Question] = {}
    for question in questions.values():
        if question.concept_id not in known:
            problems.append(f"pergunta {question.id}: conceito inexistente {question.concept_id}")
        if question.concept_id in questions_by_concept:
            problems.append(f"conceito {question.concept_id} com mais de uma pergunta")
        questions_by_concept[question.concept_id] = question
        option_ids = [o.id for o in question.options]
        if len(option_ids) != len(set(option_ids)):
            problems.append(f"pergunta {question.id}: opções duplicadas")
        for req in question.requires:
            if req.concept_id not in known:
                problems.append(f"pergunta {question.id}: requisito com conceito inexistente {req.concept_id}")

    # ---------------------------------------------------------------- blocos (listas de marcação)
    blocks: dict[str, QuestionBlock] = _index(
        [_validate(QuestionBlock, b, f"bloco[{i}]", problems) for i, b in enumerate(qraw.get("blocks", []))],
        "id",
        "bloco",
        problems,
    )
    block_of: dict[str, str] = {}
    for block in blocks.values():
        if block.id in questions:
            problems.append(f"bloco {block.id}: id colide com pergunta")
        for member in block.members:
            cid = member.concept_id
            if cid not in known:
                problems.append(f"bloco {block.id}: conceito inexistente {cid}")
                continue
            if concepts[cid].tier in (Tier.CRITICO, Tier.LETALIDADE):
                problems.append(f"bloco {block.id}: fator grave {cid} deve ser perguntado individualmente")
            if cid in block_of:
                problems.append(f"conceito {cid} em mais de um bloco")
            if cid not in questions_by_concept:
                problems.append(f"bloco {block.id}: {cid} sem pergunta individual (necessária para correção)")
            block_of[cid] = block.id
        for req in block.requires:
            if req.concept_id not in known:
                problems.append(f"bloco {block.id}: requisito com conceito inexistente {req.concept_id}")

    # ---------------------------------------------------------------- PANORAMA (contexto em oito eixos)
    tier_groups = {tier.value: tuple(cid for cid, c in concepts.items() if c.tier == tier) for tier in Tier}
    context = _validate(ContextSpec, raw["context.json"], "context", problems)
    pattern_set = _validate(PatternSet, raw["patterns.json"], "patterns", problems)
    legal_set = _validate(LegalSet, raw["legal.json"], "legal", problems)
    community = _validate(CommunitySpec, raw["community.json"], "community", problems)
    myths = _validate(MythSet, raw["myths.json"], "myths", problems)
    if myths:
        seen: set[str] = set()
        for m in myths.items:
            if m.id in seen:
                problems.append(f"myths: id repetido {m.id}")
            seen.add(m.id)
            for sid in m.source_ids:
                if sid not in sources:
                    problems.append(f"myths: {m.id} com fonte inexistente {sid}")
    if community:
        for sid in community.source_ids:
            if sid not in sources:
                problems.append(f"community: fonte inexistente {sid}")
        if context:
            relations = {o.id for v in context.variables if v.id == "vinculo" for o in v.options}
            for voice in community.voices.items:
                for rel in voice.relations:
                    if rel not in relations:
                        problems.append(f"community: voz {voice.id} com vínculo inexistente {rel}")
    panorama = _build_panorama(context, pattern_set, legal_set, concepts, questions_by_concept, sources, tier_groups, problems)
    atom_ids = set(panorama.atoms) if panorama else set()
    vocabulary = known | atom_ids  # fatores do FONAR + átomos de contexto

    # ---------------------------------------------------------------- regras
    ruleset = _validate(RuleSet, raw["rules.json"], "rules", problems)
    compiled: list[CompiledRule] = []
    risk_tiers = (Tier.CRITICO, Tier.LETALIDADE, Tier.VIOLENCIA, Tier.AGRAVANTE)
    if ruleset:
        seen_rules: set[str] = set()
        for rule in ruleset.rules:
            if rule.id in seen_rules:
                problems.append(f"regra duplicada: {rule.id}")
            seen_rules.add(rule.id)
            try:
                condition = parse_condition(rule.condition, tier_groups, vocabulary)
            except ConditionError as exc:
                problems.append(f"regra {rule.id}: {exc}")
                continue
            atoms = atoms_of(condition)
            scope = frozenset(a for a in atoms if a in atom_ids)
            for cid in atoms - scope:
                if cid not in questions_by_concept:
                    problems.append(f"regra {rule.id}: conceito {cid} sem pergunta (não poderia ser esclarecido)")
                if concepts[cid].tier not in risk_tiers:
                    problems.append(f"regra {rule.id}: conceito {cid} não é de risco (tier {concepts[cid].tier})")
            if scope:
                # Contexto sozinho nunca eleva o nível: com todos os fatores de risco falsos, a regra é falsa
                # para qualquer contexto (P10 do SHIELD, verificado aqui na carga e provado com Z3).
                worst = {**{a: TV.FALSE for a in atoms - scope}, **{a: TV.TRUE for a in scope}}
                if evaluate(condition, worst) is not TV.FALSE:
                    problems.append(f"regra {rule.id}: o contexto sozinho dispararia a regra (exige fator de risco)")
                if not (atoms - scope):
                    problems.append(f"regra {rule.id}: regra de contexto sem nenhum fator de risco")
            for sid in rule.source_ids:
                if sid not in sources:
                    problems.append(f"regra {rule.id}: fonte inexistente {sid}")
            compiled.append(CompiledRule(rule=rule, condition=condition, atoms=atoms, scope=scope))

    # ---------------------------------------------------------------- axiomas
    axioms = [a for a in (_validate(Axiom, ax, f"axioma[{i}]", problems) for i, ax in enumerate(raw["axioms.json"])) if a]
    for ax in axioms:
        if ax.if_concept not in vocabulary:
            problems.append(f"axioma {ax.id}: conceito inexistente {ax.if_concept}")
        if ax.then_concept not in known:
            problems.append(f"axioma {ax.id}: o consequente deve ser um fator do FONAR ({ax.then_concept})")
        if not (ax.if_status.is_definite and ax.then_status.is_definite):
            problems.append(f"axioma {ax.id}: só admite status confirmed/denied")

    # ---------------------------------------------------------------- níveis, serviços, necessidades, ações
    levels: dict[int, LevelSpec] = _index(
        [_validate(LevelSpec, lv, f"nível[{i}]", problems) for i, lv in enumerate(raw["levels.json"])],
        "level",
        "nível",
        problems,
    )
    if sorted(levels) != [1, 2, 3, 4]:
        problems.append("os níveis devem ser exatamente 1, 2, 3 e 4 (requisito R04 do PROTEGE)")

    catalog = _validate(ServiceCatalog, raw["services.json"], "services", problems)
    services = _index(catalog.services if catalog else [], "service_id", "serviço", problems)

    needs: dict[str, Need] = _index(
        [_validate(Need, n, f"necessidade[{i}]", problems) for i, n in enumerate(raw["needs.json"])], "id", "necessidade", problems
    )
    need_triggers = {}
    for need in needs.values():
        try:
            need_triggers[need.id] = parse_trigger(need.trigger, vocabulary)
        except ConditionError as exc:
            problems.append(f"necessidade {need.id}: {exc}")
        if need.mandatory_channel_id and need.mandatory_channel_id not in services:
            problems.append(f"necessidade {need.id}: canal obrigatório inexistente {need.mandatory_channel_id}")

    for service in services.values():
        for cap in service.capabilities:
            if cap not in needs:
                problems.append(f"serviço {service.service_id}: capacidade sem necessidade correspondente {cap}")
        for sid in service.source_ids:
            if sid not in sources:
                problems.append(f"serviço {service.service_id}: fonte inexistente {sid}")
        if service.verification_status == "verificado" and service.verified_at is None:
            problems.append(f"serviço {service.service_id}: verificado sem data de verificação")
        if service.confidential and service.contact.address:
            problems.append(f"serviço {service.service_id}: endereço sigiloso não pode constar no catálogo")
        if not service.displayable:
            warnings.append(f"serviço {service.service_id} não verificado: não será exibido")

    actions: dict[str, Action] = _index(
        [_validate(Action, a, f"ação[{i}]", problems) for i, a in enumerate(raw["actions.json"])], "id", "ação", problems
    )
    action_triggers = {}
    for action in actions.values():
        if action.when is not None:
            try:
                action_triggers[action.id] = parse_trigger(action.when, vocabulary, frozenset(AFFECT_SIGNALS))
            except ConditionError as exc:
                problems.append(f"ação {action.id}: {exc}")
        else:
            action_triggers[action.id] = None
        if not action.levels or any(lv not in (1, 2, 3, 4) for lv in action.levels):
            problems.append(f"ação {action.id}: níveis inválidos {action.levels}")
        if set(action.priority) - {str(lv) for lv in action.levels}:
            problems.append(f"ação {action.id}: prioridade para nível não listado")
        if action.need_id and action.need_id not in needs:
            problems.append(f"ação {action.id}: necessidade inexistente {action.need_id}")
        if action.channel_id:
            if action.channel_id not in services:
                problems.append(f"ação {action.id}: canal inexistente {action.channel_id}")
            elif not services[action.channel_id].displayable:
                warnings.append(f"ação {action.id}: canal {action.channel_id} não verificado será omitido")
        for sid in action.source_ids:
            if sid not in sources:
                problems.append(f"ação {action.id}: fonte inexistente {sid}")

    for level, spec in levels.items():
        for category in spec.mandatory_categories:
            unconditional = [
                a for a in actions.values() if a.category == category and level in a.levels and a.when is None
            ]
            if not unconditional:
                problems.append(f"nível {level}: categoria obrigatória '{category}' sem ação incondicional no catálogo")

    # ---------------------------------------------------------------- textos e políticas
    texts = _validate(Texts, raw["texts.json"], "texts", problems)
    if texts and set(texts.affect_responses) != set(AFFECT_SIGNALS):
        problems.append(f"texts.affect_responses deve cobrir exatamente os sinais {sorted(AFFECT_SIGNALS)}")
    if texts and len(texts.steps_labels) != 3:
        problems.append("texts.steps_labels deve ter três etapas")
    safety = _validate(SafetyPolicy, raw["safety_policy.json"], "safety_policy", problems)
    prism = _validate(PrismPolicy, raw["prism_policy.json"], "prism_policy", problems)
    if prism and prism.first_question_id not in questions:
        problems.append(f"prism_policy: primeira pergunta inexistente {prism.first_question_id}")
    if prism and panorama:
        for vid in prism.context_questions:
            variable = panorama.variables.get(vid)
            if variable is None or not variable.triage or variable.kind != "single":
                problems.append(f"prism_policy: pergunta de contexto inválida {vid} (precisa ser 'single' com triage)")
    if community and panorama:
        for script in community.own_network.scripts.items:
            for kind in script.kinds:
                if kind not in panorama.person_kinds:
                    problems.append(f"community: roteiro {script.id} com tipo de pessoa inexistente {kind}")
    if community:
        capabilities = {c for s in services.values() for c in s.capabilities}
        for cap in (*community.groups.capabilities, *(o.capability for o in community.groups.what_they_offer)):
            if cap not in capabilities:
                problems.append(f"community: capacidade inexistente no catálogo {cap}")
    if safety:
        for cid in safety.required_channel_ids:
            if cid not in services or not services[cid].displayable:
                problems.append(f"safety_policy: canal obrigatório {cid} ausente ou não verificado")
        problems.extend(_lexicon_checks(safety, texts, actions, levels, questions, concepts, compiled, blocks, panorama, community, myths))

    if problems:
        raise KnowledgeError(problems)

    assert manifest and ruleset and catalog and texts and safety and prism and panorama and community and myths  # garantido pela ausência de problemas
    return KnowledgeBase(
        manifest=manifest,
        sources=sources,
        concepts=concepts,
        questions=questions,
        questions_by_concept=questions_by_concept,
        blocks=blocks,
        block_of=block_of,
        ruleset=ruleset,
        rules=tuple(sorted(compiled, key=lambda r: (-r.level, r.id))),
        axioms=tuple(axioms),
        levels=levels,
        actions=actions,
        action_triggers=action_triggers,
        needs=needs,
        need_triggers=need_triggers,
        catalog=catalog,
        services=services,
        texts=texts,
        safety=safety,
        prism=prism,
        tier_groups=tier_groups,
        content_hash=_content_hash(directory),
        panorama=panorama,
        community=community,
        myths=myths,
        warnings=tuple(warnings),
    )


def _lexicon_checks(safety, texts, actions, levels, questions, concepts, compiled, blocks, panorama=None, community=None, myths=None) -> list[str]:
    """SHIELD em tempo de carga: todo texto exibível do catálogo precisa passar no léxico."""
    problems: list[str] = []
    lexicon = SafetyLexicon(safety)
    for sample in safety.self_test.must_allow:
        if not lexicon.is_clean(sample):
            problems.append(f"léxico bloqueia texto que deveria permitir: {sample!r}")
    for sample in safety.self_test.must_block:
        if lexicon.is_clean(sample):
            problems.append(f"léxico permite texto que deveria bloquear: {sample!r}")

    corpus: list[tuple[str, str]] = []
    if texts:
        for key, value in texts.model_dump().items():
            if isinstance(value, str):
                corpus.append((f"texts.{key}", value))
            elif isinstance(value, list):
                corpus.extend((f"texts.{key}", v if isinstance(v, str) else v.get("label", "")) for v in value)
            elif isinstance(value, dict):
                for k, v in value.items():
                    parts = v.values() if isinstance(v, dict) else [v]
                    corpus.extend((f"texts.{key}.{k}", str(part)) for part in parts)
    for block in blocks.values():
        corpus.extend((f"bloco {block.id}", t) for t in (block.title, block.help or "", *(m.label for m in block.members)))
    for action in actions.values():
        corpus.extend((f"ação {action.id}", t) for t in (action.title, action.body, *action.steps))
    for spec in levels.values():
        corpus.extend((f"nível {spec.level}", t) for t in (spec.headline, spec.interpretation))
    for question in questions.values():
        corpus.extend((f"pergunta {question.id}", t) for t in (question.text, question.help or ""))
    for concept in concepts.values():
        corpus.extend((f"conceito {concept.id}", t) for t in (concept.label_simple, concept.why or ""))
    for rule in compiled:
        corpus.extend((f"regra {rule.id}", t) for t in (rule.rule.explanation, rule.rule.title))
    if panorama is not None:
        corpus.extend(_panorama_corpus(panorama))
    if community is not None:
        corpus.extend(community.texts())
    if myths is not None:
        corpus.extend(myths.texts())

    for where, text in corpus:
        for violation in lexicon.scan(text):
            problems.append(f"{where}: texto reprovado pelo SHIELD ({violation.pattern_id}: {violation.match!r})")
    return problems


@lru_cache(maxsize=4)
def load_knowledge_cached(directory: str) -> KnowledgeBase:
    return load_knowledge(Path(directory))


# ====================================================================== PANORAMA


def _build_panorama(context, pattern_set, legal_set, concepts, questions_by_concept, sources, tier_groups, problems) -> Panorama | None:
    """Valida e compila o contexto em oito eixos. Qualquer referência solta falha na carga."""
    if context is None or pattern_set is None or legal_set is None:
        return None
    known = set(concepts)

    def check_sources(where: str, ids) -> None:
        for sid in ids:
            if sid not in sources:
                problems.append(f"{where}: fonte inexistente {sid}")

    axes = {}
    for axis in context.axes:
        if axis.id in axes:
            problems.append(f"eixo duplicado: {axis.id}")
        axes[axis.id] = axis
    forms = {}
    for form in context.forms:
        if form.id in forms:
            problems.append(f"forma de violência duplicada: {form.id}")
        forms[form.id] = form
        check_sources(f"forma {form.id}", form.source_ids)
    kinds = {k.id: k for k in context.person_kinds}
    roles = {r.id: r for r in context.person_roles}

    variables = {}
    variable_of_concept: dict[str, str] = {}
    behavior_forms: dict[str, tuple[str, ...]] = {}
    synthesized: list[AtomSpec] = []

    def claim(concept_id: str, owner: str) -> None:
        if concept_id not in known:
            problems.append(f"variável {owner}: fator inexistente {concept_id}")
            return
        if concept_id not in questions_by_concept:
            problems.append(f"variável {owner}: fator {concept_id} sem pergunta (necessária para correção)")
        if concept_id == "perigo_imediato":
            problems.append(f"variável {owner}: perigo imediato fica no caminho de emergência, não no aprofundamento")
        if concept_id in variable_of_concept:
            problems.append(f"fator {concept_id} respondido em mais de uma variável ({variable_of_concept[concept_id]}, {owner})")
        variable_of_concept[concept_id] = owner

    for var in context.variables:
        if var.id in variables:
            problems.append(f"variável duplicada: {var.id}")
        variables[var.id] = var
        if var.axis not in axes:
            problems.append(f"variável {var.id}: eixo inexistente {var.axis}")
        check_sources(f"variável {var.id}", var.source_ids)
        option_ids = [o.id for o in var.options]
        if len(option_ids) != len(set(option_ids)):
            problems.append(f"variável {var.id}: opções duplicadas")
        if var.kind == "fact":
            if var.concept_id is None or var.options:
                problems.append(f"variável {var.id}: 'fact' exige concept_id e nenhuma opção própria")
            else:
                claim(var.concept_id, var.id)
            continue
        if var.concept_id is not None:
            problems.append(f"variável {var.id}: concept_id só vale para 'fact'")
        if len([o for o in var.options if not o.refusal]) < 2:
            problems.append(f"variável {var.id}: precisa de pelo menos duas opções")
        if var.kind == "single" and sum(o.refusal for o in var.options) > 1:
            problems.append(f"variável {var.id}: no máximo uma opção de recusa")
        for option in var.options:
            for form_id in option.forms:
                if form_id not in forms:
                    problems.append(f"variável {var.id}: forma inexistente {form_id}")
            if option.signal is not None and option.signal not in AFFECT_SIGNALS:
                problems.append(f"variável {var.id}: sinal de acolhimento inexistente {option.signal}")
            if var.kind == "single" and option.concept_id:
                problems.append(f"variável {var.id}: opção com fator só em listas ('multi')")
            if var.kind == "multi":
                if option.refusal:
                    problems.append(f"variável {var.id}: listas usam none_label, não opção de recusa")
                if option.concept_id:
                    claim(option.concept_id, var.id)
                    if option.forms:
                        behavior_forms[option.concept_id] = tuple(option.forms)
                else:
                    synthesized.append(AtomSpec(id=option.id, axis=var.axis, label=option.label, variable=var.id, values=[option.id], forms=list(option.forms)))
                    if option.forms:
                        behavior_forms[option.id] = tuple(option.forms)

    atoms: dict[str, AtomSpec] = {}
    for atom in [*context.atoms, *synthesized]:
        if atom.id in atoms or atom.id in known:
            problems.append(f"átomo de contexto duplicado ou igual a um fator do FONAR: {atom.id}")
        atoms[atom.id] = atom
        if atom.axis not in axes:
            problems.append(f"átomo {atom.id}: eixo inexistente {atom.axis}")
        for form_id in atom.forms:
            if form_id not in forms:
                problems.append(f"átomo {atom.id}: forma inexistente {form_id}")
        if atom.forms and atom.id not in behavior_forms:
            behavior_forms[atom.id] = tuple(atom.forms)
        if (atom.variable is None) == (atom.people is None):
            problems.append(f"átomo {atom.id}: deriva de uma variável ou do mapa de pessoas (exatamente um)")
            continue
        if atom.people is not None:
            for role in atom.people.roles:
                if role not in roles:
                    problems.append(f"átomo {atom.id}: papel inexistente {role}")
            for kind in atom.people.kinds:
                if kind not in kinds:
                    problems.append(f"átomo {atom.id}: tipo de pessoa inexistente {kind}")
            continue
        var = variables.get(atom.variable or "")
        if var is None or var.kind == "fact":
            problems.append(f"átomo {atom.id}: variável inexistente ou do tipo 'fact' ({atom.variable})")
            continue
        valid = {o.id for o in var.options if not o.refusal}
        if not atom.values or not set(atom.values) <= valid:
            problems.append(f"átomo {atom.id}: valores fora das opções de {var.id}")

    vocabulary = known | set(atoms)

    def compile_cond(raw, where: str):
        try:
            return parse_condition(raw, tier_groups, vocabulary)
        except ConditionError as exc:
            problems.append(f"{where}: {exc}")
            return None

    show_if = {}
    for var in variables.values():
        if var.show_if is not None:
            cond = compile_cond(var.show_if, f"variável {var.id} (show_if)")
            if cond is not None:
                show_if[var.id] = cond

    strengths = []
    for strength in context.strengths:
        cond = compile_cond(strength.when, f"força {strength.id}")
        if cond is not None:
            strengths.append(CompiledStrength(strength=strength, when=cond))

    frames = []
    frame_ids = set()
    for frame in sorted(legal_set.frames, key=lambda f: f.order):
        if frame.id in frame_ids:
            problems.append(f"enquadramento legal duplicado: {frame.id}")
        frame_ids.add(frame.id)
        check_sources(f"enquadramento {frame.id}", frame.source_ids)
        applies = compile_cond(frame.applies, f"enquadramento {frame.id}")
        rights = []
        for right in frame.rights:
            check_sources(f"direito {right.id}", right.source_ids)
            when = compile_cond(right.when, f"direito {right.id}") if right.when is not None else None
            rights.append(CompiledRight(right=right, when=when))
        if applies is not None:
            frames.append(CompiledFrame(frame=frame, applies=applies, rights=tuple(rights)))

    patterns = {}
    for pattern in pattern_set.patterns:
        if pattern.id in patterns:
            problems.append(f"padrão duplicado: {pattern.id}")
        patterns[pattern.id] = pattern
        check_sources(f"padrão {pattern.id}", pattern.source_ids)
        for member in [*pattern.members, *pattern.requires]:
            if member.id not in vocabulary:
                problems.append(f"padrão {pattern.id}: membro inexistente {member.id}")
        if pattern.min > len(pattern.members):
            problems.append(f"padrão {pattern.id}: mínimo maior que o número de membros")
        for fid in pattern.frame_ids:
            if fid not in frame_ids:
                problems.append(f"padrão {pattern.id}: enquadramento inexistente {fid}")

    return Panorama(
        spec=context,
        axes=dict(sorted(axes.items(), key=lambda item: item[1].order)),
        variables=variables,
        variable_of_concept=variable_of_concept,
        atoms=atoms,
        show_if=show_if,
        forms=forms,
        behavior_forms=behavior_forms,
        strengths=tuple(strengths),
        patterns=patterns,
        frames=tuple(frames),
        person_kinds=kinds,
        person_roles=roles,
    )


def _panorama_corpus(panorama: Panorama) -> list[tuple[str, str]]:
    corpus: list[tuple[str, str]] = []
    for axis in panorama.axes.values():
        corpus.extend((f"eixo {axis.id}", t) for t in (axis.title, axis.intro, axis.content_warning or ""))
    for var in panorama.variables.values():
        corpus.extend((f"variável {var.id}", t) for t in (var.question, var.label, var.help or "", var.none_label or ""))
        for option in var.options:
            corpus.extend((f"variável {var.id}", t) for t in (option.label, option.story or ""))
    for atom in panorama.atoms.values():
        corpus.append((f"átomo {atom.id}", atom.label))
    for form in panorama.forms.values():
        corpus.extend((f"forma {form.id}", t) for t in (form.title, form.definition, form.named, form.crime_note or ""))
    for item in panorama.strengths:
        corpus.extend((f"força {item.strength.id}", t) for t in (item.strength.label, item.strength.detail))
    for kind in panorama.person_kinds.values():
        corpus.append((f"tipo de pessoa {kind.id}", kind.label))
    for role in panorama.person_roles.values():
        corpus.append((f"papel {role.id}", role.label))
    for pattern in panorama.patterns.values():
        corpus.extend((f"padrão {pattern.id}", t) for t in (pattern.title, pattern.meaning, pattern.why, pattern.plan_hint))
    for frame in panorama.frames:
        corpus.extend((f"enquadramento {frame.frame.id}", t) for t in (frame.frame.title, frame.frame.summary))
        corpus.extend((f"direito {r.right.id}", t) for r in frame.rights for t in (r.right.text, r.right.short))
    return corpus

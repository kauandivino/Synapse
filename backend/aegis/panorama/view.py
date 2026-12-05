"""Visão da análise completa (PANORAMA): história em poucas palavras, formas de violência, conexões
entre eixos, direitos, forças, mapa de pessoas, constelação, caminhos do plano e "o que mudou".

Nada aqui decide o nível: tudo é leitura determinística do que o CORE e o SAFEGRAPH já calcularam,
com textos revisados da base de conhecimento (o SHIELD confere cada texto antes de exibir).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise

from ..contracts.api import (
    AxisRef,
    AxisStatusView,
    ChangeItem,
    ChangeView,
    ConstellationLink,
    ConstellationNode,
    ConstellationView,
    ContextAnswerView,
    EcomapView,
    FormView,
    LegalRightView,
    LegalView,
    PanoramaView,
    PatternMemberView,
    PatternView,
    PersonView,
    PlanPathView,
    StrengthView,
)
from ..contracts.assessment import Assessment
from ..contracts.common import RISK_TIERS, FactStatus
from ..contracts.plan import ActionPlan
from ..contracts.session import SessionState
from ..core.closure import compute_closure
from ..core.logic import TV, evaluate
from ..knowledge.base import KnowledgeBase
from .derive import merged_statuses, visible_variables

_LEVEL_WEIGHT = {"nivel": 4, "regra": 3, "direito": 1, "plano": 1}
_PATH_ORDER = ("ficar", "sair", "ambos")
_DEFAULT_AXIS = "acontecimentos"


def _join(items: Sequence[str]) -> str:
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " e " + items[-1]


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:] if text else text


@dataclass(frozen=True)
class PanoramaSnapshot:
    """Recorte comparável antes/depois de um aprofundamento."""

    level: int | None
    lower: int
    upper: int
    rules: dict[str, str]
    not_applicable: dict[str, str]
    conflicts: dict[str, str]
    patterns: dict[str, str]
    frames: dict[str, str]
    forms: dict[str, str]
    actions: dict[str, str]


@dataclass(frozen=True)
class _Evaluation:
    kleene: dict[str, TV]
    closed: dict[str, TV]
    statuses: dict[str, FactStatus]
    visible: dict[str, bool]
    not_applicable: dict[str, str]
    conflicts: dict[str, str]
    forms: list[FormView]
    patterns: list[PatternView]
    legal: list[LegalView]


class PanoramaBuilder:
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.na_axioms = frozenset(
            ax.id for ax in kb.axioms if ax.if_concept in kb.atoms and ax.then_status == FactStatus.DENIED
        )
        panorama = kb.panorama
        labels: dict[str, str] = {}
        for variable in panorama.variables.values():
            for option in variable.options:
                if variable.kind == "multi":
                    labels[option.concept_id or option.id] = option.label
        for atom in panorama.atoms.values():
            labels.setdefault(atom.id, atom.label)
        self.behavior_label = labels
        self.vocabulary = frozenset([*kb.concepts, *panorama.atoms])

    # ================================================================== avaliação

    def axis_of(self, ident: str) -> str:
        panorama = self.kb.panorama
        if ident in panorama.atoms:
            return panorama.atoms[ident].axis
        variable_id = panorama.variable_of_concept.get(ident)
        return panorama.variables[variable_id].axis if variable_id else _DEFAULT_AXIS

    def _evaluate(self, state: SessionState) -> _Evaluation:
        kb = self.kb
        closure = compute_closure(merged_statuses(kb, state), kb.axioms)
        kleene = closure.valuation()
        closed = {key: TV.TRUE if kleene.get(key) is TV.TRUE else TV.FALSE for key in self.vocabulary}
        statuses = closure.statuses()
        not_applicable = {
            cid: kb.label(cid)
            for cid, fact in closure.effective.items()
            if fact.origin == "derivada" and fact.status == FactStatus.DENIED and set(fact.via) & self.na_axioms
            and cid not in closure.conflicts
        }
        return _Evaluation(
            kleene=kleene,
            closed=closed,
            statuses=statuses,
            visible=visible_variables(kb, kleene),
            not_applicable=not_applicable,
            conflicts={cid: kb.label(cid) for cid in closure.conflicts if cid in kb.concepts},
            forms=self._forms(kleene),
            patterns=self._patterns(kleene),
            legal=self._legal(kleene, closed),
        )

    def _forms(self, valuation: Mapping[str, TV]) -> list[FormView]:
        panorama = self.kb.panorama
        out = []
        for form in panorama.forms.values():
            behaviors = [
                self.behavior_label.get(key, self.kb.label(key))
                for key, forms in panorama.behavior_forms.items()
                if form.id in forms and valuation.get(key) is TV.TRUE
            ]
            out.append(
                FormView(
                    form_id=form.id,
                    title=form.title,
                    law_ref=form.law_ref,
                    definition=form.definition,
                    named=form.named,
                    crime_note=form.crime_note,
                    behaviors=behaviors,
                    present=bool(behaviors),
                )
            )
        return out

    def _patterns(self, valuation: Mapping[str, TV]) -> list[PatternView]:
        out = []
        for pattern in self.kb.panorama.patterns.values():

            def status(ident: str) -> str:
                value = valuation.get(ident, TV.UNKNOWN)
                return "confirmed" if value is TV.TRUE else "denied" if value is TV.FALSE else "unknown"

            if any(status(r.id) != r.status for r in pattern.requires):
                continue
            members = [
                PatternMemberView(
                    id=m.id,
                    label=self.kb.label(m.id) if m.status == "confirmed" else f"Falta: {_lower_first(self.kb.label(m.id))}",
                    axis_id=self.axis_of(m.id),
                    expected=m.status,
                    status=status(m.id),  # type: ignore[arg-type]
                    matches=status(m.id) == m.status,
                )
                for m in pattern.members
            ]
            matched = sum(m.matches for m in members)
            if matched == 0:
                continue
            state = "presente" if matched >= pattern.min else "sinais"
            out.append(
                PatternView(
                    pattern_id=pattern.id,
                    title=pattern.title,
                    tone=pattern.tone,
                    state=state,  # type: ignore[arg-type]
                    meaning=pattern.meaning,
                    why=pattern.why,
                    plan_hint=pattern.plan_hint,
                    matched=matched,
                    min=pattern.min,
                    members=members,
                    axes=sorted({m.axis_id for m in members if m.matches}),
                    source_ids=list(pattern.source_ids),
                )
            )
        out.sort(key=lambda p: (p.state != "presente", p.tone != "risco", -p.matched))
        return out

    def _legal(self, kleene: Mapping[str, TV], closed: Mapping[str, TV]) -> list[LegalView]:
        out = []
        for compiled in self.kb.panorama.frames:
            frame = compiled.frame
            value = evaluate(compiled.applies, kleene if frame.open_world else closed)
            if value is TV.FALSE:
                continue
            state = "vale" if value is TV.TRUE else "pode_valer"
            rights = [
                LegalRightView(
                    right_id=r.right.id, text=r.right.text, short=r.right.short, icon=r.right.icon, kind=r.right.kind, ref=r.right.ref, state=state
                )  # type: ignore[arg-type]
                for r in compiled.rights
                if r.when is None or evaluate(r.when, closed) is TV.TRUE
            ]
            out.append(
                LegalView(
                    frame_id=frame.id,
                    title=frame.title,
                    law=frame.law,
                    summary=frame.summary,
                    state=state,  # type: ignore[arg-type]
                    rights=rights,
                    source_ids=list(frame.source_ids),
                )
            )
        return out

    # ================================================================== visão

    def build(
        self, state: SessionState, assessment: Assessment, plan: ActionPlan, *, change: ChangeView | None = None
    ) -> PanoramaView:
        kb = self.kb
        texts = kb.texts.panorama
        ev = self._evaluate(state)
        strengths = [
            StrengthView(strength_id=s.strength.id, label=s.strength.label, detail=s.strength.detail)
            for s in kb.panorama.strengths
            if evaluate(s.when, ev.closed) is TV.TRUE
        ]
        awaiting = any(trace.awaiting for trace in assessment.rules)
        return PanoramaView(
            intro=texts.intro,
            story=self._story(state, assessment, plan, ev, strengths),
            change=change,
            axes=self._axes(state, assessment, ev),
            answers=[
                ContextAnswerView(variable_id=vid, values=list(e.values), none=e.none, refused=e.refused)
                for vid, e in state.context.items()
            ],
            facts={cid: status for cid, status in ev.statuses.items() if cid in kb.concepts},
            hidden=[vid for vid, shown in ev.visible.items() if not shown],
            forms=ev.forms,
            patterns=ev.patterns,
            legal=ev.legal,
            legal_disclaimer=texts.legal_disclaimer,
            strengths=strengths,
            ecomap=self._ecomap(state, ev),
            constellation=self._constellation(ev),
            paths=self._paths(plan, ev),
            not_applicable=sorted(ev.not_applicable.values()),
            awaiting_note=texts.awaiting_rules if awaiting else None,
            people_hint=texts.people_hint,
            locked_hint=texts.locked_hint,
        )

    def _story(self, state, assessment: Assessment, plan: ActionPlan, ev: _Evaluation, strengths) -> list[str]:
        kb = self.kb
        texts = kb.texts.panorama
        story: list[str] = []
        entry = state.context.get("vinculo")
        variable = kb.panorama.variables.get("vinculo")
        if entry is not None and entry.values and variable is not None:
            option = next((o for o in variable.options if o.id == entry.values[0]), None)
            if option is not None and option.story:
                story.append(texts.story_vinculo.format(quem=option.story))
        if ev.kleene.get("coabita") is TV.TRUE:
            story.append(texts.story_coabita)
        present = [f.title for f in ev.forms if f.present]
        if present:
            story.append(texts.story_forms.format(formas=_join([_lower_first(t) for t in present])))
        else:
            story.append(texts.story_no_forms)
        if assessment.level is not None:
            story.append(texts.story_level.format(nivel=assessment.level, nome=kb.levels[assessment.level].name))
        else:
            story.append(texts.story_level_none)
        patterns = [p.title for p in ev.patterns if p.state == "presente"][:3]
        if patterns:
            story.append(texts.story_patterns.format(padroes=_join([_lower_first(t) for t in patterns])))
        if strengths:
            story.append(texts.story_strengths.format(forcas=_join([_lower_first(s.label) for s in strengths[:2]])))
        if plan.top_actions:
            story.append(texts.story_next.format(acao=plan.top_actions[0].title))
        return story

    def _answered(self, state: SessionState, variable_id: str) -> bool:
        panorama = self.kb.panorama
        variable = panorama.variables[variable_id]
        if variable.kind == "fact":
            return variable.concept_id in state.facts
        if variable.id in state.context:
            return True
        concepts = [o.concept_id for o in variable.options if o.concept_id]
        return any(cid in state.facts for cid in concepts)

    def _axes(self, state: SessionState, assessment: Assessment, ev: _Evaluation) -> list[AxisStatusView]:
        kb = self.kb
        panorama = kb.panorama
        texts = kb.texts.panorama
        pending = {p.concept_id for p in assessment.pending}
        awaiting_atoms = {a for trace in assessment.rules for a in trace.awaiting}
        awaiting_vars = {panorama.atoms[a].variable for a in awaiting_atoms if a in panorama.atoms}
        rows = []
        for axis in panorama.axes.values():
            variables = [v for v in panorama.axis_variables(axis.id) if ev.visible.get(v.id, True)]
            answered = sum(self._answered(state, v.id) for v in variables)
            total = len(variables)
            if axis.people:
                total += 1
                answered += bool(state.people)
            open_vars = [v for v in variables if not self._answered(state, v.id)]
            reasons: list[tuple[str, str]] = []
            concepts = {
                cid
                for v in open_vars
                for cid in ([v.concept_id] if v.kind == "fact" else [o.concept_id for o in v.options])
                if cid
            }
            if concepts & pending:
                reasons.append(("nivel", texts.reason_level))
            if any(v.id in awaiting_vars for v in open_vars):
                reasons.append(("regra", texts.reason_rules))
            if any("E" in v.roles for v in open_vars):
                reasons.append(("direito", texts.reason_rights))
            if any("P" in v.roles for v in open_vars) or (axis.people and not state.people):
                reasons.append(("plano", texts.reason_plan))
            rows.append((sum(_LEVEL_WEIGHT[k] for k, _ in reasons), axis, answered, total, reasons))
        suggested = {axis.id for score, axis, *_ in sorted(rows, key=lambda r: -r[0])[:2] if score >= 3}
        out = []
        for _, axis, answered, total, reasons in rows:
            out.append(
                AxisStatusView(
                    axis_id=axis.id,
                    kicker=axis.kicker,
                    title=axis.title,
                    section=axis.section,
                    answered=answered,
                    total=total,
                    suggested=axis.id in suggested,
                    reasons=[text for _, text in reasons],
                    known=self._known(state, axis.id, ev)[:5],
                )
            )
        return out

    def _known(self, state: SessionState, axis_id: str, ev: _Evaluation) -> list[str]:
        panorama = self.kb.panorama
        known: list[str] = []
        for variable in panorama.axis_variables(axis_id):
            if variable.kind == "fact":
                if ev.statuses.get(variable.concept_id or "") == FactStatus.CONFIRMED:
                    known.append(variable.label)
                continue
            options = {o.id: o for o in variable.options}
            entry = state.context.get(variable.id)
            if entry is not None and not entry.refused:
                known.extend(options[v].label for v in entry.values if v in options)
            known.extend(
                o.label for o in variable.options if o.concept_id and ev.statuses.get(o.concept_id) == FactStatus.CONFIRMED
            )
        if axis_id == "pessoas" and state.people:
            known.append(f"{len(state.people)} pessoa(s) no mapa")
        return known

    def _ecomap(self, state: SessionState, ev: _Evaluation) -> EcomapView:
        panorama = self.kb.panorama
        main_label = None
        for vid in ("parentesco", "contexto_externo", "vinculo"):
            entry = state.context.get(vid)
            if entry is not None and entry.values:
                variable = panorama.variables[vid]
                option = next((o for o in variable.options if o.id == entry.values[0]), None)
                if option is not None:
                    main_label = option.label
                    break
        lives = ev.kleene.get("coabita")
        people = []
        for index, person in enumerate(state.people, 1):
            kind = panorama.person_kinds[person.kind]
            people.append(
                PersonView(
                    pid=person.pid,
                    kind=person.kind,
                    kind_label=kind.label,
                    roles=list(person.roles),
                    role_labels=[panorama.person_roles[r].label for r in person.roles],
                    label=f"Pessoa {index} · {kind.label}",
                )
            )
        return EcomapView(
            main_label=main_label,
            main_lives_with=None if lives is None or lives is TV.UNKNOWN else lives is TV.TRUE,
            people=people,
        )

    def _constellation(self, ev: _Evaluation) -> ConstellationView:
        kb = self.kb
        nodes: dict[str, ConstellationNode] = {}
        links: list[ConstellationLink] = []

        def add(ident: str, label: str, kind: str) -> None:
            if ident not in nodes:
                nodes[ident] = ConstellationNode(id=ident, label=label, axis_id=self.axis_of(ident), kind=kind)  # type: ignore[arg-type]

        for cid, concept in kb.concepts.items():
            if concept.tier in RISK_TIERS and ev.kleene.get(cid) is TV.TRUE:
                add(cid, concept.label_simple, "fator")
        for pattern in ev.patterns:
            matched = [m for m in pattern.members if m.matches]
            for member in matched:
                kind = "falta" if member.expected == "denied" else "fator" if member.id in kb.concepts else "contexto"
                add(member.id, member.label, kind)
            if pattern.state == "presente":
                links.extend(
                    ConstellationLink(pattern_id=pattern.pattern_id, source=a.id, target=b.id)
                    for a, b in pairwise(matched)
                )
        return ConstellationView(
            axes=[AxisRef(axis_id=a.id, title=a.title) for a in kb.panorama.axes.values()],
            nodes=list(nodes.values()),
            links=links,
        )

    def _paths(self, plan: ActionPlan, ev: _Evaluation) -> list[PlanPathView]:
        kb = self.kb
        texts = kb.texts.panorama
        titles = {"ficar": texts.path_ficar, "sair": texts.path_sair, "ambos": texts.path_ambos}
        grouped: dict[str, list[str]] = {p: [] for p in _PATH_ORDER}
        for item in plan.top_actions + plan.more_actions:
            grouped[kb.actions[item.action_id].path].append(item.action_id)
        wants = lambda *ids: any(ev.kleene.get(i) is TV.TRUE for i in ids)
        first = "sair" if wants("obj_sair", "quer_sair") else "ficar" if wants("obj_ficar") else "ambos"
        if not grouped[first]:
            first = next((p for p in _PATH_ORDER if grouped[p]), "ambos")
        return [
            PlanPathView(path=p, title=titles[p], action_ids=grouped[p], first=p == first)  # type: ignore[arg-type]
            for p in _PATH_ORDER
            if grouped[p]
        ]

    # ================================================================== o que mudou

    def snapshot(self, state: SessionState, assessment: Assessment, plan: ActionPlan) -> PanoramaSnapshot:
        ev = self._evaluate(state)
        return PanoramaSnapshot(
            level=assessment.level,
            lower=assessment.lower,
            upper=assessment.upper,
            rules={t.rule_id: t.title for t in assessment.rules if t.value == "T"},
            not_applicable=dict(ev.not_applicable),
            conflicts=dict(ev.conflicts),
            patterns={p.pattern_id: p.title for p in ev.patterns if p.state == "presente"},
            frames={f.frame_id: f.title for f in ev.legal if f.state == "vale"},
            forms={f.form_id: f.title for f in ev.forms if f.present},
            actions={a.action_id: a.title for a in plan.top_actions + plan.more_actions},
        )

    def change(
        self,
        axis_id: str,
        before: PanoramaSnapshot,
        after: PanoramaSnapshot,
        corrections: Sequence[str],
        equivalences: Sequence[str] = (),
    ) -> ChangeView:
        texts = self.kb.texts.panorama
        levels = self.kb.levels
        items: list[ChangeItem] = [ChangeItem(kind="correcao", text=texts.change_correction.format(item=c)) for c in corrections[:3]]
        items += [ChangeItem(kind="equivalencia", text=texts.change_equivalence.format(item=e)) for e in equivalences[:3]]
        items += [
            ChangeItem(kind="conflito", text=texts.change_conflict.format(item=label))
            for cid, label in after.conflicts.items()
            if cid not in before.conflicts
        ][:2]
        if after.level != before.level and after.level is not None:
            template = texts.change_level_up if (before.level or 0) < after.level else texts.change_level_down
            items.append(
                ChangeItem(
                    kind="nivel",
                    text=template.format(antes=before.level or "—", depois=after.level, nome=levels[after.level].name),
                )
            )
        elif (after.lower, after.upper) != (before.lower, before.upper):
            items.append(ChangeItem(kind="faixa", text=texts.change_range.format(minimo=after.lower, maximo=after.upper)))
        new_na = [label for cid, label in after.not_applicable.items() if cid not in before.not_applicable]
        if new_na:
            items.append(ChangeItem(kind="nao_se_aplica", text=texts.change_not_applicable.format(itens=_join([_lower_first(x) for x in new_na]))))
        for kind, template, field_name, limit in (
            ("regra", texts.change_rule, "rules", 2),
            ("forma", texts.change_form, "forms", 3),
            ("padrao", texts.change_pattern, "patterns", 3),
            ("direito", texts.change_frame, "frames", 2),
            ("acao", texts.change_action, "actions", 3),
        ):
            old, new = getattr(before, field_name), getattr(after, field_name)
            added = [title for ident, title in new.items() if ident not in old][:limit]
            items.extend(
                ChangeItem(kind=kind, text=template.format(titulo=_lower_first(t) if kind == "forma" else t))  # type: ignore[arg-type]
                for t in added
            )
        if not items:
            items.append(ChangeItem(kind="nenhuma", text=texts.change_none))
        return ChangeView(
            title=texts.change_title,
            axis_id=axis_id,
            lower_before=before.lower,
            lower_after=after.lower,
            upper_before=before.upper,
            upper_after=after.upper,
            level_before=before.level,
            level_after=after.level,
            items=items,
        )

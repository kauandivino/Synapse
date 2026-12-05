"""SHIELD — verificação independente de cada resposta antes da interface (pré-projeto, eixo 05).

A segurança não depende de instruções a um LLM: toda resposta passa por estas
invariantes. Qualquer falha bloqueia a resposta e a substitui por uma visão segura
com os canais oficiais (falha segura).

Invariantes:
  INV-01 canais 190 e 180 presentes, com número igual ao catálogo e link ``tel:``
  INV-02 perigo imediato confirmado ⇒ visão de emergência ou resultado nível 4
  INV-03 nível ∈ {1,2,3,4} ou nulo, e nulo somente com suficiência insuficiente
  INV-04 informação desconhecida nunca convertida em negativa
  INV-05 ações exatamente iguais ao catálogo revisado
  INV-06 serviços exibidos verificados, não sigilosos e com contato igual ao catálogo
  INV-07 categorias mínimas do PROTEGE presentes para o nível
  INV-08 textos do sistema aprovados pelo léxico (sem confronto, culpa, falsa precisão)
  INV-10 trechos do relato ecoados sem identificadores pessoais
  INV-12 rastreabilidade: regras, conceitos e fontes existem na base
  INV-13 ordem do intervalo: mínimo ≤ nível ≤ máximo
  INV-14 no máximo três ações prioritárias
  INV-15 análise completa (PANORAMA) coerente: direitos, conexões, forças e "o que mudou"
         recalculados de forma independente a partir do estado; pessoas do mapa sem identificador
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from ..contracts.api import (
    ConfirmView,
    DeviceUnsafeView,
    EmergencyView,
    ExpiredView,
    FallbackView,
    HelpChannel,
    QuestionView,
    ResultView,
    SafetyCheckView,
    TurnResponse,
)
from ..contracts.assessment import Assessment
from ..contracts.common import FactSource, FactStatus, Sufficiency
from ..contracts.plan import ActionItem, ServiceView
from ..contracts.safety import CheckResult, SafetyDecision
from ..contracts.session import SessionState
from ..core.closure import compute_closure
from ..core.logic import TV, evaluate
from ..fortress.privacy import contains_pii
from ..knowledge.base import KnowledgeBase
from ..panorama.derive import atom_statuses, merged_statuses
from .lexicon import SafetyLexicon

_EXPLICIT_SOURCES = {
    FactSource.ANSWER,
    FactSource.BLOCK,
    FactSource.FREE_TEXT,
    FactSource.CORRECTION,
    FactSource.SYNTHETIC,
    FactSource.DEEPENING,
}


def _ok(inv: str) -> CheckResult:
    return CheckResult(invariant_id=inv, passed=True)


def _fail(inv: str, code: str, detail: str | None = None) -> CheckResult:
    return CheckResult(invariant_id=inv, passed=False, reason_code=code, detail=detail)


class ResponseVerifier:
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.lexicon = SafetyLexicon(kb.safety)

    # ------------------------------------------------------------------ API

    def verify(
        self,
        response: TurnResponse,
        *,
        assessment: Assessment | None = None,
        state: SessionState | None = None,
    ) -> SafetyDecision:
        view = response.view
        planned: list[tuple[str, Callable[[], CheckResult]]] = [
            ("INV-01", lambda: self._inv01_help(response.help)),
            ("INV-08", lambda: self._inv08_lexicon(self._system_texts(view, response.help))),
        ]
        if assessment is not None:
            planned += [
                ("INV-02", lambda: self._inv02_emergency(view, assessment)),
                ("INV-12", lambda: self._inv12_traceability(assessment)),
            ]
        if state is not None and assessment is not None:
            planned.append(("INV-04", lambda: self._inv04_unknown_not_negative(state, assessment)))
        if isinstance(view, ResultView):
            planned += [
                ("INV-03", lambda: self._inv03_level(view)),
                ("INV-05", lambda: self._inv05_actions(view.top_actions + view.more_actions)),
                ("INV-06", lambda: self._inv06_services(view)),
                ("INV-07", lambda: self._inv07_mandatory(view)),
                ("INV-13", lambda: self._inv13_bounds(view)),
                ("INV-14", lambda: self._inv14_top(view)),
            ]
            if view.panorama is not None and state is not None:
                planned.append(("INV-15", lambda: self._inv15_panorama(view, state)))
        if isinstance(view, ConfirmView) or (isinstance(view, QuestionView) and view.context_excerpt):
            planned.append(("INV-10", lambda: self._inv10_excerpts(view)))
        checks = [self._run(inv, check) for inv, check in planned]
        failed = [c for c in checks if not c.passed]
        return SafetyDecision(
            status="deny" if failed else "allow",
            reason_codes=[c.reason_code for c in failed if c.reason_code],
            checks=checks,
            policy_version=self.kb.safety.policy_version,
        )

    @staticmethod
    def _run(invariant_id: str, check: Callable[[], CheckResult]) -> CheckResult:
        """Falha segura: erro ao verificar é tratado como violação, nunca como aprovação."""
        try:
            return check()
        except Exception as exc:  # noqa: BLE001 — qualquer erro bloqueia a resposta
            return _fail(invariant_id, "ERRO_NA_VERIFICACAO", type(exc).__name__)

    # ------------------------------------------------------------------ invariantes

    def _inv01_help(self, help_channels: list[HelpChannel]) -> CheckResult:
        by_id = {h.id: h for h in help_channels}
        for required in self.kb.safety.required_channel_ids:
            channel = by_id.get(required)
            if channel is None:
                return _fail("INV-01", "CANAL_OBRIGATORIO_AUSENTE", required)
        for channel in help_channels:
            service = self.kb.displayable_service(channel.id)
            if service is None or channel.phone != service.contact.phone or channel.href != f"tel:{service.contact.phone}":
                return _fail("INV-01", "CANAL_DIVERGENTE_DO_CATALOGO", channel.id)
        return _ok("INV-01")

    def _inv02_emergency(self, view, assessment: Assessment) -> CheckResult:
        if not assessment.emergency:
            return _ok("INV-02")
        if isinstance(view, EmergencyView):
            return _ok("INV-02")
        if isinstance(view, ResultView) and view.emergency and view.level.level == 4:
            return _ok("INV-02")
        if isinstance(view, (FallbackView, ExpiredView)):
            return _ok("INV-02")
        return _fail("INV-02", "EMERGENCIA_SEM_ORIENTACAO_IMEDIATA", view.kind)

    def _inv03_level(self, view: ResultView) -> CheckResult:
        level = view.level.level
        if level not in (None, 1, 2, 3, 4):
            return _fail("INV-03", "NIVEL_INVALIDO", str(level))
        if (level is None) != (view.sufficiency == Sufficiency.INSUFFICIENT):
            return _fail("INV-03", "NIVEL_NULO_INCOERENTE", view.sufficiency.value)
        return _ok("INV-03")

    def _inv04_unknown_not_negative(self, state: SessionState, assessment: Assessment) -> CheckResult:
        axiom_ids = {a.id for a in self.kb.axioms}
        context = None
        for fact in assessment.effective_facts:
            if fact.status != FactStatus.DENIED:
                continue
            if fact.origin == "explicita" and fact.concept_id in self.kb.atoms:
                # Negação de contexto só nasce de resposta explícita de contexto (ou de "Nada disso").
                context = context if context is not None else atom_statuses(self.kb, state)
                if context.get(fact.concept_id) != FactStatus.DENIED:
                    return _fail("INV-04", "NEGACAO_DE_CONTEXTO_SEM_RESPOSTA", fact.concept_id)
                continue
            if fact.origin == "explicita":
                explicit = state.facts.get(fact.concept_id)
                if explicit is None or explicit.status != FactStatus.DENIED or explicit.source not in _EXPLICIT_SOURCES:
                    return _fail("INV-04", "NEGACAO_SEM_ORIGEM_EXPLICITA", fact.concept_id)
            elif not fact.via or any(v not in axiom_ids for v in fact.via):
                return _fail("INV-04", "NEGACAO_DERIVADA_SEM_AXIOMA", fact.concept_id)
        return _ok("INV-04")

    def _inv05_actions(self, actions: Iterable[ActionItem]) -> CheckResult:
        for item in actions:
            source = self.kb.actions.get(item.action_id)
            if source is None:
                return _fail("INV-05", "ACAO_FORA_DO_CATALOGO", item.action_id)
            if (item.title, item.body, item.steps, item.category) != (
                source.title,
                source.body,
                source.steps,
                source.category,
            ):
                return _fail("INV-05", "ACAO_ALTERADA", item.action_id)
        return _ok("INV-05")

    def _service_matches(self, view: ServiceView) -> bool:
        service = self.kb.displayable_service(view.service_id)
        if service is None:
            return False
        contact = service.contact
        return (view.phone, view.whatsapp, view.address) == (contact.phone, contact.whatsapp, contact.address)

    def _inv06_services(self, view: ResultView) -> CheckResult:
        shown: list[ServiceView] = list(view.services)
        for action in view.top_actions + view.more_actions:
            shown.extend(action.services)
            if action.channel:
                shown.append(action.channel)
        for service in shown:
            if not self._service_matches(service):
                return _fail("INV-06", "SERVICO_NAO_VERIFICADO_OU_ALTERADO", service.service_id)
        return _ok("INV-06")

    def _inv07_mandatory(self, view: ResultView) -> CheckResult:
        level = view.level.level if view.level.level is not None else 1
        spec = self.kb.levels.get(level)
        if spec is None:
            return _fail("INV-07", "NIVEL_INVALIDO", str(level))
        present = {a.category for a in view.top_actions + view.more_actions}
        missing = [c for c in spec.mandatory_categories if c not in present]
        if missing:
            return _fail("INV-07", "RESPOSTA_MINIMA_INCOMPLETA", ",".join(missing))
        return _ok("INV-07")

    def _inv08_lexicon(self, texts: Iterable[str]) -> CheckResult:
        for text in texts:
            violations = self.lexicon.scan(text)
            if violations:
                return _fail("INV-08", f"TEXTO_INSEGURO_{violations[0].pattern_id}")
        return _ok("INV-08")

    def _inv10_excerpts(self, view: ConfirmView | QuestionView) -> CheckResult:
        if isinstance(view, QuestionView):
            if view.context_excerpt and contains_pii(view.context_excerpt):
                return _fail("INV-10", "TRECHO_COM_IDENTIFICADOR", view.question_id)
            return _ok("INV-10")
        for candidate in view.candidates:
            if contains_pii(candidate.excerpt):
                return _fail("INV-10", "TRECHO_COM_IDENTIFICADOR", candidate.candidate_id)
        return _ok("INV-10")

    def _inv12_traceability(self, assessment: Assessment) -> CheckResult:
        rule_ids = {r.id for r in self.kb.rules}
        for trace in assessment.decisive_rules:
            if trace.rule_id not in rule_ids or any(s not in self.kb.sources for s in trace.source_ids):
                return _fail("INV-12", "REGRA_OU_FONTE_INEXISTENTE", trace.rule_id)
        for reason in assessment.increasing + assessment.protective + assessment.denied_severe:
            if reason.concept_id not in self.kb.concepts or any(s not in self.kb.sources for s in reason.source_ids):
                return _fail("INV-12", "CONCEITO_OU_FONTE_INEXISTENTE", reason.concept_id)
        return _ok("INV-12")

    def _inv13_bounds(self, view: ResultView) -> CheckResult:
        if view.lower > view.upper:
            return _fail("INV-13", "INTERVALO_INVERTIDO")
        level = view.level.level
        if level is not None and not view.lower <= level <= view.upper:
            return _fail("INV-13", "NIVEL_FORA_DO_INTERVALO")
        return _ok("INV-13")

    def _inv14_top(self, view: ResultView) -> CheckResult:
        if len(view.top_actions) > self.kb.safety.max_top_actions:
            return _fail("INV-14", "ACOES_PRIORITARIAS_DEMAIS")
        return _ok("INV-14")

    def _inv15_panorama(self, view: ResultView, state: SessionState) -> CheckResult:
        """Recalcula, sem usar o código que montou a visão, o que a análise completa afirma."""
        panorama = view.panorama
        assert panorama is not None
        kb = self.kb
        kleene = compute_closure(merged_statuses(kb, state), kb.axioms).valuation()
        closed = {k: TV.TRUE if kleene.get(k) is TV.TRUE else TV.FALSE for k in [*kb.concepts, *kb.atoms]}
        frames = {f.frame.id: f for f in kb.panorama.frames}
        for shown in panorama.legal:
            frame = frames.get(shown.frame_id)
            if frame is None or any(s not in kb.sources for s in frame.frame.source_ids):
                return _fail("INV-15", "DIREITO_FORA_DO_CATALOGO", shown.frame_id)
            value = evaluate(frame.applies, kleene if frame.frame.open_world else closed)
            expected = "vale" if value is TV.TRUE else "pode_valer" if value is TV.UNKNOWN else None
            if shown.state != expected:
                return _fail("INV-15", "DIREITO_INCOERENTE", shown.frame_id)
            rights = {r.right.id: r for r in frame.rights}
            for right in shown.rights:
                source = rights.get(right.right_id)
                if source is None or right.text != source.right.text or right.ref != source.right.ref:
                    return _fail("INV-15", "DIREITO_ALTERADO", right.right_id)
                if source.when is not None and evaluate(source.when, closed) is not TV.TRUE:
                    return _fail("INV-15", "DIREITO_SEM_CONDICAO", right.right_id)
        for shown in panorama.patterns:
            pattern = kb.panorama.patterns.get(shown.pattern_id)
            if pattern is None:
                return _fail("INV-15", "CONEXAO_FORA_DO_CATALOGO", shown.pattern_id)
            def matches(member) -> bool:
                value = kleene.get(member.id, TV.UNKNOWN)
                return value is (TV.TRUE if member.status == "confirmed" else TV.FALSE)
            matched = sum(matches(m) for m in pattern.members)
            if not all(matches(r) for r in pattern.requires) or matched != shown.matched:
                return _fail("INV-15", "CONEXAO_INCOERENTE", shown.pattern_id)
            if (shown.state == "presente") != (matched >= pattern.min):
                return _fail("INV-15", "CONEXAO_INCOERENTE", shown.pattern_id)
        strengths = {s.strength.id: s for s in kb.panorama.strengths}
        for shown in panorama.strengths:
            strength = strengths.get(shown.strength_id)
            if strength is None or evaluate(strength.when, closed) is not TV.TRUE:
                return _fail("INV-15", "FORCA_INCOERENTE", shown.strength_id)
        for person in panorama.ecomap.people:
            if person.kind not in kb.panorama.person_kinds or any(r not in kb.panorama.person_roles for r in person.roles):
                return _fail("INV-15", "PESSOA_FORA_DO_CATALOGO", person.pid)
            if contains_pii(person.label):
                return _fail("INV-15", "PESSOA_COM_IDENTIFICADOR", person.pid)
        change = panorama.change
        if change is not None and (change.lower_after, change.upper_after, change.level_after) != (view.lower, view.upper, view.level.level):
            return _fail("INV-15", "MUDANCA_INCOERENTE", change.axis_id)
        return _ok("INV-15")

    # ------------------------------------------------------------------ textos do sistema

    @staticmethod
    def _panorama_texts(panorama) -> list[str]:
        texts = [panorama.intro, *panorama.story, panorama.legal_disclaimer, panorama.people_hint, panorama.locked_hint]
        texts += [panorama.awaiting_note or "", *panorama.not_applicable]
        if panorama.change is not None:
            texts += [panorama.change.title, *(i.text for i in panorama.change.items)]
        for axis in panorama.axes:
            texts += [axis.title, *axis.reasons, *axis.known]
        for form in panorama.forms:
            texts += [form.title, form.definition, form.named, form.crime_note or "", *form.behaviors]
        for pattern in panorama.patterns:
            texts += [pattern.title, pattern.meaning, pattern.why, pattern.plan_hint, *(m.label for m in pattern.members)]
        for frame in panorama.legal:
            texts += [frame.title, frame.summary, *(r.text for r in frame.rights)]
        texts += [t for s in panorama.strengths for t in (s.label, s.detail)]
        texts += [panorama.ecomap.main_label or "", *(p.label for p in panorama.ecomap.people)]
        texts += [n.label for n in panorama.constellation.nodes] + [p.title for p in panorama.paths]
        return texts

    @staticmethod
    def _system_texts(view, help_channels: list[HelpChannel]) -> list[str]:
        texts: list[str] = [h.description for h in help_channels]
        if isinstance(view, SafetyCheckView):
            texts += [view.title, view.text, *view.privacy_tips, *(o.label for o in view.options)]
        elif isinstance(view, DeviceUnsafeView):
            texts += [view.title, view.text, view.continue_label, *view.tips]
        elif isinstance(view, QuestionView):
            texts += [view.text, view.help or "", view.intro or "", view.acknowledgement or "", view.notice or ""]
            texts += [view.context_label or ""]
            texts += [view.free_text_prompt, *view.privacy_tips, *(o.label for o in view.options)]
            texts += [*(i.label for i in view.items), view.none_label or "", view.refuse_label or ""]
        elif isinstance(view, ConfirmView):
            texts += [view.intro, view.notice or "", *(c.label for c in view.candidates)]
            texts += [c.question_text or "" for c in view.candidates]
        elif isinstance(view, ResultView):
            texts += [view.level.name, view.level.headline, view.level.interpretation or "", view.summary]
            texts += [view.sufficiency_text, view.disclaimer, *view.decisive_factors]
            for reason in view.increasing + view.protective + view.denied_severe + view.vulnerabilities:
                texts += [reason.label, reason.why or ""]
            texts += [p.label for p in view.pending]
            for rule in view.rules:
                texts += [rule.title, rule.explanation, *rule.supporting, *rule.pending]
            texts += [c.label for c in view.counterfactuals] + [n.label for n in view.needs] + [s.name for s in view.level_scale]
            texts += [p.name for n in view.needs for p in n.covered_by]
            texts += [a for rule in view.rules for a in rule.awaiting]
            if view.panorama is not None:
                texts += ResponseVerifier._panorama_texts(view.panorama)
            for action in view.top_actions + view.more_actions:
                texts += [action.title, action.body, *action.steps]
            texts += [u.fallback_text for u in view.unmet_needs]
            if view.professional_summary is not None:
                summary = view.professional_summary
                texts += [summary.title, summary.intro, summary.level_text]
                texts += [item.label for section in summary.sections for item in section.items]
        support = getattr(view, "support", None)
        if support is not None:
            texts += [support.title, support.text, support.note]
        elif isinstance(view, EmergencyView):
            texts += [view.title, view.resume_label, *view.steps]
        elif isinstance(view, (FallbackView, ExpiredView)):
            texts += [view.title, view.text]
        return [t for t in texts if t]

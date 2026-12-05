"""SAFEGRAPH — necessidades → serviços verificados + ações do catálogo revisado.

* Necessidades vêm de gatilhos declarativos (nível e fatos efetivos).
* Canais obrigatórios (190 em emergência, 180 sempre) ficam fora da otimização.
* Os demais serviços são escolhidos por cobertura de conjuntos exata, respeitando
  barreiras relatadas (ex.: não conseguir ir presencialmente) e o horário: com risco
  alto, serviços fechados agora são penalizados e os abertos (ou 24 h) preferidos.
* Serviço não verificado ou sigiloso nunca entra; necessidade sem serviço vira
  lacuna explícita com encaminhamento ao 180 — nunca contato inventado.
* As ações vêm só do catálogo, com texto idêntico ao revisado (SHIELD INV-05).
  Sinais de acolhimento (ex.: ideação suicida) só disparam ações de apoio.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime

from ..contracts.assessment import Assessment
from ..contracts.common import FactStatus
from ..contracts.knowledge import Action, ServiceRecord
from ..contracts.plan import ActionItem, ActionPlan, ExcludedService, NeedItem, ServiceView, SolverTrace, UnmetNeed
from ..core.logic import eval_trigger
from ..knowledge.base import KnowledgeBase
from .schedule import opening_note
from .solver import CoverProblem, solve_exact

# Categorias em que mais de uma ação pode aparecer (ex.: cuidados de saúde distintos).
MULTI_ACTION_CATEGORIES = frozenset({"saude"})


def service_view(service: ServiceRecord, covers: list[str] | None = None, now: datetime | None = None) -> ServiceView:
    open_now, note = opening_note(service, now) if now is not None else (None, None)
    return ServiceView(
        service_id=service.service_id,
        name=service.name,
        type=service.type,
        scope=service.scope,
        channels=list(service.channels),
        phone=service.contact.phone,
        whatsapp=service.contact.whatsapp,
        address=service.contact.address,
        website=service.contact.website,
        hours=service.hours,
        is_24h=service.is_24h,
        covers=sorted(covers if covers is not None else service.capabilities),
        source_url=service.source_url,
        verified_at=service.verified_at,
        open_now=open_now,
        opening_note=note,
    )


def derive_needs(kb: KnowledgeBase, level: int, statuses: Mapping[str, FactStatus]) -> list[NeedItem]:
    needs = [
        NeedItem(need_id=n.id, label=n.label, weight=n.weight, mandatory_channel_id=n.mandatory_channel_id)
        for n in kb.needs.values()
        if eval_trigger(kb.need_triggers[n.id], level, statuses)
    ]
    return sorted(needs, key=lambda n: (-n.weight, n.need_id))


class SafetyPlanner:
    def __init__(self, kb: KnowledgeBase, *, max_services: int = 3):
        self.kb = kb
        self.max_services = max_services

    def eligible_services(
        self, statuses: Mapping[str, FactStatus], unavailable: frozenset[str] = frozenset()
    ) -> tuple[list[ServiceRecord], list[ExcludedService]]:
        mandatory_ids = {n.mandatory_channel_id for n in self.kb.needs.values() if n.mandatory_channel_id}
        cannot_go = statuses.get("pode_ir_presencial") == FactStatus.DENIED
        eligible: list[ServiceRecord] = []
        excluded: list[ExcludedService] = []
        for service in sorted(self.kb.services.values(), key=lambda s: s.service_id):
            if service.service_id in mandatory_ids or not service.capabilities:
                continue
            if service.confidential:
                excluded.append(ExcludedService(service_id=service.service_id, reason="sigiloso"))
            elif service.verification_status != "verificado":
                excluded.append(ExcludedService(service_id=service.service_id, reason="nao_verificado"))
            elif service.service_id in unavailable:
                excluded.append(ExcludedService(service_id=service.service_id, reason="indisponivel_no_momento"))
            elif cannot_go and not service.remote:
                excluded.append(ExcludedService(service_id=service.service_id, reason="exige_presencial"))
            else:
                eligible.append(service)
        return eligible, excluded

    def access_cost(self, service: ServiceRecord, level: int, now: datetime | None) -> float:
        """Custo de acesso: base do catálogo + penalidade por horário quando há urgência."""
        cost = service.access_cost
        if now is None:
            return cost
        status, _ = opening_note(service, now)
        if status is False:
            cost += 3.0 if level >= 3 else 0.5
        elif status is None:
            cost += 0.5 if level >= 3 else 0.0
        return cost

    def plan(
        self,
        assessment: Assessment,
        statuses: Mapping[str, FactStatus],
        *,
        unavailable: frozenset[str] = frozenset(),
        signals: frozenset[str] = frozenset(),
        now: datetime | None = None,
    ) -> ActionPlan:
        level = assessment.effective_level
        needs = derive_needs(self.kb, level, statuses)

        mandatory: list[ServiceView] = []
        for need in needs:
            service = self.kb.displayable_service(need.mandatory_channel_id)
            if service and all(m.service_id != service.service_id for m in mandatory):
                mandatory.append(service_view(service, [need.need_id], now))

        optimizable = [n for n in needs if n.mandatory_channel_id is None]
        eligible, excluded = self.eligible_services(statuses, unavailable)
        problem = CoverProblem(
            needs=tuple(n.need_id for n in optimizable),
            weights={n.need_id: n.weight for n in optimizable},
            services=tuple(s.service_id for s in eligible),
            costs={s.service_id: self.access_cost(s, level, now) for s in eligible},
            covers={s.service_id: frozenset(s.capabilities) for s in eligible},
            max_services=self.max_services,
        )
        solution = solve_exact(problem)
        need_ids = set(problem.needs)
        selected = [
            service_view(self.kb.services[sid], sorted(set(self.kb.services[sid].capabilities) & need_ids), now)
            for sid in solution.selected
        ]
        # Ordem estável: aberto agora (ou 24h) → horário não confirmado → fechado.
        selected.sort(key=lambda s: {True: 0, None: 1, False: 2}[s.open_now])
        unmet = [
            UnmetNeed(need_id=nid, label=self.kb.needs[nid].label, fallback_text=self.kb.texts.unmet_need_fallback)
            for nid in solution.uncovered
        ]
        top, more = self.select_actions(level, statuses, selected + mandatory, signals, now)
        return ActionPlan(
            level_used=level,
            needs=needs,
            top_actions=top,
            more_actions=more,
            services=selected,
            mandatory_channels=mandatory,
            unmet_needs=unmet,
            solver=SolverTrace(
                method=solution.method,
                optimal=solution.optimal,
                objective=solution.objective,
                candidates_considered=len(eligible),
                subsets_evaluated=solution.subsets_evaluated,
                max_services=self.max_services,
                excluded=excluded,
            ),
        )

    def select_actions(
        self,
        level: int,
        statuses: Mapping[str, FactStatus],
        available: list[ServiceView],
        signals: frozenset[str] = frozenset(),
        now: datetime | None = None,
    ) -> tuple[list[ActionItem], list[ActionItem]]:
        chosen: list[Action] = []
        for action in self.kb.actions.values():
            if level not in action.levels:
                continue
            trigger = self.kb.action_triggers[action.id]
            if trigger is not None and not eval_trigger(trigger, level, statuses, signals):
                continue
            chosen.append(action)
        chosen.sort(key=lambda a: (a.priority_for(level), a.id))

        seen_categories: set[str] = set()
        unique: list[Action] = []
        for action in chosen:  # uma ação por categoria (a de maior prioridade), exceto saúde
            if action.category in seen_categories and action.category not in MULTI_ACTION_CATEGORIES:
                continue
            seen_categories.add(action.category)
            unique.append(action)

        items = [self._action_item(a, available, now) for a in unique]
        limit = self.kb.safety.max_top_actions
        return items[:limit], items[limit:]

    def _action_item(self, action: Action, available: list[ServiceView], now: datetime | None) -> ActionItem:
        channel = self.kb.displayable_service(action.channel_id)
        services = [s for s in available if action.need_id and action.need_id in s.covers]
        if channel:
            services = [s for s in services if s.service_id != channel.service_id]
        return ActionItem(
            action_id=action.id,
            category=action.category,
            title=action.title,
            body=action.body,
            steps=list(action.steps),
            need_id=action.need_id,
            channel=service_view(channel, now=now) if channel else None,
            services=services,
        )

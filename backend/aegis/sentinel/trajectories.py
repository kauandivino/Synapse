"""SENTINEL + ORCHESTRA — trajetórias sintéticas de contexto de proteção.

Réplica de estado assistencial com eventos fictícios (não é gêmeo digital de pessoa):
fatos mudam ao longo do tempo, o CORE reavalia, o SAFEGRAPH replaneja e
encaminhamentos simulados percorrem o ciclo de vida do ORCHESTRA. A cada passo
verifica-se que eventos de encaminhamento, sozinhos, nunca reduzem o nível.
"""

from __future__ import annotations

from typing import Any

from ..contracts.common import RISK_TIERS, FactStatus, ReferralStatus
from ..core.engine import CoreEngine, effective_statuses
from ..knowledge.base import KnowledgeBase
from ..orchestra.referral import Referral
from ..safegraph.planner import SafetyPlanner


class TrajectoryRunner:
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.engine = CoreEngine(kb)
        self.planner = SafetyPlanner(kb)

    def _baseline(self, spec: dict[str, Any]) -> dict[str, FactStatus]:
        facts: dict[str, FactStatus] = {}
        if spec.get("risk_default") == "denied":
            facts.update({cid: FactStatus.DENIED for cid in self.kb.concepts_in_tier(*RISK_TIERS)})
        facts.update({cid: FactStatus(status) for cid, status in spec.get("facts", {}).items()})
        return facts

    def run(self, trajectory: dict[str, Any]) -> dict[str, Any]:
        facts = self._baseline(trajectory["baseline"])
        referrals: dict[str, Referral] = {}
        unavailable: set[str] = set()
        steps_out: list[dict[str, Any]] = []
        previous_lower: int | None = None

        for step in trajectory["steps"]:
            notes: list[str] = []
            events = step.get("events", [])
            referral_only = bool(events) and all(e["type"] == "referral" for e in events)

            for event in events:
                if event["type"] in ("fact", "correction"):
                    cid, status = event["concept_id"], FactStatus(event["status"])
                    before = facts.get(cid, FactStatus.UNKNOWN)
                    facts[cid] = status
                    kind = "Correção" if event["type"] == "correction" else "Novo fato"
                    notes.append(f"{kind}: {self.kb.concepts[cid].label_simple} ({before.value} → {status.value})")

            assessment = self.engine.assess(facts)
            statuses = effective_statuses(assessment)
            plan = self.planner.plan(assessment, statuses, unavailable=frozenset(unavailable))

            for event in events:
                if event["type"] != "referral":
                    continue
                notes.extend(self._apply_referral(event, step["label"], referrals, unavailable, assessment, statuses))
            if any(e["type"] == "referral" for e in events):
                plan = self.planner.plan(assessment, statuses, unavailable=frozenset(unavailable))

            invariant_ok = not (referral_only and previous_lower is not None and assessment.lower < previous_lower)
            steps_out.append(
                {
                    "label": step["label"],
                    "narrative": step.get("narrative"),
                    "notes": notes,
                    "level": assessment.level,
                    "level_name": self.kb.levels[assessment.level].name if assessment.level else "Avaliação incompleta",
                    "lower": assessment.lower,
                    "upper": assessment.upper,
                    "sufficiency": assessment.sufficiency.value,
                    "decisive_rules": [r.rule_id for r in assessment.decisive_rules],
                    "summary": assessment.summary,
                    "top_actions": [a.title for a in plan.top_actions],
                    "services": [{"id": s.service_id, "name": s.name, "covers": s.covers} for s in plan.services],
                    "unmet_needs": [u.need_id for u in plan.unmet_needs],
                    "referrals": [
                        {
                            "referral_id": r.referral_id,
                            "need_id": r.need_id,
                            "service_id": r.service_id,
                            "service_name": self.kb.services[r.service_id].name,
                            "status": r.status.value,
                            "history": [list(h) for h in r.history],
                        }
                        for r in referrals.values()
                    ],
                    "invariant_referral_does_not_reduce_level": invariant_ok,
                }
            )
            previous_lower = assessment.lower

        return {
            "id": trajectory["id"],
            "title": trajectory["title"],
            "description": trajectory["description"],
            "demo_only": True,
            "steps": steps_out,
            "all_invariants_hold": all(s["invariant_referral_does_not_reduce_level"] for s in steps_out),
        }

    def _apply_referral(self, event, label, referrals, unavailable, assessment, statuses) -> list[str]:
        rid = event["referral_id"]
        if event["action"] == "recommend":
            service_id = self._service_for(event["need_id"], assessment, statuses, unavailable)
            if service_id is None:
                return [f"Sem serviço verificado para '{event['need_id']}': orientar pelo Ligue 180."]
            referrals[rid] = Referral.recommend(rid, event["need_id"], service_id, label)
            return [f"Encaminhamento recomendado: {self.kb.services[service_id].name}"]

        current = referrals[rid]
        updated = current.transition(ReferralStatus(event["to"]), label)
        referrals[rid] = updated
        notes = [f"Encaminhamento {rid}: {current.status.value} → {updated.status.value}"]
        if updated.needs_replan:
            unavailable.add(updated.service_id)
            alternative = self._service_for(updated.need_id, assessment, statuses, unavailable)
            if alternative is None:
                notes.append("Replanejamento: nenhuma alternativa verificada; orientar pelo Ligue 180.")
            else:
                new_id = f"{rid}-r"
                referrals[new_id] = Referral.recommend(new_id, updated.need_id, alternative, label)
                notes.append(f"Replanejamento: nova recomendação para {self.kb.services[alternative].name}")
        return notes

    def _service_for(self, need_id, assessment, statuses, unavailable) -> str | None:
        plan = self.planner.plan(assessment, statuses, unavailable=frozenset(unavailable))
        for service in plan.services:
            if need_id in service.covers:
                return service.service_id
        eligible, _ = self.planner.eligible_services(statuses, frozenset(unavailable))
        candidates = sorted((s for s in eligible if need_id in s.capabilities), key=lambda s: (s.access_cost, s.service_id))
        return candidates[0].service_id if candidates else None

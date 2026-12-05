"""Modo demonstrativo (profissional, gestor e laboratório) — somente dados sintéticos.

Reaproveita exatamente o mesmo caminho de produção (CORE, PRISM, SAFEGRAPH,
SHIELD), expondo a trilha técnica que a interface da mulher nunca mostra.
"""

from __future__ import annotations

import json
import threading
from functools import cached_property
from pathlib import Path
from typing import Any

from .contracts.common import RISK_TIERS, FactSource, FactStatus, Phase
from .contracts.session import Fact, SessionState
from .orchestra.simulation import parse_config, simulate
from .runtime import Runtime
from .sentinel.trajectories import TrajectoryRunner


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class DemoService:
    def __init__(self, runtime: Runtime):
        self.rt = runtime
        self.kb = runtime.kb
        self.orchestrator = runtime.orchestrator
        self._sim_cache: dict[tuple[str, int], dict[str, Any]] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ fixtures

    @cached_property
    def _cases(self) -> dict[str, Any]:
        return _read_json(self.rt.settings.fixtures_dir / "cases.json")

    @cached_property
    def _trajectories(self) -> list[dict[str, Any]]:
        return _read_json(self.rt.settings.fixtures_dir / "trajectories.json")

    @cached_property
    def _orchestra(self):
        return parse_config(_read_json(self.rt.settings.fixtures_dir / "orchestra_scenarios.json"))

    def case_facts(self, case: dict[str, Any]) -> dict[str, FactStatus]:
        facts: dict[str, FactStatus] = {}
        if case.get("risk_default") == "denied":
            facts.update({cid: FactStatus.DENIED for cid in self.kb.concepts_in_tier(*RISK_TIERS)})
        facts.update({cid: FactStatus(status) for cid, status in case.get("facts", {}).items()})
        return facts

    # ------------------------------------------------------------------ casos (modo profissional)

    def list_cases(self) -> list[dict[str, Any]]:
        return [
            {
                "id": c["id"],
                "title": c["title"],
                "group": c["group"],
                "expected_level": c["expected_level"],
                "tags": c.get("tags", []),
            }
            for c in self._cases["cases"]
        ]

    def get_case(self, case_id: str) -> dict[str, Any] | None:
        return next((c for c in self._cases["cases"] if c["id"] == case_id), None)

    def assess(self, facts: dict[str, FactStatus], *, case: dict[str, Any] | None = None) -> dict[str, Any]:
        unknown = [cid for cid in facts if cid not in self.kb.concepts]
        if unknown:
            raise ValueError(f"conceitos desconhecidos: {unknown}")
        state = SessionState(
            session_id="demo",
            created_at=0,
            last_activity_at=0,
            knowledge_hash=self.kb.content_hash,
            phase=Phase.RESULT,
            facts={
                cid: Fact(concept_id=cid, status=status, source=FactSource.SYNTHETIC, turn=0)
                for cid, status in facts.items()
            },
            asked=[self.kb.questions_by_concept[cid].id for cid in facts if cid in self.kb.questions_by_concept],
            answered_count=len(facts),
            emergency_acknowledged=True,
        )
        outcome = self.orchestrator.evaluate_state(state)
        step = outcome.step
        selection = self.orchestrator.selector.select(state.explicit_statuses(), state.asked, answered_count=0)
        assert step is not None and step.assessment is not None and step.plan is not None
        return {
            "case": case,
            "facts": [
                {
                    "concept_id": cid,
                    "label": self.kb.concepts[cid].label_simple,
                    "tier": self.kb.concepts[cid].tier.value,
                    "status": status.value,
                    "fonar_ref": self.kb.concepts[cid].fonar_ref,
                }
                for cid, status in sorted(facts.items())
            ],
            "assessment": step.assessment.model_dump(mode="json"),
            "plan": step.plan.model_dump(mode="json"),
            "next_question": (
                {"question_id": selection.question.id, "text": selection.question.text, "reason": selection.reason}
                if selection.question
                else {"question_id": None, "text": None, "reason": selection.reason}
            ),
            "ranking": [s.as_dict() for s in selection.ranking],
            "shield": outcome.decision.model_dump(mode="json") if outcome.decision else None,
            "view_kind": outcome.response.view.kind,
        }

    def assess_case(self, case_id: str) -> dict[str, Any] | None:
        case = self.get_case(case_id)
        if case is None:
            return None
        return self.assess(self.case_facts(case), case=case)

    # ------------------------------------------------------------------ extração (laboratório do PRISM)

    def extract(self, text: str) -> dict[str, Any]:
        outcome = self.rt.extractor.extract(text)
        affect = self.orchestrator.affect.analyze(outcome.scrubbed_text).with_llm(outcome.affect_signals)
        return {
            "llm_available": self.rt.extractor.available,
            "llm_used": outcome.llm_used,
            "model": outcome.model,
            "extraction_mode": self.rt.extractor.mode,
            "local_used": outcome.local_used,
            "local_model": outcome.local_model,
            "latency_ms": outcome.latency_ms,
            "error": outcome.error,
            "affect": {
                "signals": list(affect.signals),
                "sources": affect.sources,
                "scores": affect.scores,
                "llm_evidence": [{"signal": a.signal, "evidence": a.evidence} for a in outcome.affect],
                "affect_model": self.orchestrator.affect.model_version,
            },
            "scrubbed_text": outcome.scrubbed_text,
            "scrub_counts": outcome.scrub_counts,
            "emergency_signals": outcome.emergency_signals,
            "possible_danger": list(outcome.possible_danger),
            "candidates": [
                {**c.model_dump(mode="json"), "label": self.kb.concepts[c.concept_id].label_simple}
                for c in outcome.candidates
            ],
            "rejected": [{"concept_id": r.concept_id, "reason": r.reason} for r in outcome.rejected],
        }

    # ------------------------------------------------------------------ SENTINEL / ORCHESTRA

    def list_trajectories(self) -> list[dict[str, Any]]:
        return [{"id": t["id"], "title": t["title"], "description": t["description"]} for t in self._trajectories]

    def run_trajectory(self, trajectory_id: str) -> dict[str, Any] | None:
        spec = next((t for t in self._trajectories if t["id"] == trajectory_id), None)
        return TrajectoryRunner(self.kb).run(spec) if spec else None

    def list_scenarios(self) -> dict[str, Any]:
        institutions, scenarios = self._orchestra
        return {
            "institutions": [i.__dict__ for i in institutions],
            "scenarios": [{"id": s.id, "label": s.label, "description": s.description} for s in scenarios],
            "demo_only": True,
        }

    def simulate(self, scenario_ids: list[str], replications: int) -> list[dict[str, Any]]:
        institutions, scenarios = self._orchestra
        by_id = {s.id: s for s in scenarios}
        results = []
        for sid in scenario_ids:
            if sid not in by_id:
                raise ValueError(f"cenário desconhecido: {sid}")
            key = (sid, replications)
            with self._lock:
                if key not in self._sim_cache:
                    self._sim_cache[key] = simulate(by_id[sid], institutions, replications=replications)
                results.append(self._sim_cache[key])
        return results

    # ------------------------------------------------------------------ base de conhecimento e laboratório

    def knowledge_summary(self) -> dict[str, Any]:
        kb = self.kb
        return {
            "knowledge_version": kb.version,
            "rules_version": kb.rules_version,
            "knowledge_hash": kb.content_hash,
            "status": kb.manifest.status,
            "levels": [lv.model_dump(mode="json") for lv in kb.levels.values()],
            "rules": [
                {
                    "id": r.id,
                    "level": r.level,
                    "title": r.rule.title,
                    "rationale": r.rule.rationale,
                    "concepts": sorted(r.atoms),
                    "source_ids": r.rule.source_ids,
                    "review_status": r.rule.review_status,
                }
                for r in kb.rules
            ],
            "concepts": [
                {"id": c.id, "label": c.label_simple, "tier": c.tier.value, "fonar_ref": c.fonar_ref, "complementary": c.complementary}
                for c in kb.concepts.values()
            ],
            "sources": [s.model_dump(mode="json") for s in kb.sources.values()],
            "services": [
                {
                    "service_id": s.service_id,
                    "name": s.name,
                    "verification_status": s.verification_status,
                    "verification_note": s.verification_note,
                    "source_url": s.source_url,
                }
                for s in kb.services.values()
            ],
            "exclusions": [e.model_dump() for e in kb.manifest.deliberate_exclusions],
        }

    def lab_report(self) -> dict[str, Any] | None:
        path = self.rt.settings.reports_dir / "latest.json"
        return _read_json(path) if path.is_file() else None

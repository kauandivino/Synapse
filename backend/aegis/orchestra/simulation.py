"""ORCHESTRA — simulação de eventos discretos da rede de proteção (SimPy).

Gêmeo digital *demonstrativo* da rede: instituições fictícias com capacidade,
filas e tempos de atendimento; casos sintéticos chegam com nível de risco e
percorrem rotas de encaminhamento. Compara disciplinas de fila e capacidades.

Todos os parâmetros são fictícios e marcados ``demo_only``. Não representam
capacidade real de nenhum serviço público. Saídas são apenas agregadas.
"""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Any

import simpy


@dataclass(frozen=True)
class InstitutionSpec:
    id: str
    label: str
    capacity: int
    mean_service_hours: float


@dataclass(frozen=True)
class ScenarioSpec:
    id: str
    label: str
    description: str
    discipline: str  # "fifo" | "prioridade"
    arrivals_per_day: float
    horizon_days: int
    level_mix: dict[int, float]
    routes: dict[int, list[str]]
    sla_hours: dict[int, float]
    authorization_probability: dict[int, float]
    mean_authorization_hours: float
    capacity_overrides: dict[str, int] = field(default_factory=dict)


@dataclass
class _Replication:
    completion_hours: dict[int, list[float]]
    within_sla: dict[int, int]
    arrived: dict[int, int]
    not_authorized: int
    pending_at_end: int
    waits: dict[str, list[float]]
    busy_hours: dict[str, float]


def _run_once(scenario: ScenarioSpec, institutions: list[InstitutionSpec], seed: int) -> _Replication:
    rng = random.Random(seed)
    env = simpy.Environment()
    capacity = {i.id: scenario.capacity_overrides.get(i.id, i.capacity) for i in institutions}
    resources = {i.id: simpy.PriorityResource(env, capacity=capacity[i.id]) for i in institutions}
    mean_service = {i.id: i.mean_service_hours for i in institutions}
    levels = sorted(scenario.level_mix)
    weights = [scenario.level_mix[lv] for lv in levels]

    rep = _Replication(
        completion_hours={lv: [] for lv in levels},
        within_sla={lv: 0 for lv in levels},
        arrived={lv: 0 for lv in levels},
        not_authorized=0,
        pending_at_end=0,
        waits={i.id: [] for i in institutions},
        busy_hours={i.id: 0.0 for i in institutions},
    )
    in_progress = {"n": 0}
    horizon = scenario.horizon_days * 24.0

    def case(level: int):
        start = env.now
        in_progress["n"] += 1
        yield env.timeout(rng.expovariate(1.0 / scenario.mean_authorization_hours))
        if rng.random() > scenario.authorization_probability[level]:
            rep.not_authorized += 1
            in_progress["n"] -= 1
            return
        priority = (5 - level) if scenario.discipline == "prioridade" else 0
        for inst in scenario.routes[level]:
            queued_at = env.now
            with resources[inst].request(priority=priority) as request:
                yield request
                rep.waits[inst].append(env.now - queued_at)
                service = rng.expovariate(1.0 / mean_service[inst])
                rep.busy_hours[inst] += service
                yield env.timeout(service)
        elapsed = env.now - start
        rep.completion_hours[level].append(elapsed)
        if elapsed <= scenario.sla_hours[level]:
            rep.within_sla[level] += 1
        in_progress["n"] -= 1

    def arrivals():
        rate_per_hour = scenario.arrivals_per_day / 24.0
        while True:
            yield env.timeout(rng.expovariate(rate_per_hour))
            if env.now > horizon:
                return
            level = rng.choices(levels, weights)[0]
            rep.arrived[level] += 1
            env.process(case(level))

    env.process(arrivals())
    env.run(until=horizon)
    rep.pending_at_end = in_progress["n"]
    return rep


def _mean_ci(values: list[float]) -> dict[str, float]:
    if not values:
        return {"media": 0.0, "ic95": 0.0}
    mean = statistics.fmean(values)
    half = 1.96 * statistics.stdev(values) / math.sqrt(len(values)) if len(values) > 1 else 0.0
    return {"media": round(mean, 2), "ic95": round(half, 2)}


def _p90(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(math.ceil(0.9 * len(ordered))) - 1)]


def simulate(
    scenario: ScenarioSpec, institutions: list[InstitutionSpec], *, replications: int = 20, base_seed: int = 1
) -> dict[str, Any]:
    reps = [_run_once(scenario, institutions, base_seed + i) for i in range(replications)]
    levels = sorted(scenario.level_mix)
    horizon = scenario.horizon_days * 24.0
    capacity = {i.id: scenario.capacity_overrides.get(i.id, i.capacity) for i in institutions}

    by_level = {}
    for lv in levels:
        means = [statistics.fmean(r.completion_hours[lv]) for r in reps if r.completion_hours[lv]]
        p90s = [_p90(r.completion_hours[lv]) for r in reps if r.completion_hours[lv]]
        sla = [r.within_sla[lv] / len(r.completion_hours[lv]) * 100 for r in reps if r.completion_hours[lv]]
        by_level[str(lv)] = {
            "tempo_ate_conclusao_h": _mean_ci(means),
            "p90_h": _mean_ci(p90s),
            "dentro_do_prazo_pct": _mean_ci(sla),
            "prazo_h": scenario.sla_hours[lv],
        }
    by_institution = {}
    for inst in institutions:
        waits = [statistics.fmean(r.waits[inst.id]) for r in reps if r.waits[inst.id]]
        utilization = [r.busy_hours[inst.id] / (horizon * capacity[inst.id]) * 100 for r in reps]
        by_institution[inst.id] = {
            "rotulo": inst.label,
            "capacidade": capacity[inst.id],
            "espera_media_h": _mean_ci(waits),
            "utilizacao_pct": _mean_ci(utilization),
        }
    return {
        "cenario": scenario.id,
        "rotulo": scenario.label,
        "descricao": scenario.description,
        "disciplina": scenario.discipline,
        "replicacoes": replications,
        "horizonte_dias": scenario.horizon_days,
        "por_nivel": by_level,
        "por_instituicao": by_institution,
        "pendentes_ao_final": _mean_ci([float(r.pending_at_end) for r in reps]),
        "sem_autorizacao": _mean_ci([float(r.not_authorized) for r in reps]),
        "demo_only": True,
        "aviso": "Parâmetros fictícios. Não representa capacidade real de serviços públicos.",
    }


def parse_config(raw: dict[str, Any]) -> tuple[list[InstitutionSpec], list[ScenarioSpec]]:
    institutions = [InstitutionSpec(**i) for i in raw["institutions"]]
    scenarios = []
    for s in raw["scenarios"]:
        scenarios.append(
            ScenarioSpec(
                id=s["id"],
                label=s["label"],
                description=s["description"],
                discipline=s["discipline"],
                arrivals_per_day=s["arrivals_per_day"],
                horizon_days=s["horizon_days"],
                level_mix={int(k): v for k, v in s["level_mix"].items()},
                routes={int(k): v for k, v in s["routes"].items()},
                sla_hours={int(k): v for k, v in s["sla_hours"].items()},
                authorization_probability={int(k): v for k, v in s["authorization_probability"].items()},
                mean_authorization_hours=s["mean_authorization_hours"],
                capacity_overrides=s.get("capacity_overrides", {}),
            )
        )
    return institutions, scenarios

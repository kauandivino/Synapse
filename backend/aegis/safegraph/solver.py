"""Cobertura de conjuntos ponderada com penalidade (pré-projeto, eixo 04).

    minimizar  Σ_j c_j·x_j + Σ_i w_i·z_i
    sujeito a  Σ_j a_ij·x_j + z_i ≥ 1   para toda necessidade i
               Σ_j x_j ≤ K              (no máximo K serviços sugeridos)
               x_j, z_i ∈ {0, 1}

O solucionador padrão é exato por enumeração (instâncias municipais são pequenas:
dezenas de serviços, K = 3), determinístico e sem dependências. O CP-SAT do
OR-Tools é usado, quando instalado, para validar a otimalidade no laboratório.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class CoverProblem:
    needs: tuple[str, ...]
    weights: Mapping[str, float]
    services: tuple[str, ...]
    costs: Mapping[str, float]
    covers: Mapping[str, frozenset[str]]
    max_services: int


@dataclass(frozen=True)
class CoverSolution:
    selected: tuple[str, ...]
    uncovered: tuple[str, ...]
    objective: float
    subsets_evaluated: int
    method: str
    optimal: bool


def _objective(problem: CoverProblem, selected: tuple[str, ...]) -> tuple[float, frozenset[str]]:
    covered = frozenset().union(*(problem.covers[s] for s in selected)) & frozenset(problem.needs)
    cost = sum(problem.costs[s] for s in selected)
    penalty = sum(problem.weights[n] for n in problem.needs if n not in covered)
    return cost + penalty, covered


def solve_exact(problem: CoverProblem) -> CoverSolution:
    need_set = frozenset(problem.needs)
    relevant = tuple(sorted(s for s in problem.services if problem.covers[s] & need_set))
    best_key: tuple[float, int, tuple[str, ...]] | None = None
    best_covered: frozenset[str] = frozenset()
    evaluated = 0
    for size in range(0, min(problem.max_services, len(relevant)) + 1):
        for combo in combinations(relevant, size):
            evaluated += 1
            value, covered = _objective(problem, combo)
            key = (round(value, 9), size, combo)
            if best_key is None or key < best_key:
                best_key, best_covered = key, covered
    assert best_key is not None
    selected = best_key[2]
    uncovered = tuple(n for n in problem.needs if n not in best_covered)
    return CoverSolution(selected, uncovered, best_key[0], evaluated, "enumeracao_exata", True)


def solve_ortools(problem: CoverProblem) -> CoverSolution | None:
    """Mesma formulação em CP-SAT. Retorna ``None`` se o OR-Tools não estiver instalado."""
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return None
    scale = 1000
    model = cp_model.CpModel()
    x = {s: model.NewBoolVar(f"x_{s}") for s in problem.services}
    z = {n: model.NewBoolVar(f"z_{n}") for n in problem.needs}
    for need in problem.needs:
        model.Add(sum(x[s] for s in problem.services if need in problem.covers[s]) + z[need] >= 1)
    model.Add(sum(x.values()) <= problem.max_services)
    model.Minimize(
        sum(int(round(problem.costs[s] * scale)) * x[s] for s in problem.services)
        + sum(int(round(problem.weights[n] * scale)) * z[n] for n in problem.needs)
    )
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5.0
    solver.parameters.num_search_workers = 1
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    selected = tuple(sorted(s for s in problem.services if solver.Value(x[s])))
    uncovered = tuple(n for n in problem.needs if solver.Value(z[n]))
    value, _ = _objective(problem, selected)
    return CoverSolution(selected, uncovered, round(value, 9), 0, "ortools_cp_sat", status == cp_model.OPTIMAL)

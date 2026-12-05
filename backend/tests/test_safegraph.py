import itertools
import random

import pytest

from aegis.contracts.common import FactStatus as S
from aegis.core.engine import effective_statuses
from aegis.safegraph.planner import SafetyPlanner
from aegis.safegraph.solver import CoverProblem, solve_exact, solve_ortools


def brute_force(problem: CoverProblem) -> float:
    best = float("inf")
    for size in range(problem.max_services + 1):
        for combo in itertools.combinations(problem.services, size):
            covered = set().union(*(problem.covers[s] for s in combo)) if combo else set()
            value = sum(problem.costs[s] for s in combo) + sum(problem.weights[n] for n in problem.needs if n not in covered)
            best = min(best, value)
    return round(best, 9)


def random_problem(seed: int) -> CoverProblem:
    rng = random.Random(seed)
    needs = tuple(f"n{i}" for i in range(rng.randint(1, 6)))
    services = tuple(f"s{i}" for i in range(rng.randint(1, 9)))
    return CoverProblem(
        needs=needs,
        weights={n: rng.choice([3, 5, 8, 9]) for n in needs},
        services=services,
        costs={s: rng.choice([1, 1.5, 2, 3]) for s in services},
        covers={s: frozenset(rng.sample(needs, rng.randint(0, len(needs)))) for s in services},
        max_services=3,
    )


@pytest.mark.parametrize("seed", range(40))
def test_solucionador_exato_e_otimo(seed):
    problem = random_problem(seed)
    assert solve_exact(problem).objective == brute_force(problem)


@pytest.mark.parametrize("seed", range(15))
def test_concorda_com_or_tools(seed):
    problem = random_problem(seed)
    reference = solve_ortools(problem)
    if reference is None:
        pytest.skip("OR-Tools não instalado")
    assert solve_exact(problem).objective == pytest.approx(reference.objective)


def plan(runtime, facts):
    assessment = runtime.orchestrator.engine.assess(facts)
    return SafetyPlanner(runtime.kb).plan(assessment, effective_statuses(assessment))


def test_somente_servicos_verificados(runtime, all_denied):
    result = plan(runtime, {**all_denied, "estrangulamento": S.CONFIRMED})
    assert all(runtime.kb.services[s.service_id].displayable for s in result.services)
    assert {e.service_id for e in result.solver.excluded if e.reason == "nao_verificado"} >= {"svc_creas"}


def test_barreira_presencial_replaneja_para_canal_remoto(runtime, all_denied):
    base = {**all_denied, "estrangulamento": S.CONFIRMED}
    presencial = plan(runtime, base)
    remoto = plan(runtime, {**base, "pode_ir_presencial": S.DENIED})
    assert all(runtime.kb.services[s.service_id].remote for s in remoto.services)
    assert {s.service_id for s in presencial.services} != {s.service_id for s in remoto.services}


def test_emergencia_inclui_190_fora_da_otimizacao(runtime, all_denied):
    result = plan(runtime, {**all_denied, "perigo_imediato": S.CONFIRMED})
    assert "svc_190" in [s.service_id for s in result.mandatory_channels]
    assert result.top_actions[0].category == "emergencia_190"


def test_necessidade_sem_servico_vira_lacuna_explicita(runtime, all_denied):
    result = plan(runtime, {**all_denied, "estrangulamento": S.CONFIRMED, "lugar_seguro": S.DENIED})
    unmet = {u.need_id for u in result.unmet_needs}
    assert "acolhimento" in unmet
    assert all("180" in u.fallback_text for u in result.unmet_needs)


def test_no_maximo_tres_acoes_prioritarias(runtime, all_denied):
    result = plan(runtime, {**all_denied, "estrangulamento": S.CONFIRMED, "violencia_sexual": S.CONFIRMED})
    assert len(result.top_actions) <= 3
    assert "a_violencia_sexual_saude" in [a.action_id for a in result.top_actions + result.more_actions]


# ---------------------------------------------------------------- horário ("aberto agora")


def _scheduled_service(kb):
    return next(s for s in kb.services.values() if s.schedule and not s.is_24h)


def test_horario_24h_aberto_e_fechado(kb):
    from datetime import datetime

    from aegis.safegraph.schedule import BRT, opening_note

    assert opening_note(kb.services["svc_180"], datetime(2026, 12, 6, 3, 0, tzinfo=BRT)) == (True, "Atende 24 horas")
    service = _scheduled_service(kb)  # segunda a sexta, 8h–12h e 14h–18h
    assert opening_note(service, datetime(2026, 12, 3, 9, 30, tzinfo=BRT))[0] is True  # quinta de manhã
    closed, note = opening_note(service, datetime(2026, 12, 3, 12, 30, tzinfo=BRT))  # intervalo de almoço
    assert closed is False and note.endswith("abre hoje às 14:00")
    closed, note = opening_note(service, datetime(2026, 12, 4, 22, 0, tzinfo=BRT))  # sexta à noite
    assert closed is False and "segunda às 08:00" in note


def test_horario_nao_publicado_nunca_aparece_como_aberto(kb):
    from datetime import datetime

    from aegis.safegraph.schedule import BRT, opening_note

    unknown = next(s for s in kb.services.values() if not s.schedule and not s.is_24h)
    assert opening_note(unknown, datetime(2026, 12, 3, 10, 0, tzinfo=BRT)) == (None, "Horário não confirmado")


def test_servicos_abertos_vem_antes_dos_fechados_a_noite(kb, engine, all_denied):
    from datetime import datetime

    from aegis.safegraph.schedule import BRT

    statuses = {**all_denied, "acesso_arma": S.CONFIRMED, "ameaca_morte": S.CONFIRMED}
    assessment = engine.assess(statuses)
    assert assessment.level == 4
    planner = SafetyPlanner(kb)
    night = planner.plan(assessment, statuses, now=datetime(2026, 12, 5, 23, 0, tzinfo=BRT))
    states = [s.open_now for s in night.services]
    assert True in states, "no nível 4, à noite, deve haver serviço aberto agora"
    rank = {True: 0, None: 1, False: 2}
    assert [rank[s] for s in states] == sorted(rank[s] for s in states)
    for service in night.services:
        if service.open_now is False:
            assert "abre" in (service.opening_note or "")

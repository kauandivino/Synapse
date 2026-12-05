import json

import pytest

from aegis.contracts.common import ReferralStatus as R
from aegis.errors import InvalidTransition
from aegis.orchestra.referral import Referral
from aegis.orchestra.simulation import parse_config, simulate
from aegis.sentinel.trajectories import TrajectoryRunner


def test_ciclo_de_encaminhamento_valido():
    ref = Referral.recommend("r1", "medida_protetiva", "svc", "d0")
    for status in (R.AUTORIZADO, R.RECEBIDO, R.CONCLUIDO):
        ref = ref.transition(status, "d")
    assert ref.terminal and not ref.needs_replan
    assert [h[1] for h in ref.history] == ["recomendado", "autorizado", "recebido", "concluido"]


def test_transicao_invalida_e_rejeitada():
    ref = Referral.recommend("r1", "medida_protetiva", "svc", "d0")
    with pytest.raises(InvalidTransition):
        ref.transition(R.CONCLUIDO, "d1")  # recomendado não equivale a atendido


def test_indisponivel_aciona_replanejamento():
    ref = Referral.recommend("r1", "n", "svc", "d0").transition(R.INDISPONIVEL, "d1")
    assert ref.needs_replan


@pytest.fixture(scope="module")
def trajectories(settings):
    return json.loads((settings.fixtures_dir / "trajectories.json").read_text(encoding="utf-8"))


def test_trajetorias_respeitam_invariantes(kb, trajectories):
    runner = TrajectoryRunner(kb)
    results = {t["id"]: runner.run(t) for t in trajectories}
    assert all(r["all_invariants_hold"] for r in results.values())
    assert [s["level"] for s in results["T1"]["steps"]] == [2, 3, 4]
    assert {s["level"] for s in results["T2"]["steps"]} == {3}  # encaminhar não reduz o risco
    assert [s["level"] for s in results["T3"]["steps"]] == [3, 2]
    assert [s["level"] for s in results["T4"]["steps"]] == [None, 1]


def test_replanejamento_troca_servico(kb, trajectories):
    t2 = next(t for t in trajectories if t["id"] == "T2")
    result = TrajectoryRunner(kb).run(t2)
    final = {r["referral_id"]: r for r in result["steps"][-1]["referrals"]}
    assert final["r1"]["status"] == "indisponivel" and final["r1-r"]["status"] == "concluido"
    assert final["r1"]["service_id"] != final["r1-r"]["service_id"]


def test_simulacao_deterministica_e_prioridade_ajuda_nivel_4(settings):
    raw = json.loads((settings.fixtures_dir / "orchestra_scenarios.json").read_text(encoding="utf-8"))
    institutions, scenarios = parse_config(raw)
    by_id = {s.id: s for s in scenarios}
    fifo_a = simulate(by_id["fifo"], institutions, replications=8)
    fifo_b = simulate(by_id["fifo"], institutions, replications=8)
    assert fifo_a == fifo_b
    priority = simulate(by_id["prioridade"], institutions, replications=8)
    assert (
        priority["por_nivel"]["4"]["tempo_ate_conclusao_h"]["media"]
        < fifo_a["por_nivel"]["4"]["tempo_ate_conclusao_h"]["media"]
    )
    assert fifo_a["demo_only"] is True

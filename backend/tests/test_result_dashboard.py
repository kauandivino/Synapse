"""Dados do painel completo (segunda camada da tela final): só reorganizam o que o CORE, o SAFEGRAPH e o
SENTINEL já calcularam, passam pelo SHIELD e são coerentes entre si."""

from __future__ import annotations

from .test_api import answer_until_result, start, turn


def result_for(client, kb, truth):
    body = start(client)
    body = turn(client, body["state_token"], {"type": "safety_answer", "answer": "sim"})
    body = answer_until_result(client, body, truth, kb)
    assert body["view"]["kind"] == "result" and body["meta"]["safety_status"] == "allow"
    return body["view"]


def test_painel_traz_escala_regras_linha_do_tempo_e_cobertura(client, kb):
    view = result_for(client, kb, {"ciume_controle": "sim", "perseguicao": "sim"})
    assert [s["level"] for s in view["level_scale"]] == [1, 2, 3, 4]
    assert {r["state"] for r in view["rules"]} <= {"aplicada", "possivel", "descartada", "contexto"}
    applied = [r for r in view["rules"] if r["state"] == "aplicada"]
    assert applied and max(r["level"] for r in applied) == view["lower"]
    assert all(r["supporting"] for r in applied)  # cada regra aplicada mostra as respostas que a sustentam
    assert view["timeline"] and view["timeline"][-1]["lower"] == view["lower"]


def test_toda_necessidade_tem_quem_atende_ou_aparece_como_lacuna(client, kb):
    view = result_for(client, kb, {"ciume_controle": "sim"})
    unmet = {u["need_id"] for u in view["unmet_needs"]}
    for need in view["needs"]:
        assert need["covered_by"] or need["need_id"] in unmet, need
    # Canais obrigatórios (como o Ligue 180) contam como cobertura da necessidade que atendem.
    providers = {p["service_id"] for n in view["needs"] for p in n["covered_by"]}
    assert providers


def test_cenarios_e_se_nao_trazem_percentuais(client, kb):
    view = result_for(client, kb, {"ciume_controle": "sim", "ameaca_morte": "sim"})
    assert view["counterfactuals"]
    for scenario in view["counterfactuals"]:
        assert 1 <= scenario["level_without"] <= 4 and "%" not in scenario["label"]

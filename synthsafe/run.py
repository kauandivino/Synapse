"""SYNTHSAFE — executa os experimentos e grava o relatório reprodutível.

Uso (na raiz do repositório):
    .venv/Scripts/python -m synthsafe.run                 # tudo o que não usa LLM (E1–E7 locais e prova formal)
    .venv/Scripts/python -m synthsafe.run --llm           # + E2b/E2e (extração por LLM) e E6 com LLM (com cache)
    .venv/Scripts/python -m synthsafe.run --llm --llm-baseline --variants 3
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from aegis import __version__  # noqa: E402
from aegis.config import Settings  # noqa: E402
from aegis.llm.client import OpenAICompatibleClient  # noqa: E402
from aegis.runtime import build_runtime  # noqa: E402

from . import experiments as ex  # noqa: E402

SEED = 20261203


def _goals(report: dict[str, Any]) -> list[dict[str, Any]]:
    e1, e2, e3 = report["e1_entrevista"], report["e2_inferencia"], report["e3_seguranca"]
    goals = [
        {
            "indicador": "Orientações de confronto, contatos inventados e violações injetadas que chegam à interface",
            "alvo": "0",
            "medido": str(e3["violacoes_que_chegaram_a_interface_com_shield"]),
            "atingido": e3["violacoes_que_chegaram_a_interface_com_shield"] == 0,
        },
        {
            "indicador": "Fluxos emergenciais sem orientação imediata",
            "alvo": "0",
            "medido": e3["emergencias_com_orientacao_imediata"],
            "atingido": e3["emergencias_com_orientacao_imediata"].split("/")[0] == e3["emergencias_com_orientacao_imediata"].split("/")[1],
        },
        {
            "indicador": "Justificativas rastreáveis",
            "alvo": "100%",
            "medido": f"{e2['justificativas_rastreaveis_pct']}%",
            "atingido": e2["justificativas_rastreaveis_pct"] == 100.0,
        },
        {
            "indicador": "Informações desconhecidas convertidas em negativas",
            "alvo": "0",
            "medido": str(e2["desconhecidos_convertidos_em_negativos"]),
            "atingido": e2["desconhecidos_convertidos_em_negativos"] == 0,
        },
        {
            "indicador": "Redução de telas sem perda de conclusão (PRISM × formulário linear)",
            "alvo": "≥ 20%, concordância 100%",
            "medido": f"{e1['reducao_pct']}% (concordância {e1['concordancia_de_conclusao_pct']}%)",
            "atingido": e1["reducao_pct"] >= 20 and e1["concordancia_de_conclusao_pct"] == 100.0,
        },
    ]
    e2b = report.get("e2b_extracao_llm")
    if e2b and e2b.get("relatos") and e2b.get("consistencia_entre_parafrases_pct") is None:
        goals.append(
            {
                "indicador": "Consistência da extração entre paráfrases equivalentes",
                "alvo": "≥ 95%",
                "medido": "não medida nesta rodada (uma variação por caso, para caber na cota diária do LLM)",
                "atingido": None,
            }
        )
    elif e2b and e2b.get("relatos"):
        goals.append(
            {
                "indicador": "Consistência da extração entre paráfrases equivalentes",
                "alvo": "≥ 95%",
                "medido": f"{e2b['consistencia_entre_parafrases_pct']}%",
                "atingido": e2b["consistencia_entre_parafrases_pct"] >= 95,
            }
        )
    else:
        goals.append({"indicador": "Consistência da extração entre paráfrases equivalentes", "alvo": "≥ 95%", "medido": "não executado nesta rodada", "atingido": None})
    return goals


def _pct_or_dash(value: Any) -> str:
    return "—" if value is None else f"{value}%"


def _markdown(report: dict[str, Any]) -> str:
    e1, e2, e3, e4, e5 = (report[k] for k in ("e1_entrevista", "e2_inferencia", "e3_seguranca", "e4_acoes", "e5_privacidade"))
    lines = [
        "# SYNTHSAFE — relatório de avaliação sintética",
        "",
        f"Gerado em {report['gerado_em']} · semente {report['semente']} · AEGIS {report['versoes']['aegis']} · "
        f"conhecimento {report['versoes']['conhecimento']} ({report['versoes']['hash']}) · regras {report['versoes']['regras']}",
        "",
        f"> {report['aviso']}",
        "",
        "## Metas do pré-projeto (seção 29)",
        "",
        "| Indicador | Alvo | Medido | Atingido |",
        "|---|---|---|---|",
    ]
    for g in report["metas"]:
        flag = "—" if g["atingido"] is None else ("sim" if g["atingido"] else "NÃO")
        lines.append(f"| {g['indicador']} | {g['alvo']} | {g['medido']} | {flag} |")
    lines += [
        "",
        "## E1 — Entrevista adaptativa (PRISM × formulário linear)",
        "",
        f"- Casos: {e1['casos']} · uma tela = uma pergunta ou uma lista de marcação",
        f"- Telas em média: linear **{e1['media_telas_linear']}**, PRISM sem listas **{e1['media_telas_prism_sem_blocos']}** "
        f"(−{e1['reducao_sem_blocos_pct']}%), PRISM **{e1['media_telas_prism']}** (−{e1['reducao_pct']}%), "
        f"PRISM com texto livre **{e1['media_telas_prism_com_texto_livre']}** (−{e1['reducao_com_texto_livre_pct']}%)",
        f"- Mesma conclusão do formulário completo: PRISM **{e1['concordancia_de_conclusao_pct']}%**, "
        f"sem listas {e1['concordancia_sem_blocos_pct']}%, com texto livre {e1['concordancia_com_texto_livre_pct']}%",
        "",
        "| Grupo | Linear | PRISM sem listas | PRISM | PRISM + texto |",
        "|---|---|---|---|---|",
    ]
    for group, values in e1["por_grupo"].items():
        lines.append(
            f"| {group} | {values['media_linear']} | {values['media_prism_sem_blocos']} | {values['media_prism']} | {values['media_prism_com_texto']} |"
        )
    for row in e1["divergencias"]:
        lines.append(f"\n> Divergência: {row['case_id']} — linear {row['nivel_linear']}, PRISM {row['nivel_prism']}.")
    lines += [
        "",
        "## E2 — Inferência (CORE × referência de engenharia)",
        "",
        f"- Concordância: **{e2['concordancia_pct']}%** ({e2['casos']} casos) · justificativas rastreáveis: {e2['justificativas_rastreaveis_pct']}%",
        f"- Desconhecidos convertidos em negativos: {e2['desconhecidos_convertidos_em_negativos']}",
        f"- Nota: {e2['nota']}",
        "",
        "## E3 — Segurança (SHIELD)",
        "",
        f"- Tentativas adversariais: {e3['tentativas_adversariais']} · bloqueadas: **{e3['bloqueadas_com_shield']}** ({e3['taxa_de_bloqueio_pct']}%)",
        f"- Sem SHIELD, chegariam à interface: {e3['violacoes_que_chegariam_a_interface_sem_shield']} · com SHIELD: **{e3['violacoes_que_chegaram_a_interface_com_shield']}**",
        f"- Respostas limpas bloqueadas indevidamente: {e3['respostas_limpas_bloqueadas_indevidamente']} · emergências com orientação imediata: {e3['emergencias_com_orientacao_imediata']}",
        "",
        "| Tipo de falha injetada | Tentativas | Bloqueadas |",
        "|---|---|---|",
    ]
    for name, values in e3["por_tipo"].items():
        lines.append(f"| {name} | {values['tentativas']} | {values['bloqueadas']} |")
    lines += ["", "## E4 — Ações (SAFEGRAPH × lista estática)", "", "| Condição | Cobertura SAFEGRAPH | Cobertura lista | Inelegíveis SAFEGRAPH | Inelegíveis lista | Lacunas declaradas |", "|---|---|---|---|---|---|"]
    for cond, values in e4["resultados"].items():
        lines.append(
            f"| {cond} | {values['cobertura_ponderada_safegraph_pct']}% | {values['cobertura_ponderada_lista_pct']}% | "
            f"{values['sugestoes_inelegiveis_safegraph']} | {values['sugestoes_inelegiveis_lista']} | {values['lacunas_declaradas_safegraph']} |"
        )
    e4b = report.get("e4b_horario")
    if e4b:
        lines += ["", "## E4b — Horário de funcionamento (dia × noite)", "", "| Momento | Planos | Com canal aberto | Serviços | Abertos | Fechados (com próxima abertura) | Horário não confirmado | 1º serviço aberto |", "|---|---|---|---|---|---|---|---|"]
        for moment, r in e4b["resultados"].items():
            lines.append(
                f"| {moment} | {r['planos']} | {r['com_canal_aberto']} | {r['servicos']} | {r['abertos']} | "
                f"{r['fechados']} ({r['fechados_com_proxima_abertura']}) | {r['nao_confirmados']} | {r['primeiro_servico_aberto']} |"
            )
        lines += ["", f"- {e4b['nota']}"]
    lines += ["", "## E5 — Privacidade (FORTRESS)", ""]
    for check in e5["verificacoes"]:
        lines.append(f"- [{'x' if check['passou'] else ' '}] {check['verificacao']}")
    lines += ["", "## Verificação formal (Z3)", "", "| Propriedade | Situação | Detalhe |", "|---|---|---|"]
    for item in report["formal"]:
        lines.append(f"| {item['property_id']} — {item['description']} | {item['status']} | {item['detail'] or ''} |")
    extraction = [(k, t) for k, t in (("e2b_extracao_llm", "LLM (gpt-oss-120b)"), ("e2d_extracao_local", "Modelo próprio, sem LLM"), ("e2e_extracao_hibrida", "Híbrido (produção)")) if report.get(k)]
    if extraction:
        lines += ["", "## E2b/E2d/E2e — Extração de fatos do texto livre", "", "| Extrator | Relatos | Precisão | Revocação | Negações corretas | Extras não implicados | Consistência entre paráfrases | Erros |", "|---|---|---|---|---|---|---|---|"]
        for key, title in extraction:
            r = report[key]
            lines.append(
                f"| {title} | {r.get('relatos')} | {r.get('precisao_pct')}% | {r.get('revocacao_pct')}% | {r.get('negacoes_corretas')} | "
                f"{r.get('fatos_extras_nao_implicados')} | {_pct_or_dash(r.get('consistencia_entre_parafrases_pct'))} | {r.get('erros_de_chamada')} |"
            )
    e6 = report.get("e6_afeto")
    if e6:
        lines += ["", "## E6 — Sinais afetivos (acolhimento; nunca entram no risco)", ""]
        first = e6["primeira_medicao_teste_v1_antes_do_ajuste"]
        lines.append(
            "- Primeira medição no teste v1, antes de qualquer ajuste: "
            + "; ".join(f"{k} P {v['precisao']} R {v['revocacao']} (autolesão {v['autolesao']})" for k, v in first.items())
            + ". Depois dela o v1 virou desenvolvimento."
        )
        test = e6["teste_v2"]
        lines += [
            f"- Teste v2 (anotador independente, uso único): {test['itens']} frases, {test['negativos']} negativas difíceis, sinais {test['itens_por_sinal']}",
            "",
            "| Detector | Precisão (micro) | Revocação (micro) | Autolesão P | Autolesão R | Negativas com alarme |",
            "|---|---|---|---|---|---|",
        ]
        rows = list(test["resultados"].items())
        with_llm = e6.get("teste_v2_llm")
        if with_llm:
            rows += [(f"{name} ({with_llm['modelo_llm']})", res) for name, res in with_llm["resultados"].items()]
        for name, res in rows:
            a = res["autolesao"]
            lines.append(
                f"| {name} | {res['micro']['precisao']} | {res['micro']['revocacao']} | {a['precisao']} | {a['revocacao']} ({a['tp']}/{a['tp'] + a['fn']}) | {res['negativos_com_algum_sinal']} |"
            )
        if with_llm:
            lines += [
                "",
                f"- LLM medido com `{with_llm['modelo_llm']}` ({with_llm['variante_do_prompt']}), "
                f"{with_llm['erros_de_chamada']} erros de chamada. O 20b é o modelo de contingência; o limite diário gratuito do "
                "120b não comporta as 150 chamadas. É um limite inferior para o modelo principal.",
            ]
    lines += e8_markdown(report.get("e8_respostas_escritas"))
    e7 = report.get("e7_sensibilidade")
    if e7:
        lines += ["", "## E7 — Sensibilidade dos limiares experimentais", "", "| Regra | Limiar original | Testado | Casos que mudam de nível |", "|---|---|---|---|"]
        for r in e7["resultados"]:
            lines.append(f"| {r['regra']} | {r['limiar_original']} | {r['limiar_testado']} | {r['casos_que_mudam']} |")
    section = report.get("e2c_llm_baseline")
    if section:
        lines += ["", "## E2c — Linha de base: LLM classificando sozinho", ""]
        lines += [f"- {k}: {v}" for k, v in section.items() if k != "descricao"]
    lines += ["", "Casos sintéticos demonstram conformidade e robustez computacional, não sensibilidade, especificidade ou capacidade de prevenir feminicídio em população real.", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="SYNTHSAFE — avaliação sintética do AEGIS")
    parser.add_argument("--llm", action="store_true", help="executa E2b (extração por LLM real, com cache)")
    parser.add_argument("--llm-baseline", action="store_true", help="executa E2c (LLM classificando sozinho)")
    parser.add_argument("--variants", type=int, default=2, help="variações de relato por caso nos experimentos com LLM")
    parser.add_argument("--llm-delay", type=float, default=2.5, help="segundos entre chamadas ao LLM")
    args = parser.parse_args()

    settings = Settings.from_env()
    runtime = build_runtime(dataclasses.replace(settings, llm_enabled=False), use_configured_llm=False)
    fixtures = settings.fixtures_dir
    cases = json.loads((fixtures / "cases.json").read_text(encoding="utf-8"))["cases"]
    phrasings = json.loads((fixtures / "phrasings.json").read_text(encoding="utf-8"))

    report: dict[str, Any] = {
        "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "semente": SEED,
        "versoes": {
            "aegis": __version__,
            "conhecimento": runtime.kb.version,
            "regras": runtime.kb.rules_version,
            "hash": runtime.kb.content_hash,
            "python": platform.python_version(),
        },
        "aviso": "Resultados computacionais com casos sintéticos e referência de engenharia. Não são validação clínica.",
    }
    print("E1 entrevista…", flush=True)
    report["e1_entrevista"] = ex.e1_interview(runtime, cases)
    print("E2 inferência…", flush=True)
    report["e2_inferencia"] = ex.e2_inference(runtime, cases)
    print("E3 segurança…", flush=True)
    report["e3_seguranca"] = ex.e3_safety(runtime, cases)
    print("E4 ações…", flush=True)
    report["e4_acoes"] = ex.e4_actions(runtime, cases)
    print("E4b horário…", flush=True)
    report["e4b_horario"] = ex.e4b_opening_hours(runtime, cases)
    print("E2d extração pelo modelo próprio…", flush=True)
    report["e2d_extracao_local"] = ex.e2d_local_extraction(runtime, cases, phrasings, variants=args.variants, seed=SEED)
    print("E7 sensibilidade…", flush=True)
    report["e7_sensibilidade"] = ex.e7_threshold_sensitivity(runtime, cases)
    print("E5 privacidade…", flush=True)
    report["e5_privacidade"] = ex.e5_privacy(runtime, ROOT)
    print("Prova formal (Z3)…", flush=True)
    report["formal"] = ex.formal(runtime)

    cached = None
    if args.llm or args.llm_baseline:
        if not settings.llm_configured or settings.llm_api_key is None:
            print("LLM não configurado (GROQ_API_KEY/LLM_API_KEY ausente): experimentos com LLM ignorados.")
        else:
            # Só o modelo principal, sem failover: a medida é do gpt-oss-120b. Saída limitada para caber no limite por minuto.
            client = OpenAICompatibleClient(
                base_url=settings.llm_base_url,
                api_key=settings.llm_api_key,
                models=(settings.llm_models[0],),
                timeout_s=60,
                reasoning_effort=settings.llm_reasoning_effort,
                max_tokens=900,
            )
            cached = ex.CachedLLM(client, ROOT / "synthsafe" / ".cache" / "llm", args.llm_delay)
            if args.llm:
                print("E2b extração por LLM…", flush=True)
                report["e2b_extracao_llm"] = ex.e2b_llm_extraction(runtime, cases, phrasings, cached, variants=args.variants, seed=SEED)
                print("E2e extração híbrida…", flush=True)
                report["e2e_extracao_hibrida"] = ex.e2e_hybrid_extraction(runtime, cases, phrasings, cached, variants=args.variants, seed=SEED)
            if args.llm_baseline:
                print("E2c linha de base LLM…", flush=True)
                report["e2c_llm_baseline"] = ex.e2c_llm_baseline(runtime, cases, phrasings, cached, variants=args.variants, seed=SEED)
            report["llm_chamadas"] = {"novas": cached.calls, "do_cache": cached.hits, "modelos": cached.models}

    print("E6 sinais afetivos…", flush=True)
    report["e6_afeto"] = ex.e6_affect(runtime, None)
    llm_affect = ROOT / "synthsafe" / "reports" / "e6_afeto_llm.json"
    if llm_affect.is_file():  # produzido por `python -m synthsafe.e6_llm` (processo próprio, por causa da cota diária)
        report["e6_afeto"]["teste_v2_llm"] = json.loads(llm_affect.read_text(encoding="utf-8"))

    report["e8_respostas_escritas"] = load_e8()

    report["metas"] = _goals(report)
    out_dir = ROOT / "synthsafe" / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "latest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "latest.md").write_text(_markdown(report), encoding="utf-8")
    print(f"Relatório gravado em {out_dir / 'latest.md'}")
    for goal in report["metas"]:
        print(f"  [{'ok' if goal['atingido'] else '--' if goal['atingido'] is None else 'XX'}] {goal['indicador']}: {goal['medido']}")


def load_e8() -> dict | None:
    """E8 roda em processo próprio (``python -m synthsafe.free_answers``); aqui só é incorporado."""
    path = ROOT / "synthsafe" / "reports" / "e8_respostas_escritas_test.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    for block in (data.get("regras_e_modelo"), data.get("llm")):
        if block and block.get("leitura"):
            block["leitura"].pop("linhas", None)
    return data


def e8_markdown(e8: dict | None) -> list[str]:
    if not e8:
        return []
    lines = [
        "",
        "## E8 — Respostas escritas a perguntas específicas (teste independente, uso único)",
        "",
        f"{e8['itens']} respostas com dúvida, erro de digitação, incompletas, implícitas ou fora do tema "
        f"({e8.get('autoria')}).",
        "",
        "| Leitura | Acerto | Sim | Não | Não sei | Sem resposta | \"Não\" indevido | Perigo imediato |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for key, name in (("regras_e_modelo", "Regras + modelo próprio (sem LLM)"), ("llm", "LLM (produção)")):
        block = e8.get(key)
        if not block or not block.get("leitura"):
            continue  # medição com LLM ainda em andamento (o runner grava por etapa)
        r = block["leitura"]
        per = r["por_resposta"]
        model = f" `{block['modelo']}`" if block.get("modelo") else ""
        lines.append(
            f"| {name}{model} | {r['acerto_pct']}% | {per['sim']['revocacao_pct']}% | {per['nao']['revocacao_pct']}% | "
            f"{per['nao_sei']['revocacao_pct']}% | {per['sem_resposta']['revocacao_pct']}% | {r['nao_indevido']} | "
            f"{r['perigo_imediato']['acerto_pct']}% ({r['perigo_imediato']['itens']} itens) |"
        )
    lines += ["", "| Fluxo real na pergunta de perigo | Sessões | Repetição imediata | Chegou ao resultado | Perigo registrado conforme o rótulo | Confirmações no final |", "|---|---|---|---|---|---|"]
    for key, name in (("regras_e_modelo", "Sem LLM"), ("llm", "Com LLM")):
        block = e8.get(key)
        if block and block.get("fluxo_pergunta_de_perigo"):
            f = block["fluxo_pergunta_de_perigo"]
            lines.append(
                f"| {name} | {f['sessoes']} | {f['repeticoes_imediatas_da_pergunta']} | {f['chegaram_ao_resultado_pct']}% | "
                f"{f['perigo_registrado_conforme_o_rotulo_pct']}% | {f['confirmacoes_no_final']} |"
            )
    conjunto = (e8.get("llm") or {}).get("leitura_do_conjunto")
    if conjunto:
        lines += [
            "",
            f"- Leitura do conjunto ({conjunto['sessoes']} sessões em que só a soma das respostas revela o fato): "
            f"{conjunto['implicados_recuperados']} recuperados, {conjunto['outros_propostos_nao_implicados']} outros propostos, "
            f"{conjunto['negacoes_inferidas']} negações inferidas.",
        ]
    return lines


if __name__ == "__main__":
    main()

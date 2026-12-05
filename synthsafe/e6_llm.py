"""E6 com LLM — sinais afetivos do LLM no conjunto de teste v2 (uso único).

Roda em processo próprio porque o plano gratuito do Groq limita tokens por dia (200 mil por modelo):
as respostas ficam em cache e a execução espera a cota voltar. O resultado vai para
synthsafe/reports/e6_afeto_llm.json, que o `synthsafe.run` incorpora ao relatório.

Para caber na cota, usa o prompt de produção no cenário em que os fatos do FONAR já foram respondidos
(lista mínima de conceitos): as instruções e exemplos de afeto são idênticos aos da primeira mensagem.

Uso (na raiz):  .venv/Scripts/python -m synthsafe.e6_llm --model openai/gpt-oss-20b
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from aegis.affect.analyzer import AffectAnalyzer  # noqa: E402
from aegis.config import Settings  # noqa: E402
from aegis.llm.client import OpenAICompatibleClient  # noqa: E402
from aegis.prism.extraction import FactExtractor  # noqa: E402
from aegis.runtime import build_runtime  # noqa: E402

from .affect_eval import TEST_SET, evaluate, load_items  # noqa: E402
from .experiments import CachedLLM  # noqa: E402

OUT = ROOT / "synthsafe" / "reports" / "e6_afeto_llm.json"


def main() -> None:
    parser = argparse.ArgumentParser(description="E6 com LLM (sinais afetivos, teste v2)")
    parser.add_argument("--model", default="openai/gpt-oss-20b")
    parser.add_argument("--delay", type=float, default=12.0, help="segundos entre chamadas novas")
    args = parser.parse_args()

    settings = Settings.from_env()
    if not settings.llm_api_key:
        raise SystemExit("LLM não configurado (GROQ_API_KEY ausente).")
    runtime = build_runtime(dataclasses.replace(settings, llm_enabled=False), use_configured_llm=False)
    client = OpenAICompatibleClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        models=(args.model,),
        timeout_s=60,
        reasoning_effort=settings.llm_reasoning_effort,
        max_tokens=700,
    )
    cached = CachedLLM(client, ROOT / "synthsafe" / ".cache" / "llm", args.delay)
    extractor = FactExtractor(runtime.kb, cached, None, mode="llm")
    exclude = list(runtime.kb.concepts)  # fatos já respondidos: sobra só "perigo imediato" na lista
    errors = 0
    memo: dict[str, tuple[str, ...]] = {}
    total = len(load_items(TEST_SET))

    def llm_signals(text: str) -> tuple[str, ...]:
        nonlocal errors
        if text not in memo:
            outcome = extractor.extract(text, exclude=exclude)
            errors += int(outcome.error is not None)
            memo[text] = outcome.affect_signals
            print(f"  [{len(memo)}/{total}] {outcome.model or outcome.error}", flush=True)
        return memo[text]

    local = AffectAnalyzer(runtime.affect.model)
    report = evaluate(
        TEST_SET,
        {"llm": llm_signals, "producao_lexico_modelo_llm": lambda text: set(local.analyze(text).signals) | set(llm_signals(text))},
    )
    report.update(
        {
            "modelo_llm": args.model,
            "variante_do_prompt": "produção, com lista mínima de conceitos (fatos já respondidos)",
            "erros_de_chamada": errors,
            "chamadas_novas": cached.calls,
            "do_cache": cached.hits,
            "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        }
    )
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    llm = report["resultados"]["llm"]
    print(f"gravado em {OUT} · LLM micro={llm['micro']} autolesao={llm['autolesao']} · erros={errors}")


if __name__ == "__main__":
    main()

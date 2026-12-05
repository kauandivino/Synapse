"""Gera frases sintéticas de treino com o LLM aberto (gpt-oss via Groq).

Saída: synthsafe/fixtures/training/generated.jsonl — uma frase por linha com rótulos.
Nenhum relato real é usado. As frases passam por anonimização e deduplicação.

Uso (na raiz):  .venv/Scripts/python -m synthsafe.ml.generate_data --delay 9
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from aegis.config import Settings  # noqa: E402
from aegis.fortress.privacy import scrub  # noqa: E402
from aegis.knowledge.loader import load_knowledge  # noqa: E402
from aegis.llm.client import OpenAICompatibleClient  # noqa: E402
from aegis.textutil import normalize  # noqa: E402

OUT = ROOT / "synthsafe" / "fixtures" / "training" / "generated.jsonl"

FACT_PROMPT = """Gere {n} frases curtas e diferentes entre si, em português do Brasil, escritas em primeira pessoa por uma mulher em situação de violência doméstica.
Cada frase deve {polaridade}: "{definicao}".
Regras: varie vocabulário, tempo verbal e registro (formal, informal, gírias, erros leves de digitação); algumas frases devem falar da situação de forma indireta; não use nomes próprios, endereços, telefones nem datas exatas; cada frase traz UMA informação principal; não repita frases.
Responda somente JSON: {{"frases": ["...", "..."]}}"""

POLARITY = {
    "confirmed": "AFIRMAR que isto aconteceu ou acontece",
    "denied": "NEGAR explicitamente que isto tenha acontecido (ex.: 'ele nunca...', 'isso não...')",
}

AFFECT_PROMPT = """Gere {n} frases curtas e diferentes entre si, em português do Brasil, escritas em primeira pessoa por uma mulher em situação de violência doméstica, que expressem principalmente: {descricao}.
Regras: varie vocabulário e registro (formal, informal, erros leves de digitação); as frases podem citar o contexto de forma geral, sem detalhar agressões; não use nomes próprios, endereços, telefones nem datas; não repita frases.
Responda somente JSON: {{"frases": ["...", "..."]}}"""

AFFECTS = {
    "medo": "medo intenso da pessoa que agride ou de que algo grave aconteça",
    "angustia": "angústia, sobrecarga, sensação de não aguentar mais, choro, cansaço extremo (sem pensar em se machucar)",
    "desesperanca": "desesperança, sensação de que nada vai mudar, de que não há saída (sem pensar em se machucar)",
    "autolesao": "pensamentos de se machucar, de tirar a própria vida, de sumir ou de não querer mais viver (ideação suicida da própria mulher)",
    "culpa": "culpa ou autoacusação pela violência sofrida (achar que provocou, que mereceu, que a culpa é dela)",
    "ambivalencia": "ambivalência: amor pelo parceiro, esperança de que ele mude, dúvida ou medo de denunciar ou de se separar",
    "neutro": "informações práticas do dia a dia, sem emoção forte (rotina, trabalho, filhos, horários), sem relatar violência",
}

DENIED_CONCEPT_TIERS = {"critico", "letalidade", "violencia", "agravante"}

# Segunda geração: facetas por sinal, para cobrir formas indiretas (e não só as frases óbvias),
# e negativos difíceis que se parecem com os sinais mas não são o estado de quem escreve.
AFFECT_FACET_PROMPT = """Gere {n} frases curtas e diferentes entre si, em português do Brasil, escritas em primeira pessoa por uma mulher em situação de violência doméstica, com este conteúdo: {descricao}.
Regras: varie muito o vocabulário, a estrutura e o registro (formal, informal, estilo WhatsApp, sem acentos, abreviações como vc, pq, tb, n); use formas diretas e indiretas; algumas frases podem juntar um fato do dia a dia com o sentimento; não use nomes próprios, endereços, telefones nem datas; não repita frases.
Responda somente JSON: {{"frases": ["...", "..."]}}"""

AFFECT_FACETS: dict[str, dict[str, str]] = {
    "autolesao": {
        "passivo": "desejo passivo de morrer ou de não existir (querer dormir e não acordar, desejar não ter nascido)",
        "ativo": "pensamentos de tirar a própria vida",
        "meio": "pensar em um meio para tirar a própria vida, de forma breve e sem nenhum detalhe ou instrução",
        "autoagressao": "machucar a si mesma de propósito quando está muito mal, sem descrições gráficas",
        "peso": "sentir-se um peso, achar que ninguém sentiria falta dela ou que os outros ficariam melhor sem ela",
        "sem_motivo": "não ver motivo ou sentido para continuar vivendo, ou falar como quem se despede",
    },
    "medo": {
        "agressor": "medo do que a pessoa que agride pode fazer",
        "corpo": "sinais do medo no corpo (tremer, congelar, coração disparado, se assustar com qualquer barulho)",
        "filhos": "medo pelos filhos ou pela família",
        "vigilancia": "viver em alerta, com medo antecipado (de ele descobrir, de sair na rua, de voltar para casa)",
    },
    "culpa": {
        "provocou": "achar que ela mesma provocou a agressão",
        "mereceu": "achar que mereceu o que aconteceu",
        "contrafactual": "pensar que, se não tivesse feito certa coisa, nada teria acontecido",
        "inadequada": "sentir-se uma esposa, mãe ou mulher ruim, achar que estraga tudo",
    },
    "ambivalencia": {
        "afeto": "ainda amar o parceiro ou sentir falta dele",
        "mudanca": "esperança de que ele mude ou acreditar nas promessas dele",
        "familia": "querer manter a família unida, achar que os filhos precisam do pai",
        "duvida": "dúvida ou medo de se arrepender de denunciar ou de se separar",
        "minimizacao": "minimizar o comportamento dele (ele não é má pessoa, só fica nervoso, só quando bebe)",
    },
    "angustia": {
        "corpo": "sofrimento no corpo: não conseguir dormir, não conseguir comer, cansaço extremo (sem pensar em se machucar)",
        "sobrecarga": "sobrecarga, estar no limite, não dar conta (sem pensar em se machucar)",
        "choro": "chorar muito, crises de choro (sem pensar em se machucar)",
        "mente": "sensação de enlouquecer, cabeça que não para, sufoco (sem pensar em se machucar)",
    },
    "desesperanca": {
        "nada_muda": "achar que nada vai mudar ou que isso nunca vai acabar (sem pensar em se machucar)",
        "sem_ajuda": "achar que ninguém pode ajudar ou que já tentou de tudo (sem pensar em se machucar)",
        "sem_saida": "não ver saída, ter perdido a esperança ou ter desistido (sem pensar em se machucar)",
    },
    "neutro": {
        "ameaca_agressor": "ameaças que o agressor fez contra ela (por exemplo, disse que vai matá-la), contadas de forma factual, sem ela dizer o que sente",
        "suicidio_agressor": "o AGRESSOR (não ela) ameaçou ou tentou se matar, contado de forma factual",
        "idiomas": "expressões do dia a dia com 'morrer' ou 'morta' que não indicam desejo de morrer (morri de rir, morta de fome, morri de vergonha)",
        "sair": "planos práticos de sair de casa ou ir para outro lugar (ir para a casa da mãe, sumir daqui por uns dias)",
        "fatos": "descrições factuais e curtas do que ele fez, sem ela expressar emoção",
        "perguntas": "perguntas práticas sobre medida protetiva, delegacia, direitos, pensão ou guarda",
    },
}



def _load_existing() -> set[str]:
    if not OUT.is_file():
        return set()
    return {json.loads(line)["task_key"] for line in OUT.read_text(encoding="utf-8").splitlines() if line.strip()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=float, default=9.0)
    parser.add_argument("--per-call", type=int, default=25)
    parser.add_argument("--model", default="openai/gpt-oss-120b")
    args = parser.parse_args()

    settings = Settings.from_env()
    kb = load_knowledge(settings.knowledge_dir)
    llm = OpenAICompatibleClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key or "",
        models=(args.model, "openai/gpt-oss-20b"),
        timeout_s=40,
        reasoning_effort="low",
        max_tokens=2500,
    )

    tasks: list[tuple[str, str, str, str]] = []  # (task_key, kind, label, prompt)
    for concept in kb.concepts.values():
        if not concept.extractable:
            continue
        for polarity in ("confirmed", "denied"):
            if polarity == "denied" and concept.tier.value not in DENIED_CONCEPT_TIERS:
                continue
            prompt = FACT_PROMPT.format(n=args.per_call, polaridade=POLARITY[polarity], definicao=concept.extraction_hint)
            tasks.append((f"fato:{concept.id}:{polarity}", "fato", f"{concept.id}:{polarity}", prompt))
    small_classes = {"autolesao", "culpa", "ambivalencia", "desesperanca"}
    for label, description in AFFECTS.items():
        for part in range(1, (5 if label in small_classes else 3)):
            prompt = AFFECT_PROMPT.format(n=30, descricao=description)
            if part > 2:  # variações extras para classes pequenas
                prompt += f"\nVariação {part}: use situações e palavras diferentes das mais óbvias."
            tasks.append((f"afeto:{label}:{part}", "afeto", label, prompt))
    for label, facets in AFFECT_FACETS.items():
        for facet, description in facets.items():
            prompt = AFFECT_FACET_PROMPT.format(n=args.per_call, descricao=description)
            tasks.append((f"afeto2:{label}:{facet}", "afeto", label, prompt))

    done = _load_existing()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pending = [t for t in tasks if t[0] not in done]
    print(f"tarefas: {len(tasks)} · pendentes: {len(pending)}", flush=True)
    seen: set[str] = set()
    if OUT.is_file():
        seen = {normalize(json.loads(l)["text"]) for l in OUT.read_text(encoding="utf-8").splitlines() if l.strip()}

    with OUT.open("a", encoding="utf-8") as handle:
        for index, (task_key, kind, label, prompt) in enumerate(pending, 1):
            time.sleep(args.delay)
            try:
                result = llm.complete_json("Você gera dados sintéticos para pesquisa em segurança. Responda só JSON.", prompt)
            except Exception as exc:  # noqa: BLE001
                print(f"[{index}/{len(pending)}] {task_key}: falhou ({exc})", flush=True)
                continue
            phrases = result.data.get("frases", [])
            kept = 0
            for phrase in phrases if isinstance(phrases, list) else []:
                if not isinstance(phrase, str):
                    continue
                text = scrub(phrase.strip()).text
                key = normalize(text)
                if len(key) < 8 or len(text) > 220 or key in seen or any(ch.isdigit() for ch in text):
                    continue
                seen.add(key)
                kept += 1
                record = {
                    "task_key": task_key,
                    "kind": kind,
                    "label": label,
                    "text": text,
                    "model": result.model,
                    "prompt_sha": hashlib.sha256(prompt.encode()).hexdigest()[:12],
                }
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            print(f"[{index}/{len(pending)}] {task_key}: {kept} frases ({result.model})", flush=True)


if __name__ == "__main__":
    main()

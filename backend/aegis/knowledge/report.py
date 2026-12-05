"""Gera o mapa FONAR → conceito → regra → fonte para revisão especializada (requisito R02).

Uso (na raiz):  .venv/Scripts/python -m aegis.knowledge.report > docs/mapa_fonar_regras.md
"""

from __future__ import annotations

import sys
from typing import Any

from ..config import get_settings
from .base import KnowledgeBase
from .loader import load_knowledge


def _condition(raw: Any) -> str:
    if isinstance(raw, str):
        return f"[todos os conceitos '{raw[1:]}']" if raw.startswith("@") else f"`{raw}`"
    if "all" in raw:
        return "(" + " E ".join(_condition(c) for c in raw["all"]) + ")"
    if "any" in raw:
        items = raw["any"]
        if len(items) == 1 and isinstance(items[0], str) and items[0].startswith("@"):
            return f"qualquer conceito '{items[0][1:]}'"
        return "(" + " OU ".join(_condition(c) for c in items) + ")"
    of = raw["of"]
    target = f"conceitos '{of[0][1:]}'" if len(of) == 1 and isinstance(of[0], str) and of[0].startswith("@") else ", ".join(_condition(c) for c in of)
    return f"pelo menos {raw['at_least']} de {target}"


def render(kb: KnowledgeBase) -> str:
    rules_by_concept: dict[str, list[str]] = {}
    for rule in kb.rules:
        for cid in rule.atoms:
            rules_by_concept.setdefault(cid, []).append(rule.id)

    out = [
        "# Mapa FONAR → conceito → regra → fonte",
        "",
        f"Base {kb.version} · regras {kb.rules_version} · hash `{kb.content_hash}` · status: **{kb.manifest.status}**",
        "",
        "> Documento gerado automaticamente a partir de `knowledge/`. A correspondência entre o FONAR e os quatro níveis do "
        "PROTEGE é **hipótese experimental**: deve ser revisada por especialista antes de qualquer uso real. Não há pesos "
        "numéricos; as regras são qualitativas e monotônicas.",
        "",
        "## 1. Quatro níveis (PROTEGE) e hipótese de correspondência com o Guia FONAR",
        "",
        "| Nível | Interpretação (PROTEGE) | Categorias de resposta obrigatórias | Hipótese FONAR |",
        "|---|---|---|---|",
    ]
    for spec in kb.levels.values():
        out.append(
            f"| {spec.level} · {spec.name} | {spec.interpretation} | {', '.join(spec.mandatory_categories)} | {spec.fonar_mapping_hypothesis} |"
        )

    out += ["", "## 2. Itens do FONAR e conceitos", "", "| Item do FONAR | Conceito | Tier | Regras | Fontes |", "|---|---|---|---|---|"]
    for concept in sorted(kb.concepts.values(), key=lambda c: kb.questions_by_concept[c.id].fonar_order):
        ref = concept.fonar_ref or "_complementar (não FONAR)_"
        out.append(
            f"| {ref} | {concept.label_simple} (`{concept.id}`) | {concept.tier.value} | "
            f"{', '.join(sorted(rules_by_concept.get(concept.id, []))) or '—'} | {', '.join(concept.source_ids)} |"
        )

    out += ["", "## 3. Regras experimentais", ""]
    for rule in kb.rules:
        r = rule.rule
        out += [
            f"### {r.id} — {r.title} (nível {r.level})",
            "",
            f"- **Condição:** {_condition(r.condition)}",
            f"- **Explicação à usuária:** {r.explanation}",
            f"- **Justificativa técnica:** {r.rationale}",
            f"- **Fontes:** {', '.join(r.source_ids)}",
            f"- **Status:** {r.review_status}",
            "- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:",
            "",
        ]

    out += ["## 4. Axiomas (consistência lógica)", "", "| Axioma | Se | Então | Nota |", "|---|---|---|---|"]
    for ax in kb.axioms:
        out.append(f"| {ax.id} | `{ax.if_concept}` = {ax.if_status.value} | `{ax.then_concept}` = {ax.then_status.value} | {ax.note or ''} |")

    out += ["", "## 5. Fontes", "", "| Fonte | Verificação | Nota |", "|---|---|---|"]
    for source in kb.sources.values():
        title = f"[{source.title}]({source.url})" if source.url else source.title
        out.append(f"| {source.id} — {title} | {source.verification} | {source.verification_note or ''} |")

    out += ["", "## 6. Exclusões deliberadas", ""]
    out += [f"- **{e.item}:** {e.reason}" for e in kb.manifest.deliberate_exclusions]
    out.append("")
    return "\n".join(out)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    print(render(load_knowledge(get_settings().knowledge_dir)))


if __name__ == "__main__":
    main()

"""Gera a matriz de variáveis do PANORAMA em Markdown a partir da base de conhecimento.

Uso (na pasta backend): ``python -m aegis.panorama.docs > ../docs/panorama_variaveis.md``

A base de conhecimento é a fonte única: este documento nunca é editado à mão.
"""

from __future__ import annotations

from typing import Any

from ..config import get_settings
from ..contracts.common import FactStatus
from ..knowledge.base import KnowledgeBase
from ..knowledge.loader import load_knowledge

_ROLES = {"N": "nível", "E": "enquadramento legal", "P": "plano", "C": "compreensão e tom"}
_KIND = {"single": "escolha única", "multi": "lista (marcar o que aconteceu)", "fact": "fator do FONAR (sim/não/não sei)"}


def _cond(raw: Any) -> str:
    if isinstance(raw, str):
        return f"`{raw}`"
    if isinstance(raw, dict):
        if "all" in raw:
            return "(" + " E ".join(_cond(x) for x in raw["all"]) + ")"
        if "any" in raw:
            return "(" + " OU ".join(_cond(x) for x in raw["any"]) + ")"
        if "at_least" in raw:
            return f"(pelo menos {raw['at_least']} de: " + ", ".join(_cond(x) for x in raw["of"]) + ")"
    return str(raw)


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render(kb: KnowledgeBase) -> str:
    panorama = kb.panorama
    lines: list[str] = [
        "# PANORAMA — matriz de variáveis de contexto",
        "",
        "> Gerado de `knowledge/context.json`, `patterns.json`, `legal.json`, `rules.json` e `axioms.json` por",
        "> `python -m aegis.panorama.docs`. Não edite à mão.",
        "",
        f"Versão do contexto: {panorama.spec.context_version} · base {kb.version} · hash `{kb.content_hash}`.",
        "",
        "A triagem dá o primeiro parecer, rápido e discreto (FONAR + vínculo). Na análise completa, ela pode contar mais em oito",
        "eixos. Cada variável declara **papéis**: **N** pode mudar o nível (só por regra com fonte), **E** muda o enquadramento",
        "legal, **P** muda o plano e **C** muda a explicação e o tom. Itens não marcados nunca viram \"não\".",
        "",
        f"Total: {len(panorama.variables)} variáveis em {len(panorama.axes)} eixos, {len(panorama.atoms)} átomos de contexto,",
        f"{len(panorama.variable_of_concept)} fatores do FONAR também respondíveis no aprofundamento,",
        f"{len(panorama.patterns)} conexões, {len(panorama.frames)} enquadramentos legais e {len(panorama.forms)} formas de violência.",
        "",
    ]

    for axis in panorama.axes.values():
        lines += [f"## {axis.kicker} — {axis.title}", "", axis.intro, ""]
        if axis.content_warning:
            lines += [f"Aviso de conteúdo: {axis.content_warning}", ""]
        lines += ["| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |", "|---|---|---|---|---|---|---|"]
        for var in panorama.axis_variables(axis.id):
            if var.kind == "fact":
                options = f"fator `{var.concept_id}`"
            else:
                options = "; ".join(
                    f"{o.label}{' → `' + o.concept_id + '`' if o.concept_id else ''}{' (recusa)' if o.refusal else ''}" for o in var.options
                )
                if var.none_label:
                    options += f"; {var.none_label}"
            roles = ", ".join(_ROLES[r] for r in var.roles)
            show = _cond(var.show_if) if var.show_if is not None else "sempre"
            flags = " (sensível)" if var.sensitive else ""
            flags += " (também na triagem)" if var.triage else ""
            lines.append(
                f"| `{var.id}`{flags} | {_cell(var.question)} | {_KIND[var.kind]} | {roles} | {_cell(options)} | {show} | "
                f"{', '.join(var.source_ids)} |"
            )
        if axis.people:
            kinds = ", ".join(k.label for k in panorama.person_kinds.values())
            roles = ", ".join(r.label for r in panorama.person_roles.values())
            lines += ["", f"Mapa de pessoas (ecomapa, até {panorama.spec.max_people}): tipos — {kinds}; papéis — {roles}. Sem nomes."]
        lines.append("")

    lines += ["## Átomos de contexto declarados", "", "| Átomo | Rótulo | Deriva de | Valores |", "|---|---|---|---|"]
    for atom in panorama.spec.atoms:
        origin = f"`{atom.variable}`" if atom.variable else "mapa de pessoas"
        values = ", ".join(atom.values) if atom.values else ", ".join(atom.people.roles if atom.people else [])
        lines.append(f"| `{atom.id}` | {_cell(atom.label)} | {origin} | {values} |")
    lines.append("")

    scoped = [r for r in kb.rules if r.scope]
    lines += ["## Regras de contexto (podem mudar o nível)", ""]
    for rule in scoped:
        lines += [
            f"- **{rule.id}** (nível {rule.level}) — {rule.rule.title}. Condição: {_cond(rule.rule.condition)}.",
            f"  Fontes: {', '.join(rule.rule.source_ids)}. Status: {rule.rule.review_status}.",
        ]
    lines += [
        "",
        "Contexto não informado conta como falso nas regras (a regra *espera* o contexto); o painel mostra essas regras como",
        "\"dependem de detalhes que você ainda não contou\". Provado com Z3: P9 (contexto só acrescenta) e P10 (sem fator de",
        "risco, o contexto sozinho nunca eleva o nível).",
        "",
        "## Axiomas de contexto",
        "",
        "| Axioma | Se | Então | Nota |",
        "|---|---|---|---|",
    ]
    for ax in kb.axioms:
        if ax.if_concept in panorama.atoms:
            then = "confirmado" if ax.then_status == FactStatus.CONFIRMED else "negado (não se aplica)"
            lines.append(f"| {ax.id} | `{ax.if_concept}` {ax.if_status.value} | `{ax.then_concept}` {then} | {_cell(ax.note or '')} |")
    lines.append("")

    lines += ["## Formas de violência (Lei Maria da Penha, art. 7º)", "", "| Forma | Base legal | Comportamentos que a caracterizam |", "|---|---|---|"]
    for form in panorama.forms.values():
        behaviors = [kb.label(k) for k, forms in panorama.behavior_forms.items() if form.id in forms]
        lines.append(f"| {form.title} | {form.law_ref} | {_cell('; '.join(behaviors))} |")
    lines.append("")

    lines += ["## Conexões entre eixos", "", "| Conexão | Mínimo | Membros | Requer | Fontes |", "|---|---|---|---|---|"]
    for pattern in panorama.patterns.values():
        members = ", ".join(f"`{m.id}`" + (" (ausente)" if m.status == "denied" else "") for m in pattern.members)
        requires = ", ".join(f"`{m.id}`" for m in pattern.requires) or "—"
        lines.append(f"| {pattern.title} | {pattern.min} | {members} | {requires} | {', '.join(pattern.source_ids)} |")
    lines.append("")

    lines += ["## Enquadramento legal", "", "| Enquadramento | Vale quando | Direitos (referência) |", "|---|---|---|"]
    for compiled in panorama.frames:
        frame = compiled.frame
        rights = "; ".join(f"{r.right.ref}" + (f" se {_cond(r.right.when)}" if r.right.when is not None else "") for r in compiled.rights)
        world = " (mundo aberto: \"pode valer\" se desconhecido)" if frame.open_world else ""
        lines.append(f"| {frame.title} ({frame.law}) | {_cond(frame.applies)}{world} | {_cell(rights)} |")
    lines.append("")

    lines += ["## Exclusões deliberadas", ""]
    lines += [f"- **{e.item}** — {e.reason}" for e in kb.manifest.deliberate_exclusions]
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    print(render(load_knowledge(get_settings().knowledge_dir)))

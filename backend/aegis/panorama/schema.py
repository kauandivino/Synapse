"""Esquema público do aprofundamento (perguntas, opções e papéis do mapa de pessoas).

Estático e verificado na carga da base (léxico do SHIELD): a interface busca uma vez ao abrir a
análise completa. Nada da sessão entra aqui.
"""

from __future__ import annotations

from typing import Any

from ..knowledge.base import KnowledgeBase


def panorama_schema(kb: KnowledgeBase) -> dict[str, Any]:
    panorama = kb.panorama
    variables = []
    for variable in panorama.variables.values():
        if variable.kind == "fact":
            question = kb.questions_by_concept[variable.concept_id or ""]
            options = [{"id": o.id, "label": o.label, "refusal": o.id == "prefiro_nao", "concept_id": None} for o in question.options]
        else:
            options = [{"id": o.id, "label": o.label, "refusal": o.refusal, "concept_id": o.concept_id} for o in variable.options]
        variables.append(
            {
                "id": variable.id,
                "axis": variable.axis,
                "kind": variable.kind,
                "question": variable.question,
                "label": variable.label,
                "help": variable.help,
                "none_label": variable.none_label,
                "sensitive": variable.sensitive,
                "max_selected": variable.max_selected,
                "concept_id": variable.concept_id,
                "options": options,
            }
        )
    return {
        "version": panorama.spec.context_version,
        "knowledge_hash": kb.content_hash,
        "axes": [axis.model_dump() for axis in panorama.axes.values()],
        "variables": variables,
        "person_kinds": [k.model_dump() for k in panorama.person_kinds.values()],
        "person_roles": [r.model_dump() for r in panorama.person_roles.values()],
        "max_people": panorama.spec.max_people,
    }

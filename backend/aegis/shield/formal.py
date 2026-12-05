"""SHIELD — verificação formal da base de regras com Z3 (pré-projeto, eixo 05).

Cada conceito de risco recebe duas variáveis booleanas: ``T_c`` (certamente
confirmado) e ``P_c`` (possivelmente confirmado: confirmado ou desconhecido), com
``T_c → P_c``. Isso codifica exatamente a lógica de três valores de Kleene:
regra verdadeira ⇔ def(cond); regra não falsa ⇔ poss(cond).

As propriedades são provadas para **todas** as 3^n valorações (n = conceitos de
risco), mostrando que a negação de cada propriedade é insatisfatível.

Átomos de contexto (PANORAMA) têm dois valores na decisão (``T_c = P_c``): verdadeiro
só quando ela informou. P9 e P10 garantem que o contexto só acrescenta e nunca eleva
o nível sozinho.

Verificação formal demonstra propriedades especificadas — não validade clínica.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from ..contracts.common import RISK_TIERS, Tier
from ..core.logic import AllOf, AnyOf, AtLeast, Atom, Cond
from ..knowledge.base import KnowledgeBase

PROPERTIES: dict[str, str] = {
    "P1_intervalo_ordenado": "Para qualquer combinação de respostas, mínimo ≤ máximo.",
    "P2_perigo_imediato_nivel_4": "Perigo imediato confirmado ⇒ nível mínimo 4.",
    "P3_letalidade_minimo_3": "Qualquer fator de letalidade confirmado ⇒ nível mínimo ≥ 3.",
    "P4_nivel_1_sem_fator_de_risco": "Nível mínimo 1 ⇒ nenhum fator de risco confirmado.",
    "P5_monotonicidade": "Confirmar mais fatores (ou desconhecer menos negações) nunca reduz o mínimo nem o máximo.",
    "P6_resposta_estreita_intervalo": "Responder uma pergunta (desconhecido → sim/não) nunca alarga o intervalo.",
    "P7_informacao_completa_conclui": "Sem lacunas (nenhum desconhecido), mínimo = máximo: a avaliação conclui.",
    "P8_exatamente_quatro_niveis": "Mínimo e máximo sempre pertencem a {1, 2, 3, 4}.",
    "P9_contexto_so_acrescenta": "Com as mesmas respostas de risco, informar mais contexto nunca reduz o mínimo nem o máximo.",
    "P10_contexto_sozinho_nao_eleva": "Sem nenhum fator de risco possível, o nível é 1 para qualquer contexto informado.",
}


@dataclass(frozen=True)
class FormalResult:
    property_id: str
    description: str
    status: str  # "provado" | "contraexemplo" | "nao_executado"
    detail: str | None
    elapsed_ms: int

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def verify_rulebase(kb: KnowledgeBase) -> list[FormalResult]:
    try:
        import z3
    except ImportError:
        return [FormalResult(pid, desc, "nao_executado", "z3-solver não instalado", 0) for pid, desc in PROPERTIES.items()]

    concepts = sorted(set().union(*(rule.atoms for rule in kb.rules)))
    scope = [c for c in concepts if c not in kb.concepts]  # átomos de contexto: dois valores
    facts = [c for c in concepts if c in kb.concepts]
    risk = [cid for cid in facts if kb.concepts[cid].tier in RISK_TIERS]
    lethal = [cid for cid in facts if kb.concepts[cid].tier == Tier.LETALIDADE]

    def make_vars(prefix: str):
        t = {c: z3.Bool(f"{prefix}T_{c}") for c in concepts}
        p = {c: z3.Bool(f"{prefix}P_{c}") for c in concepts}
        wellformed = z3.And([z3.Implies(t[c], p[c]) for c in concepts] + [t[c] == p[c] for c in scope])
        return t, p, wellformed

    def encode(cond: Cond, t, p):
        if isinstance(cond, Atom):
            return t[cond.concept_id], p[cond.concept_id]
        parts = [encode(item, t, p) for item in cond.items]
        defs, poss = [d for d, _ in parts], [q for _, q in parts]
        if isinstance(cond, AllOf):
            return z3.And(defs), z3.And(poss)
        if isinstance(cond, AnyOf):
            return z3.Or(defs), z3.Or(poss)
        assert isinstance(cond, AtLeast)
        count = lambda xs: z3.Sum([z3.If(x, 1, 0) for x in xs])
        return count(defs) >= cond.n, count(poss) >= cond.n

    ordered = sorted(kb.rules, key=lambda r: -r.level)

    def bounds(t, p):
        lower, upper = z3.IntVal(1), z3.IntVal(1)
        for rule in reversed(ordered):  # constrói If aninhado com o maior nível no topo
            definite, possible = encode(rule.condition, t, p)
            lower = z3.If(definite, z3.IntVal(rule.level), lower)
            upper = z3.If(possible, z3.IntVal(rule.level), upper)
        return lower, upper

    t_a, p_a, wf_a = make_vars("a_")
    t_b, p_b, wf_b = make_vars("b_")
    low_a, up_a = bounds(t_a, p_a)
    low_b, up_b = bounds(t_b, p_b)

    negations = {
        "P1_intervalo_ordenado": [wf_a, low_a > up_a],
        "P2_perigo_imediato_nivel_4": [wf_a, t_a["perigo_imediato"], low_a != 4] if "perigo_imediato" in t_a else None,
        "P3_letalidade_minimo_3": [wf_a, z3.Or([t_a[c] for c in lethal]), low_a < 3] if lethal else None,
        "P4_nivel_1_sem_fator_de_risco": [wf_a, z3.Or([t_a[c] for c in risk]), low_a == 1],
        "P5_monotonicidade": [
            wf_a,
            wf_b,
            z3.And([z3.Implies(t_a[c], t_b[c]) for c in concepts]),
            z3.And([z3.Implies(p_a[c], p_b[c]) for c in concepts]),
            z3.Or(low_a > low_b, up_a > up_b),
        ],
        "P6_resposta_estreita_intervalo": [
            wf_a,
            wf_b,
            z3.And([z3.Implies(t_a[c], t_b[c]) for c in concepts]),  # verdadeiro continua verdadeiro
            z3.And([z3.Implies(z3.Not(p_a[c]), z3.Not(p_b[c])) for c in concepts]),  # falso continua falso
            z3.Or(low_b < low_a, up_b > up_a),
        ],
        "P7_informacao_completa_conclui": [wf_a, z3.And([t_a[c] == p_a[c] for c in concepts]), low_a != up_a],
        "P8_exatamente_quatro_niveis": [wf_a, z3.Or(low_a < 1, low_a > 4, up_a < 1, up_a > 4)],
        "P9_contexto_so_acrescenta": [
            wf_a,
            wf_b,
            z3.And([z3.And(t_a[c] == t_b[c], p_a[c] == p_b[c]) for c in facts]),  # mesmas respostas de risco
            z3.And([z3.Implies(t_a[c], t_b[c]) for c in scope]),  # b informa mais contexto
            z3.Or(low_b < low_a, up_b < up_a),
        ]
        if scope
        else None,
        "P10_contexto_sozinho_nao_eleva": [wf_a, z3.And([z3.Not(p_a[c]) for c in facts]), z3.Or(low_a != 1, up_a != 1)],
    }

    results: list[FormalResult] = []
    for pid, description in PROPERTIES.items():
        constraints = negations.get(pid)
        if constraints is None:
            results.append(FormalResult(pid, description, "nao_executado", "conceito ou contexto ausente na base", 0))
            continue
        solver = z3.Solver()
        solver.set("timeout", 20000)
        solver.add(*constraints)
        started = time.perf_counter()
        verdict = solver.check()
        elapsed = int((time.perf_counter() - started) * 1000)
        if verdict == z3.unsat:
            detail = f"{len(facts)} fatores (3^{len(facts)} valorações) e {len(scope)} átomos de contexto (2^{len(scope)})"
            results.append(FormalResult(pid, description, "provado", detail, elapsed))
        elif verdict == z3.sat:
            model = solver.model()
            example = {
                c: ("T" if z3.is_true(model.eval(t_a[c], True)) else "U" if z3.is_true(model.eval(p_a[c], True)) else "F")
                for c in concepts
            }
            shown = {c: v for c, v in example.items() if v != "F"}
            results.append(FormalResult(pid, description, "contraexemplo", str(shown), elapsed))
        else:
            results.append(FormalResult(pid, description, "nao_executado", "tempo esgotado", elapsed))
    return results

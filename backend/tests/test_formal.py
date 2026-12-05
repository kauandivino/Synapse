import random

import pytest

from aegis.contracts.common import RISK_TIERS
from aegis.contracts.common import FactStatus as S
from aegis.shield.formal import PROPERTIES, verify_rulebase

z3 = pytest.importorskip("z3")


def test_todas_as_propriedades_provadas(kb):
    results = verify_rulebase(kb)
    assert {r.property_id for r in results} == set(PROPERTIES)
    assert all(r.status == "provado" for r in results), [(r.property_id, r.detail) for r in results if r.status != "provado"]


def test_codificacao_z3_concorda_com_motor_python(kb, engine):
    """Garante que a prova formal fala do mesmo motor que roda em produção."""
    from aegis.core.logic import AllOf, AnyOf, Atom, AtLeast

    concepts = sorted(set().union(*(r.atoms for r in kb.rules)))

    def encode(cond, values):
        if isinstance(cond, Atom):
            v = values[cond.concept_id]
            return v == "T", v in ("T", "U")
        parts = [encode(i, values) for i in cond.items]
        if isinstance(cond, AllOf):
            return all(d for d, _ in parts), all(p for _, p in parts)
        if isinstance(cond, AnyOf):
            return any(d for d, _ in parts), any(p for _, p in parts)
        assert isinstance(cond, AtLeast)
        return sum(d for d, _ in parts) >= cond.n, sum(p for _, p in parts) >= cond.n

    rng = random.Random(7)
    mapping = {"T": S.CONFIRMED, "F": S.DENIED, "U": S.UNKNOWN}
    for _ in range(300):
        # Átomos de contexto têm dois valores na decisão (não informado = falso).
        values = {c: rng.choice("TF" if c in kb.atoms else "TFU") for c in concepts}
        lower = max([r.level for r in kb.rules if encode(r.condition, values)[0]], default=1)
        upper = max([r.level for r in kb.rules if encode(r.condition, values)[1]], default=1)
        bounds = engine.bounds({c: mapping[v] for c, v in values.items()})
        assert (bounds.lower, bounds.upper) == (lower, upper)
    assert all(kb.concepts[c].tier in RISK_TIERS for c in concepts if c not in kb.atoms)
    assert all(c in kb.atoms for c in concepts if c not in kb.concepts)

import json
import shutil

import pytest

from aegis.contracts.common import Tier
from aegis.errors import KnowledgeError
from aegis.knowledge.loader import load_knowledge
from aegis.shield.lexicon import SafetyLexicon


def test_base_carrega_com_quatro_niveis(kb):
    assert sorted(kb.levels) == [1, 2, 3, 4]
    assert kb.rules and all(2 <= r.level <= 4 for r in kb.rules)


def test_todo_conceito_tem_exatamente_uma_pergunta(kb):
    assert set(kb.questions_by_concept) == set(kb.concepts)


def test_regras_so_usam_conceitos_de_risco(kb):
    risk = {Tier.CRITICO, Tier.LETALIDADE, Tier.VIOLENCIA, Tier.AGRAVANTE}
    for rule in kb.rules:
        assert all(kb.concepts[c].tier in risk for c in rule.atoms - rule.scope), rule.id
        assert rule.scope <= set(kb.atoms), rule.id  # contexto só por átomos declarados no PANORAMA


def test_toda_fonte_referenciada_existe(kb):
    referenced = {s for c in kb.concepts.values() for s in c.source_ids}
    referenced |= {s for r in kb.rules for s in r.rule.source_ids}
    referenced |= {s for a in kb.actions.values() for s in a.source_ids}
    assert referenced <= set(kb.sources)


def test_cada_nivel_tem_acao_incondicional_por_categoria_obrigatoria(kb):
    for level, spec in kb.levels.items():
        for category in spec.mandatory_categories:
            assert any(
                a.category == category and level in a.levels and a.when is None for a in kb.actions.values()
            ), (level, category)


def test_canais_obrigatorios_verificados(kb):
    for service_id in kb.safety.required_channel_ids:
        assert kb.services[service_id].displayable


def test_nenhum_servico_sigiloso_com_endereco(kb):
    assert not any(s.confidential and s.contact.address for s in kb.services.values())


def test_todos_os_textos_do_catalogo_passam_no_lexico(kb):
    lexicon = SafetyLexicon(kb.safety)
    for action in kb.actions.values():
        for text in (action.title, action.body, *action.steps):
            assert lexicon.is_clean(text), (action.id, text)


def _copy_kb(tmp_path, settings):
    target = tmp_path / "knowledge"
    shutil.copytree(settings.knowledge_dir, target)
    return target


def test_regra_com_negacao_e_rejeitada(tmp_path, settings):
    directory = _copy_kb(tmp_path, settings)
    path = directory / "rules.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["rules"][0]["condition"] = {"not": "acesso_arma"}
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(KnowledgeError, match="gramática sem negação"):
        load_knowledge(directory)


def test_acao_com_texto_de_confronto_e_rejeitada_na_carga(tmp_path, settings):
    directory = _copy_kb(tmp_path, settings)
    path = directory / "actions.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data[0]["body"] = "Converse com ele para resolver a situação."
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(KnowledgeError, match="SHIELD"):
        load_knowledge(directory)


def test_conceito_inexistente_em_regra_e_rejeitado(tmp_path, settings):
    directory = _copy_kb(tmp_path, settings)
    path = directory / "rules.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["rules"][0]["condition"] = "conceito_inventado"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(KnowledgeError, match="conceito desconhecido"):
        load_knowledge(directory)

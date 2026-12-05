"""REDE (D20): rede de apoio sem dados — conteúdo estático, só serviço verificado, textos pelo SHIELD."""

from __future__ import annotations

import json
import shutil

import pytest

from aegis.errors import KnowledgeError
from aegis.knowledge.loader import load_knowledge


def _copy_kb(tmp_path, settings):
    target = tmp_path / "knowledge"
    shutil.copytree(settings.knowledge_dir, target)
    return target


def _edit_community(directory, change):
    path = directory / "community.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_rede_carregada_com_tres_partes(kb):
    community = kb.community
    assert community.own_network.roles and community.own_network.messages
    assert len(community.voices.items) >= 5
    assert community.groups.capabilities
    # Compromissos visíveis: nada guardado, nada enviado.
    joined = " ".join(community.promises).lower()
    assert "guardado" in joined and "nome" in joined


def test_vozes_declaram_que_sao_ilustrativas(kb):
    assert "não são pessoas reais" in kb.community.voices.intro.lower()


def test_rota_rede_sem_sessao_e_estavel(client):
    first = client.get("/api/rede")
    second = client.get("/api/rede")
    assert first.status_code == 200
    body = first.json()
    assert body["community"] == second.json()["community"]
    assert "source_ids" not in body["community"]  # referência interna não vai para a tela dela
    assert "set-cookie" not in {k.lower() for k in first.headers}


def test_rota_rede_so_lista_servico_verificado(client, kb):
    wanted = set(kb.community.groups.capabilities)
    ids = {s["service_id"] for s in client.get("/api/rede").json()["services"]}
    assert ids, "deveria haver ao menos um serviço verificado de acompanhamento"
    for sid in ids:
        record = kb.services[sid]
        assert record.displayable
        assert wanted & set(record.capabilities)
    pending = {s.service_id for s in kb.services.values() if not s.displayable}
    assert not ids & pending


def test_texto_da_rede_reprovado_pelo_shield(tmp_path, settings):
    directory = _copy_kb(tmp_path, settings)
    _edit_community(directory, lambda d: d["own_network"]["messages"][0].update(text="Converse com ele para resolver a situação."))
    with pytest.raises(KnowledgeError, match="SHIELD"):
        load_knowledge(directory)


def test_capacidade_inexistente_rejeitada(tmp_path, settings):
    directory = _copy_kb(tmp_path, settings)
    _edit_community(directory, lambda d: d["groups"]["capabilities"].append("forum_de_usuarias"))
    with pytest.raises(KnowledgeError, match="capacidade inexistente"):
        load_knowledge(directory)


def test_voz_com_vinculo_inexistente_rejeitada(tmp_path, settings):
    directory = _copy_kb(tmp_path, settings)
    _edit_community(directory, lambda d: d["voices"]["items"][0]["relations"].append("namorado_x"))
    with pytest.raises(KnowledgeError, match="vínculo inexistente"):
        load_knowledge(directory)

"""D22: mitos e verdades, rede de apoio ampliada e catálogo geográfico de Goiás (mapa de serviços)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from aegis.errors import KnowledgeError
from aegis.geo.catalog import GeoCatalog, build_public, dumps_public, load_catalog, problems
from aegis.knowledge.loader import load_knowledge

ROOT = Path(__file__).resolve().parents[2]
GEO_DIR = ROOT / "knowledge" / "geo"
PUBLIC = ROOT / "public" / "geo"


def _copy_kb(tmp_path, settings):
    target = tmp_path / "knowledge"
    shutil.copytree(settings.knowledge_dir, target)
    return target


def _edit(directory, name, change):
    path = directory / name
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- mitos e verdades


def test_mitos_carregados_com_fonte_e_referencia(kb):
    assert len(kb.myths.items) >= 8
    for m in kb.myths.items:
        assert m.source_ids and m.ref


def test_mito_com_fonte_inexistente_recusado(tmp_path, settings):
    target = _copy_kb(tmp_path, settings)
    _edit(target, "myths.json", lambda d: d["items"][0].update(source_ids=["S-NAO-EXISTE"]))
    with pytest.raises(KnowledgeError, match="fonte inexistente"):
        load_knowledge(target)


def test_verdade_com_conselho_arriscado_recusada(tmp_path, settings):
    target = _copy_kb(tmp_path, settings)
    _edit(target, "myths.json", lambda d: d["items"][0].update(truth="Se ele pedir desculpas, dê mais uma chance a ele e espere."))
    with pytest.raises(KnowledgeError):
        load_knowledge(target)


def test_rota_mitos_sem_sessao_e_sem_fontes_internas(client):
    response = client.get("/api/mitos")
    assert response.status_code == 200 and "set-cookie" not in response.headers
    data = response.json()
    assert data["items"] and all("source_ids" not in m for m in data["items"])


# ---------------------------------------------------------------- rede de apoio (D22)


def test_rede_tem_reserva_alerta_horario_e_roteiros(kb):
    net = kb.community.own_network
    assert "{hora}" in net.checkin.template and net.checkin.times
    assert "não envia" in net.alert.intro.lower()
    assert {k for s in net.scripts.items for k in s.kinds} <= set(kb.panorama.person_kinds)


def test_roteiro_com_tipo_de_pessoa_inexistente_recusado(tmp_path, settings):
    target = _copy_kb(tmp_path, settings)
    _edit(target, "community.json", lambda d: d["own_network"]["scripts"]["items"][0].update(kinds=["chefe"]))
    with pytest.raises(KnowledgeError, match="tipo de pessoa inexistente"):
        load_knowledge(target)


def test_horario_sem_espaco_para_a_hora_recusado(tmp_path, settings):
    target = _copy_kb(tmp_path, settings)
    _edit(target, "community.json", lambda d: d["own_network"]["checkin"].update(template="Me liga mais tarde."))
    with pytest.raises(KnowledgeError):
        load_knowledge(target)


def test_rota_rede_traz_as_novas_partes(client):
    net = client.get("/api/rede").json()["community"]["own_network"]
    assert net["scripts"]["items"] and net["checkin"]["template"] and net["backup"]["label"]


# ---------------------------------------------------------------- catálogo geográfico


@pytest.fixture(scope="module")
def geo() -> GeoCatalog:
    return load_catalog(GEO_DIR)


def test_catalogo_geo_valido(geo, kb):
    assert problems(geo, set(kb.sources)) == []
    assert len(geo.municipalities) == 246
    kinds = {u.kind for u in geo.units}
    assert {"deam", "defensoria", "cram", "creas", "upa", "pronto_socorro", "violencia_sexual", "iml"} <= kinds
    # Sem Casa da Mulher Brasileira funcionando em Goiás (obra parada): o tipo não aparece sem unidade.
    assert "casa_mulher_brasileira" not in kinds and "casa_mulher_brasileira" in geo.facts


def test_arquivo_publico_em_dia_com_o_catalogo(geo):
    # public/geo/go_unidades.json é gerado por scripts/build_geo.py: não pode divergir da base.
    assert (PUBLIC / "go_unidades.json").read_text(encoding="utf-8") == dumps_public(build_public(geo))


def test_arquivo_publico_sem_notas_tecnicas(geo):
    data = build_public(geo)
    assert all("notes" not in u for u in data["units"])
    assert all(isinstance(u["lat"], float) and isinstance(u["lon"], float) for u in data["units"])


def test_malhas_do_mapa_presentes():
    br = json.loads((PUBLIC / "br_uf.geojson").read_text(encoding="utf-8"))
    go = json.loads((PUBLIC / "go_municipios.geojson").read_text(encoding="utf-8"))
    assert len(br["features"]) == 27 and {"code", "sigla", "name"} <= set(br["features"][0]["properties"])
    assert len(go["features"]) == 246 and {"ibge", "name"} <= set(go["features"][0]["properties"])
    assert (PUBLIC / "fonts" / "Noto Sans Bold" / "0-255.pbf").is_file()


def _variant(geo: GeoCatalog, **change) -> GeoCatalog:
    unit = geo.units[0].model_copy(update=change)
    return geo.model_copy(update={"units": [unit, *geo.units[1:]]})


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"name": "Casa-abrigo Esperança"}, "abrigo"),
        ({"notes": "fica no mesmo prédio da casa-abrigo do bairro X"}, "abrigo"),
        ({"source_url": "https://www.exemplo.com/lista"}, "fonte não oficial"),
        ({"lat": -3.1, "lon": -60.0, "geo_precision": "fonte"}, "fora de Goiás"),
        ({"lat": None, "lon": None, "geo_precision": "endereco"}, "sem coordenada"),
        ({"ibge": "5299999"}, "IBGE inexistente"),
        ({"phone": "ligue já"}, "formato inesperado"),
    ],
)
def test_regras_do_catalogo_geo(geo, change, expected):
    assert any(expected in p for p in problems(_variant(geo, **change)))


def test_unidade_repetida_recusada(geo):
    dup = geo.model_copy(update={"units": [geo.units[0], geo.units[0], *geo.units[1:]]})
    assert any("repetida" in p for p in problems(dup))

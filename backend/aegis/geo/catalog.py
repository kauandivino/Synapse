"""Catálogo geográfico (D22): unidades públicas de Goiás vindas de fontes oficiais, para o mapa.

Regras (as mesmas do catálogo de serviços, SHIELD INV-06):
* toda unidade aponta a página ou base **oficial** onde foi vista (domínios .gov.br, .jus.br, .mp.br, .def.br);
* telefone só aparece se a fonte oficial publica; dados conflitantes entre fontes → telefone vazio e nota;
* coordenadas, quando existem, ficam dentro de Goiás; sem coordenada confiável, a unidade vai para o centro do
  município e o mapa diz que a localização é aproximada;
* **endereço de casa-abrigo nunca entra** (nome com "abrigo" é recusado na carga);
* o catálogo é estático e público: o mapa não envia nada sobre quem consulta.

``build_public(catalog)`` gera ``public/geo/go_unidades.json``, o arquivo que o navegador baixa.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field

GeoKindId = Literal[
    "deam", "defensoria", "casa_mulher_brasileira", "cram", "creas", "upa", "pronto_socorro", "violencia_sexual", "iml"
]
GeoGroup = Literal["seguranca", "justica", "social", "saude"]

# Limites de Goiás (com folga pequena) — IBGE, malha estadual.
GO_BBOX = (-19.6, -53.3, -12.3, -45.9)  # lat_min, lon_min, lat_max, lon_max
OFFICIAL_SUFFIXES = (".gov.br", ".jus.br", ".mp.br", ".def.br", ".leg.br")
FORBIDDEN_NAME = re.compile(r"abrigo|casa[- ]abrigo|acolhimento sigiloso", re.IGNORECASE)
PHONE = re.compile(r"^[0-9()+\-\s/]{3,40}$")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GeoKind(_Strict):
    id: GeoKindId
    label: str = Field(min_length=3, max_length=60)
    short: str = Field(min_length=2, max_length=28)
    group: GeoGroup
    urgent: bool = False
    what: str = Field(min_length=20, max_length=320)
    when: str = Field(min_length=10, max_length=240)
    source_ids: list[str] = Field(default_factory=list)


class Municipality(_Strict):
    ibge: str = Field(pattern=r"^52\d{5}$")
    name: str
    lat: float
    lon: float


class GeoUnit(_Strict):
    unit_id: str = Field(pattern=r"^[a-z0-9_]+$")
    kind: GeoKindId
    name: str = Field(min_length=3, max_length=160)
    municipality: str
    ibge: str = Field(pattern=r"^52\d{5}$")
    address: str | None = None
    cep: str | None = None
    phone: str | None = None
    whatsapp: str | None = None
    hours: str | None = None
    is_24h: bool | None = None
    lat: float | None = None
    lon: float | None = None
    geo_precision: Literal["endereco", "fonte", "municipio"]
    source_url: str
    source_name: str
    consulted_at: date
    notes: str = ""


class GeoCatalog(_Strict):
    geo_version: str
    uf: Literal["GO"]
    consulted_at: date
    scope_note: str
    curation_policy: str
    kinds: list[GeoKind] = Field(min_length=1)
    municipalities: list[Municipality] = Field(min_length=200)
    units: list[GeoUnit] = Field(min_length=1)
    facts: dict[str, dict[str, str]] = Field(default_factory=dict)


def _official(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return parsed.scheme in ("https", "http", "ftp") and any(host.endswith(s) for s in OFFICIAL_SUFFIXES)


def _in_go(lat: float, lon: float) -> bool:
    lat_min, lon_min, lat_max, lon_max = GO_BBOX
    return lat_min <= lat <= lat_max and lon_min <= lon <= lon_max


def problems(catalog: GeoCatalog, source_ids: set[str] | None = None) -> list[str]:
    """Lista de violações das regras do catálogo (vazia = válido)."""
    out: list[str] = []
    kinds = {k.id for k in catalog.kinds}
    if len(kinds) != len(catalog.kinds):
        out.append("geo: tipo repetido")
    if source_ids is not None:
        for k in catalog.kinds:
            out += [f"geo: tipo {k.id} com fonte inexistente {s}" for s in k.source_ids if s not in source_ids]
    munis = {m.ibge: m for m in catalog.municipalities}
    for m in catalog.municipalities:
        if not _in_go(m.lat, m.lon):
            out.append(f"geo: centro de {m.name} fora de Goiás")
    seen: set[str] = set()
    for u in catalog.units:
        where = f"geo: {u.unit_id}"
        if u.unit_id in seen:
            out.append(f"{where} repetida")
        seen.add(u.unit_id)
        if u.kind not in kinds:
            out.append(f"{where} com tipo sem descrição {u.kind}")
        if FORBIDDEN_NAME.search(u.name) or (u.address and FORBIDDEN_NAME.search(u.address)) or FORBIDDEN_NAME.search(u.notes):
            out.append(f"{where}: endereço de abrigo não pode entrar no catálogo")
        if not _official(u.source_url):
            out.append(f"{where}: fonte não oficial {u.source_url}")
        muni = munis.get(u.ibge)
        if muni is None:
            out.append(f"{where}: município IBGE inexistente {u.ibge}")
        elif muni.name.casefold() != u.municipality.casefold():
            out.append(f"{where}: município {u.municipality} não confere com IBGE {muni.name}")
        has_coords = u.lat is not None and u.lon is not None
        if u.geo_precision == "municipio" and has_coords:
            out.append(f"{where}: precisão 'municipio' não leva coordenada própria")
        if u.geo_precision != "municipio":
            if not has_coords:
                out.append(f"{where}: precisão {u.geo_precision} sem coordenada")
            elif not _in_go(u.lat, u.lon):  # type: ignore[arg-type]
                out.append(f"{where}: coordenada fora de Goiás")
        for label, value in (("telefone", u.phone), ("whatsapp", u.whatsapp)):
            if value is not None and not PHONE.match(value):
                out.append(f"{where}: {label} em formato inesperado {value!r}")
    return out


def load_catalog(directory: Path) -> GeoCatalog:
    """Lê knowledge/geo: o catálogo (tipos, unidades, fatos) e os centros dos municípios (IBGE)."""
    raw = json.loads((directory / "goias_unidades.json").read_text(encoding="utf-8"))
    raw["municipalities"] = json.loads((directory / "go_municipios_centro.json").read_text(encoding="utf-8"))
    return GeoCatalog.model_validate(raw)


def citizen_note(u: GeoUnit) -> str | None:
    """Notas técnicas ficam no catálogo; para a cidadã vai só o que muda o que ela faz."""
    if "sem DDD" in u.notes:
        return "Telefone publicado sem DDD na fonte oficial."
    if "incompleto" in u.notes:
        return "O telefone publicado na fonte oficial está incompleto. Ligue 180 para confirmar o contato."
    if u.kind == "iml" and "posto avan" in u.name.lower():
        return "Ligue antes: a fonte oficial não diz se este posto faz o exame de corpo de delito."
    if "omitido de propósito" in u.notes:
        return "Endereço não divulgado por segurança. Ligue para saber como chegar."
    return None


def build_public(catalog: GeoCatalog) -> dict[str, Any]:
    """Arquivo do navegador: unidades com coordenada (própria ou do centro do município) e marca de precisão."""
    munis = {m.ibge: m for m in catalog.municipalities}
    units = []
    for u in sorted(catalog.units, key=lambda x: (x.municipality, x.kind, x.name)):
        precise = u.geo_precision != "municipio"
        lat, lon = (u.lat, u.lon) if precise else (munis[u.ibge].lat, munis[u.ibge].lon)
        units.append(
            {
                "id": u.unit_id,
                "kind": u.kind,
                "name": u.name,
                "municipality": u.municipality,
                "ibge": u.ibge,
                "address": u.address,
                "phone": u.phone,
                "whatsapp": u.whatsapp,
                "hours": u.hours,
                "is_24h": u.is_24h,
                "lat": round(lat, 5),  # type: ignore[arg-type]
                "lon": round(lon, 5),  # type: ignore[arg-type]
                "precise": precise,
                "source_url": u.source_url,
                "source_name": u.source_name,
                "consulted_at": u.consulted_at.isoformat(),
                "note": citizen_note(u),
            }
        )
    return {
        "geo_version": catalog.geo_version,
        "uf": catalog.uf,
        "consulted_at": catalog.consulted_at.isoformat(),
        "scope_note": catalog.scope_note,
        "kinds": [k.model_dump(mode="json", exclude={"source_ids"}) for k in catalog.kinds],
        "municipalities": [m.model_dump(mode="json") for m in sorted(catalog.municipalities, key=lambda m: m.name)],
        "units": units,
        "facts": catalog.facts,
    }


def dumps_public(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=False) + "\n"

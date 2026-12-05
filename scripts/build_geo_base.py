"""Malhas do mapa (D22): Brasil por UF e municípios de Goiás, do IBGE, para public/geo/.

Baixa (ou lê de uma pasta já baixada) as malhas oficiais do IBGE, reduz a precisão das coordenadas
(4 casas, ~11 m) e grava:
  public/geo/br_uf.geojson         propriedades: code, sigla, name
  public/geo/go_municipios.geojson propriedades: ibge, name
e imprime/grava o centro de cada município (usado quando a fonte não traz a localização exata).

Uso: python scripts/build_geo_base.py [pasta_com_downloads]
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "geo"
IBGE = "https://servicodados.ibge.gov.br/api"
URLS = {
    "br_uf.geojson": f"{IBGE}/v3/malhas/paises/BR?formato=application/vnd.geo+json&intrarregiao=UF&qualidade=minima",
    "go_municipios.geojson": f"{IBGE}/v3/malhas/estados/52?formato=application/vnd.geo+json&intrarregiao=municipio&qualidade=intermediaria",
    "ufs.json": f"{IBGE}/v1/localidades/estados",
    "municipios_go.json": f"{IBGE}/v1/localidades/estados/52/municipios",
}


def fetch(name: str, cache: Path | None):
    if cache and (cache / name).is_file():
        return json.loads((cache / name).read_text(encoding="utf-8"))
    req = urllib.request.Request(URLS[name], headers={"User-Agent": "aegis-prototype/0.1"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 (URL fixa do IBGE)
        return json.loads(resp.read().decode("utf-8"))


def round_coords(c):
    if isinstance(c, list) and c and isinstance(c[0], (int, float)):
        return [round(c[0], 4), round(c[1], 4)]
    return [round_coords(x) for x in c]


def simplify(ring, tol=0.003):
    """Douglas-Peucker (~330 m): mantém o desenho dos municípios e reduz o arquivo para o celular."""
    if len(ring) < 8:
        return ring
    keep = [False] * len(ring)
    keep[0] = keep[-1] = True
    # Anel fechado (primeiro = último): parte no ponto mais distante do início, senão a reta de base é nula.
    x0, y0 = ring[0]
    far = max(range(1, len(ring) - 1), key=lambda i: (ring[i][0] - x0) ** 2 + (ring[i][1] - y0) ** 2)
    keep[far] = True
    stack = [(0, far), (far, len(ring) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = ring[a], ring[b]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5 or 1e-12
        best, idx = 0.0, -1
        for i in range(a + 1, b):
            x0, y0 = ring[i]
            d = abs(dy * x0 - dx * y0 + x2 * y1 - y2 * x1) / norm
            if d > best:
                best, idx = d, i
        if best > tol and idx > 0:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    out = [pt for pt, k in zip(ring, keep) if k]
    return out if len(out) >= 4 else ring


def simplify_geometry(geometry):
    if geometry["type"] == "Polygon":
        geometry["coordinates"] = [simplify(r) for r in geometry["coordinates"]]
    else:
        geometry["coordinates"] = [[simplify(r) for r in poly] for poly in geometry["coordinates"]]


def rings(geometry) -> list[list[list[float]]]:
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"][0]]
    return [poly[0] for poly in geometry["coordinates"]]


def area_centroid(ring):
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        f = x1 * y2 - x2 * y1
        a += f
        cx += (x1 + x2) * f
        cy += (y1 + y2) * f
    if abs(a) < 1e-12:
        xs, ys = zip(*ring)
        return sum(xs) / len(xs), sum(ys) / len(ys), 0.0
    return cx / (3 * a), cy / (3 * a), abs(a) / 2


def inside(x, y, ring) -> bool:
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def center(geometry) -> tuple[float, float]:
    """Centro de área do maior polígono; se cair fora (forma côncava), o meio da faixa interna nessa latitude."""
    best = max(rings(geometry), key=lambda r: area_centroid(r)[2])
    x, y, _ = area_centroid(best)
    if inside(x, y, best):
        return round(y, 5), round(x, 5)
    xs = []
    for (x1, y1), (x2, y2) in zip(best, best[1:]):
        if (y1 > y) != (y2 > y):
            xs.append((x2 - x1) * (y - y1) / (y2 - y1) + x1)
    xs.sort()
    if len(xs) >= 2:
        widest = max(zip(xs[::2], xs[1::2]), key=lambda p: p[1] - p[0])
        return round(y, 5), round((widest[0] + widest[1]) / 2, 5)
    return round(y, 5), round(x, 5)


def main() -> int:
    cache = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    OUT.mkdir(parents=True, exist_ok=True)
    # A API do IBGE traz {id, sigla, nome}; aceita também a lista já normalizada {code, sigla, name}.
    ufs = {str(u.get("id") or u.get("code")): {"sigla": u["sigla"], "nome": u.get("nome") or u.get("name")} for u in fetch("ufs.json", cache)}
    br = fetch("br_uf.geojson", cache)
    for f in br["features"]:
        code = f["properties"]["codarea"]
        uf = ufs[code]
        f["properties"] = {"code": code, "sigla": uf["sigla"], "name": uf["nome"]}
        f["geometry"]["coordinates"] = round_coords(f["geometry"]["coordinates"])
    (OUT / "br_uf.geojson").write_text(json.dumps(br, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    raw_names = fetch("municipios_go.json", cache)
    names = {str(m.get("id") or m.get("ibge_code")): m.get("nome") or m.get("name") for m in raw_names}
    go = fetch("go_municipios.geojson", cache)
    centers = []
    for f in go["features"]:
        code = f["properties"]["codarea"]
        f["properties"] = {"ibge": code, "name": names[code]}
        lat, lon = center(f["geometry"])
        centers.append({"ibge": code, "name": names[code], "lat": lat, "lon": lon})
        simplify_geometry(f["geometry"])
        f["geometry"]["coordinates"] = round_coords(f["geometry"]["coordinates"])
    (OUT / "go_municipios.geojson").write_text(json.dumps(go, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    centers.sort(key=lambda m: m["ibge"])
    out = ROOT / "knowledge" / "geo" / "go_municipios_centro.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(centers, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"UFs: {len(br['features'])} · municípios: {len(centers)} · {out.relative_to(ROOT)}")
    for name in ("br_uf.geojson", "go_municipios.geojson"):
        print(name, (OUT / name).stat().st_size // 1024, "KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

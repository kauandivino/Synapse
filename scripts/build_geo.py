"""Gera public/geo/go_unidades.json a partir de knowledge/geo/goias_unidades.json (D22).

Valida as regras do catálogo (fonte oficial, Goiás, sem abrigo) antes de escrever.
Uso: python scripts/build_geo.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from aegis.geo.catalog import build_public, dumps_public, load_catalog, problems  # noqa: E402

SRC = ROOT / "knowledge" / "geo"
OUT = ROOT / "public" / "geo" / "go_unidades.json"


def main() -> int:
    catalog = load_catalog(SRC)
    sources = {s["id"] for s in json.loads((ROOT / "knowledge" / "sources.json").read_text(encoding="utf-8"))}
    errors = problems(catalog, sources)
    if errors:
        print("\n".join(errors))
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(dumps_public(build_public(catalog)), encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(catalog.units)} unidades, {OUT.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

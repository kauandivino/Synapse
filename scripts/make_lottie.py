"""Gera a animação Lottie da rede de apoio (src/components/shared/anim/rede.json).

Escrita à mão, sem ferramenta externa: um ponto central (ela) e seis pessoas que aparecem uma a uma,
ligadas por linhas. Toca uma vez e para. Respeita "reduzir movimento" no componente (vai direto ao fim).
Uso: python scripts/make_lottie.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

W = H = 240
CX, CY = W / 2, H / 2
R = 82
FPS = 30
END = 75
OUT = Path(__file__).resolve().parents[1] / "src" / "components" / "shared" / "anim" / "rede.json"

PINK = [0xE0 / 255, 0x77 / 255, 0xB6 / 255, 1]
COLORS = [
    [0x9D / 255, 0x72 / 255, 0xD4 / 255, 1],  # lilás
    [0x4B / 255, 0x5F / 255, 0xD0 / 255, 1],  # pervinca
    [0xB4 / 255, 0x93 / 255, 0xE2 / 255, 1],
]
LINE = [0xCB / 255, 0xB2 / 255, 0xEE / 255, 1]
EASE_IN = {"x": [0.3], "y": [1]}
EASE_OUT = {"x": [0.5], "y": [0]}


def static(v):
    return {"a": 0, "k": v}


def anim(frames: list[tuple[int, list[float]]]):
    keys = []
    for t, s in frames:
        keys.append({"t": t, "s": s, "i": EASE_IN, "o": EASE_OUT})
    return {"a": 1, "k": keys}


def transform(opacity=None, pos=(0, 0), scale=None):
    return {
        "o": opacity or static(100),
        "r": static(0),
        "p": static([pos[0], pos[1], 0]),
        "a": static([0, 0, 0]),
        "s": scale or static([100, 100, 100]),
    }


def group_tr():
    return {"ty": "tr", "p": static([0, 0]), "a": static([0, 0]), "s": static([100, 100]), "r": static(0), "o": static(100), "sk": static(0), "sa": static(0)}


def dot(ind: int, name: str, x: float, y: float, d: float, color, start: int):
    return {
        "ddd": 0, "ind": ind, "ty": 4, "nm": name, "sr": 1, "ao": 0, "bm": 0, "ip": 0, "op": END + 1, "st": 0,
        "ks": transform(
            opacity=anim([(start, [0]), (start + 8, [100])]),
            pos=(x, y),
            scale=anim([(start, [40, 40, 100]), (start + 10, [108, 108, 100]), (start + 16, [100, 100, 100])]),
        ),
        "shapes": [{"ty": "gr", "nm": "g", "it": [
            {"ty": "el", "p": static([0, 0]), "s": static([d, d]), "d": 1},
            {"ty": "fl", "c": static(color), "o": static(100), "r": 1},
            group_tr(),
        ]}],
    }


def line(ind: int, x: float, y: float, start: int):
    return {
        "ddd": 0, "ind": ind, "ty": 4, "nm": f"linha{ind}", "sr": 1, "ao": 0, "bm": 0, "ip": 0, "op": END + 1, "st": 0,
        "ks": transform(),
        "shapes": [{"ty": "gr", "nm": "g", "it": [
            {"ty": "sh", "ks": static({"i": [[0, 0], [0, 0]], "o": [[0, 0], [0, 0]], "v": [[CX, CY], [x, y]], "c": False})},
            {"ty": "tm", "s": static(0), "e": anim([(start - 4, [0]), (start + 6, [100])]), "o": static(0), "m": 1},
            {"ty": "st", "c": static(LINE), "o": static(100), "w": static(4), "lc": 2, "lj": 2},
            group_tr(),
        ]}],
    }


def build() -> dict:
    nodes, lines = [], []
    ind = 1
    center = dot(0, "ela", CX, CY, 34, PINK, 0)
    for i in range(6):
        ang = -math.pi / 2 + i * math.pi / 3
        x, y = CX + R * math.cos(ang), CY + R * math.sin(ang)
        start = 12 + i * 8
        nodes.append(dot(ind, f"pessoa{i}", x, y, 22, COLORS[i % 3], start))
        ind += 1
        lines.append(line(ind, x, y, start))
        ind += 1
    center["ind"] = ind
    layers = nodes + [center] + lines  # primeiro da lista fica por cima
    return {"v": "5.7.0", "fr": FPS, "ip": 0, "op": END, "w": W, "h": H, "nm": "rede", "ddd": 0, "assets": [], "layers": layers}


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), separators=(",", ":")), encoding="utf-8")
    print(OUT, OUT.stat().st_size, "bytes")

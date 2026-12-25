"""Hal kecil yang dipakai kedua bentuk badan Tsumii."""
import json
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
EKSPRESI = json.loads((AKAR / "web/ekspresi.json").read_text("utf-8"))
TITIK = "#version 330\nin vec2 a; out vec2 v; void main(){ v = a*.5+.5; gl_Position = vec4(a, 0., 1.); }"


def jepit(v, a, b):
    return min(b, max(a, v))


def halus(x):
    x = jepit(x, 0, 1)
    return x * x * (3 - 2 * x)

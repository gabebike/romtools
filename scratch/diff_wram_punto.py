# -*- coding: utf-8 -*-
"""Diff de WRAM alrededor del fin de punto (dumps de sonda_marcador).

Uso: python diff_wram_punto.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

D = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_marcador")

PARES = [
    ("f4895_med", "f4896_med"),
    ("f4895_ini", "f4896_ini"),
    ("f5295_med", "f5296_med"),
    ("f5653_med", "f5654_med"),
    ("f6114_med", "f6115_med"),
    ("f7323_med", "f7324_med"),
]


def carga(nombre: str) -> bytes:
    return (D / f"wram_{nombre}.bin").read_bytes()


for a, b in PARES:
    pa, pb = D / f"wram_{a}.bin", D / f"wram_{b}.bin"
    if not pa.exists() or not pb.exists():
        print(f"FALTA {a} / {b}")
        continue
    da, db = pa.read_bytes(), pb.read_bytes()
    cambios = [(i, da[i], db[i]) for i in range(min(len(da), len(db))) if da[i] != db[i]]
    print(f"\n=== {a} -> {b}: {len(cambios)} bytes ===")
    # resumen por zona
    zonas = {}
    for i, _, _ in cambios:
        zonas[i >> 4] = zonas.get(i >> 4, 0) + 1
    for z, n in sorted(zonas.items()):
        print(f"  ${z*16:04X}: {n}")
    for i, x, y in cambios[:120]:
        print(f"  ${i:04X}  {x:02X} -> {y:02X}")

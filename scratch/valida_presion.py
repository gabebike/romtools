# -*- coding: utf-8 -*-
"""Contrasta las restituciones de la ROM con una pelota de 12-14 psi.

No es una puerta de paridad: es el control de coherencia de §43.4.
La simulacion NO usa este modelo; usa `$0168/256` constante, porque la ROM
no tiene presion y un `e(v)` romperia la paridad 1:1.

Uso:
    python scratch/valida_presion.py [estado_v1.log]

La banda `e(v)` es una interpolacion de los dos extremos medidos por
Dignall (2004) para una pelota presurizada:
    e ~= 0,80 a 3 m/s
    e ~= 0,60 a 20 m/s
y se comprueba contra el rebote ITF de 100 in -> 53..58 in a 7,05 m/s.
"""
from __future__ import annotations

import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# camara_orig.py: proyeccion vertical de la ROM
U_RED = 38.56          # m de la camara a la red
C_VERT = 9000.0        # px * m
Y_HORIZONTE = -128.4   # px


def e_ball(v_ms: float) -> float:
    """Banda empirica de una pelota presurizada (Dignall 2004)."""
    return 0.80 - 0.01176 * (v_ms - 3.0)


def v_equivalente(e: float) -> float:
    """Velocidad a la que la banda da esa restitucion."""
    return 3.0 + (0.80 - e) / 0.01176


def z_de_y(y: float) -> float:
    return U_RED - C_VERT / (y - Y_HORIZONTE)


def px_m_vertical(y: float) -> float:
    z = z_de_y(y)
    return C_VERT / (U_RED - z) ** 2


def carga(path: Path):
    prev = None
    for linea in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not linea.startswith("f="):
            continue
        d = {}
        for t in linea.split():
            if "=" in t:
                k, v = t.split("=", 1)
                try:
                    d[k] = int(v)
                except ValueError:
                    pass
        if "f" not in d:
            continue
        if prev is not None:
            yield prev, d
        prev = d


def botes(path: Path):
    for a, b in carga(path):
        if a["bz"] <= 0 or b["bz"] != 0:
            continue
        if a["vz"] >= 0 or b["vz"] <= 0:
            continue
        contacto = -a["vz"] + b.get("g2", 0)
        if contacto <= 0:
            continue
        coef = b["vz"] * 256.0 / contacto
        fila = max(51, min(221, b["by"] >> 8))
        v_ms = contacto / 256.0 * 60.0 / px_m_vertical(fila)
        yield b["f"], coef, v_ms


CONSTANTES = {
    128: 0x80,
    153: 0x99,
    166: 0xA6,
    171: 0xAB,
    179: 0xB3,
    192: 0xC0,
}
NOMBRE = {
    128: "gag (0,500)",
    153: "gag (0,598)",
    166: "tierra (0,648)",
    171: "dura (0,668)",
    179: "cesped (0,699)",
    192: "gag (0,750)",
}


print("1) BANDA DE LA PELOTA (12-14 psi, Dignall 2004)")
print(f"   e(3,00 m/s)  = {e_ball(3.0):.3f}")
print(f"   e(7,05 m/s)  = {e_ball(7.05):.3f}  (ITF 0,728..0,762)")
print(f"   e(20,0 m/s)  = {e_ball(20.0):.3f}")
print()

print("2) CONSTANTES REALES DEL ROM Y SU VELOCIDAD EQUIVALENTE")
for k in (179, 171, 166, 128, 192):
    e = k / 256.0
    print(f"   ${CONSTANTES[k]:02X} {k:3d}/256 = {e:.3f}  ->  "
          f"{v_equivalente(e):5.1f} m/s   {NOMBRE[k]}")
print()

if len(sys.argv) > 1:
    path = Path(sys.argv[1])
else:
    path = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado_v1.log")

if not path.exists():
    print(f"traza no encontrada: {path}")
    raise SystemExit(0)

print(f"3) BOTES DE {path.name}")
grupos: dict[int, list[float]] = {k: [] for k in CONSTANTES}
todos = []
for f, coef, v_ms in botes(path):
    todos.append(v_ms)
    k = min(CONSTANTES, key=lambda x: abs(coef - x))
    if abs(coef - k) <= 0.75:
        grupos[k].append(v_ms)

for k in CONSTANTES:
    v = sorted(grupos[k])
    if not v:
        continue
    print(f"   {k:3d}/256 {NOMBRE[k]:16s} n={len(v):3d}  "
          f"mediana {statistics.median(v):5.2f} m/s  "
          f"p10..p90 {v[len(v)//10]:5.2f}..{v[9*len(v)//10]:5.2f}")
todos.sort()
print(f"   todos              n={len(todos):3d}  "
      f"mediana {statistics.median(todos):5.2f} m/s  "
      f"p10..p90 {todos[len(todos)//10]:5.2f}..{todos[9*len(todos)//10]:5.2f}")
print()
print("Conclusion: las tres superficies reales caen en 13,7-14,4 m/s, donde")
print("la banda de 12-14 psi da e ~= 0,65-0,70; 0,500 y 0,750 quedan fuera.")

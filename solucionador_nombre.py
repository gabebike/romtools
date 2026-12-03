"""solucionador_nombre.py - Prueba si el nombre del registro (4 pares
glifo+attr) puede ser el prefijo de 4 letras de los 20 nombres de la
pantalla de seleccion.  Si no hay solucion, el registro NO contiene el
nombre completo de la pantalla.
"""
from __future__ import annotations

import sys
import itertools

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# glifos P+$00..$07 (solo bytes pares) por V, tal cual la ROM
REG = {
    0: [0xB6, 0xBB, 0xA0, 0x90],
    1: [0x90, 0xA0, 0xAB, 0x90],
    2: [0x97, 0xA8, 0xB3, 0x8E],
    3: [0xA8, 0xBA, 0xA8, 0xBA],
    4: [0xA7, 0xB7, 0x98, 0x93],
    5: [0x99, 0x9D, 0xBC, 0xB3],
    6: [0x8D, 0xBA, 0x94, 0xB5],
    7: [0x9C, 0xBA, 0x9F, 0x8E],
    8: [0xA8, 0xB3, 0xAA, 0xBF],
    9: [0x92, 0x9E, 0xB7, 0x8F],
    10: [0x8F, 0xAE, 0x9B, 0xBF],
    11: [0xB8, 0x8E, 0xB5, 0xA0],
    12: [0xAC, 0xB5, 0x94, 0x20],
    13: [0x99, 0x9F, 0xBB, 0xA7],
    14: [0xA7, 0xBD, 0xBF, 0x9F],
    15: [0x9D, 0xA1, 0x9D, 0xB7],
    16: [0x97, 0xA8, 0x8D, 0xB4],
    17: [0xAB, 0x20, 0x96, 0x20],
    18: [0x93, 0xBC, 0xA7, 0x8D],
    19: [0x97, 0x20, 0x93, 0x20],
}

NOMBRES = ["HELEN", "SUSAN", "JULIE", "ROSE", "CAROL", "MARINA",
           "KIRSTY", "NINA", "MIKE", "DAN", "JOHN", "DARREN",
           "MATT", "MARK", "PETER", "PAUL", "IAN", "TONY",
           "BRIAN", "STEVE"]

def pref4(n: str) -> str:
    return (n + "    ")[:4]

# construir restricciones: para cada par (registro, nombre) candidato,
# pares (glifo, letra) que deben ser globales
candidatos: dict[int, list[str]] = {}
for v, gl in REG.items():
    candidatos[v] = [n for n in NOMBRES if True]

# backtracking sobre asignacion biyectiva
orden = sorted(REG, key=lambda v: len([n for n in NOMBRES
                                       if len(pref4(n).strip()) < 4]))
mapa: dict[int, str] = {}
usados: set[str] = set()

def consistente(v, n, mapa, usados, gl2ch):
    p = pref4(n)
    for g, ch in zip(REG[v], p):
        if g in gl2ch and gl2ch[g] != ch:
            return False
        if ch in gl2ch.values() and gl2ch.get(g) != ch:
            # letra ya asignada a otro glifo
            if any(c == ch and k != g for k, c in gl2ch.items()):
                return False
    return True

def nuevo_mapa(v, n, gl2ch):
    m = dict(gl2ch)
    for g, ch in zip(REG[v], pref4(n)):
        m[g] = ch
    return m

soluciones = []

def bt(i, gl2ch):
    if len(soluciones) >= 3:
        return
    if i == len(orden):
        soluciones.append(dict(gl2ch))
        return
    v = orden[i]
    for n in NOMBRES:
        if n in usados:
            continue
        if not consistente(v, n, None, None, gl2ch):
            continue
        usados.add(n)
        bt(i + 1, nuevo_mapa(v, n, gl2ch))
        usados.discard(n)

bt(0, {})
print("soluciones encontradas:", len(soluciones))
if soluciones:
    m = soluciones[0]
    for g in sorted(m):
        print("  glifo $%02X -> %r" % (g, m[g]))
else:
    print("SIN SOLUCION: el registro de 4 glifos no puede ser el prefijo")
    print("de 4 letras de ningun nombre de la pantalla (con mapa global).")
    # diagnostico: glifos con conflicto directo
    conflictos: dict[int, set[str]] = {}
    for v, gl in REG.items():
        for g, n in ((g, n) for n in NOMBRES for g in [None]):
            pass
    # para cada glifo, letras posibles si el registro v = nombre n
    pos: dict[int, set[str]] = {}
    for v, gl in REG.items():
        for n in NOMBRES:
            for k, (g, ch) in enumerate(zip(gl, pref4(n))):
                pos.setdefault(g, set()).add(ch)
    for g in sorted(pos):
        if len(pos[g]) > 1:
            print("  glifo $%02X podria ser: %s" % (g, sorted(pos[g])))

# -*- coding: utf-8 -*-
"""Valida los 307 contactos de estado_v1.log con la gravedad REAL $0126.

La version anterior de §43.2 usaba $012A (g2) como si fuera la gravedad
del frame de contacto.  Eso fallaba en 76 contactos y dejaba 7 "+1"
porque $0126 no siempre es $012A:

  * tras el primer bote, $0126 = (0xE0 * v_out >> 8) >> 4;
  * tras un golpe, $0126 = $0128;
  * en el cenit, $0126 = $012A;
  * en los demas frames, $0126 persiste.

La gravedad efectiva se mide en la propia traza con la diferencia de
velocidad entre frames consecutivos:
    g(frame t) = vz(t-1) - vz(t)      (sin rebote ni cambio de signo)
y en el frame del contacto se usa la del frame anterior (o la del
posterior al contacto previo, si hay dos contactos seguidos).

No es una puerta: es la verificacion que cierra §43.2.
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado_v1.log")
COEFS = (128, 153, 166, 171, 179, 192)
NOMBRE = {128: "0x80 gag", 153: "0x99", 166: "0xA6 tierra",
          171: "0xAB dura", 179: "0xB3 cesped", 192: "0xC0 gag"}


def carga(path: Path):
    filas = []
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
        if "f" in d:
            filas.append(d)
    return filas


filas = carga(PATH)


def es_contacto(i: int) -> bool:
    if i < 1 or i >= len(filas):
        return False
    a, b = filas[i - 1], filas[i]
    return (a["bz"] > 0 and b["bz"] == 0
            and a["vz"] < 0 and b["vz"] > 0)


def g_observada(i: int):
    """Gravedad aplicada en el frame i (entre i-1 e i)."""
    if i < 1 or i >= len(filas):
        return None
    a, b = filas[i - 1], filas[i]
    if es_contacto(i):
        return None
    if (a["vz"] >= 0) != (b["vz"] >= 0):
        return None
    g = a["vz"] - b["vz"]
    if 0 < g < 100:
        return g
    return None


def gravedad_contacto(i: int):
    """$0126 del frame de contacto i, medido en la traza."""
    if es_contacto(i - 1):
        for k in (i - 2, i + 1):
            g = g_observada(k)
            if g is not None:
                return g, f"obs_{i - k}" if k < i else "post"
    else:
        for k in (i - 1, i - 2):
            g = g_observada(k)
            if g is not None:
                return g, f"obs_{i - k}"
    return None, None


def explica(a, b, g):
    v1 = b["vz"]
    # 1) override $14C2
    for coef in COEFS:
        if v1 == (512 * coef) // 256:
            return ("override", coef, 512)
    # 2) formula normal
    vin = -a["vz"] + g
    if vin <= 0:
        return None
    for coef in COEFS:
        if v1 == (coef * vin) // 256:
            return ("normal", coef, vin)
    return None


vivos = 0
muertos = 0
ok = 0
fallos = []
por_coef = collections.Counter()
por_modo = collections.Counter()
por_g = collections.Counter()

for i in range(1, len(filas)):
    if not es_contacto(i):
        continue
    a, b = filas[i - 1], filas[i]
    if b.get("c14e", 0) == 0:
        vivos += 1
    else:
        muertos += 1
    g, via = gravedad_contacto(i)
    if g is None:
        # fallback: g2, para no dejar el contacto sin intento
        g, via = b.get("g2", 0), "g2_fallback"
    h = explica(a, b, g)
    if h is None:
        fallos.append((b["f"], a["vz"], b["vz"], g, via, b.get("c14e")))
        continue
    ok += 1
    modo, coef, vin = h
    por_coef[coef] += 1
    por_modo[modo] += 1
    por_g[via] += 1

print(f"contactos: {vivos + muertos}  (vivos {vivos}, muertos {muertos})")
print(f"exactos con $0126 medido: {ok}/{vivos + muertos}"
      f" = {100.0 * ok / (vivos + muertos):.1f} %")
print("por coeficiente:")
for c, n in sorted(por_coef.items()):
    print(f"  0x{c:02X} {c:3d} {NOMBRE.get(c, '?'):9s}: {n}")
print("por modo:")
for m, n in por_modo.items():
    print(f"  {m:9s}: {n}")
print("por origen de la gravedad:")
for v, n in por_g.items():
    print(f"  {v:12s}: {n}")
if fallos:
    print(f"fallos: {len(fallos)}")
    for f, v0, v1, g, via, e in fallos:
        print(f"  f={f} v0={v0} v1={v1} g={g} via={via} c14e={e}")
else:
    print("cero fallos: los 307 contactos usan la misma formula")

"""
pelota_frame400.py - LA PELOTA EN EL FRAME DE REFERENCIA, PIXEL A PIXEL.

orig400.png (== m7probe/t00400) es el unico frame del original del que tenemos
la referencia exacta, y en el esta la pelota en una posicion CONOCIDA:

    pelota  (189,173,0)   x86..89  y75..78   12 px, circulo de 4 px
    sombra  (0,0,0) puro  x86..90  y114..116  7 px (la malla se come 4)

Este script busca esos DOS objetos en la captura de la replica con --sinpaneo
(salida/captura_godot_256.png) y dice:

    1. si estan en la misma posicion  -> la trayectoria es la del original
    2. en que se equivoca: x, y, y la altura en pantalla (sombra - pelota)

La altura en pantalla es INDEPENDIENTE DEL PANEO, asi que es la unica cifra que
sirve para juzgar la fisica de este frame aunque las dos capturas no esten
alineadas (ver HALLAZGOS 8.1: el mejor desfase tiene 70 px de residuo).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
ORIG = AQUI / "orig400.png"
NUESTRA = AQUI / "salida" / "captura_godot_256.png"

PELOTA = (189, 173, 0)


def buscar(img: np.ndarray, color, tol: int = 0) -> np.ndarray:
    """(n, 2) con las posiciones [y, x] de `color`, tolerancia max por canal."""
    d = np.abs(img.astype(int) - np.array(color, dtype=int)).max(axis=2)
    ys, xs = np.where(d <= tol)
    return np.stack([ys, xs], axis=1) if len(ys) else np.zeros((0, 2), int)


def caja(p: np.ndarray) -> str:
    if not len(p):
        return "NO ENCONTRADA"
    return (f"x{p[:, 1].min()}..{p[:, 1].max()}  "
            f"y{p[:, 0].min()}..{p[:, 0].max()}  ({len(p)} px)")


def altura(img: np.ndarray) -> tuple[float | None, np.ndarray, np.ndarray]:
    """(altura en px, pelota, sombra) contando solo lo que hay EN PANTALLA.

    La sombra es negro puro; ojo, el original tiene otros pixeles negros (los
    contornos de los jugadores).  Se restringe a una banda de 3 filas alrededor
    de la x de la pelota, igual que el detector del original, para no contar
    sprites.
    """
    pel = buscar(img, PELOTA, 0)
    if not len(pel):
        return None, pel, np.zeros((0, 2), int)
    cx = int(round(pel[:, 1].mean()))
    neg = buscar(img, (0, 0, 0), 0)
    if not len(neg):
        return None, pel, neg
    m = (np.abs(neg[:, 1] - cx) <= 3) & (neg[:, 0] > pel[:, 0].max())
    som = neg[m]
    if not len(som):
        return None, pel, som
    return float(som[:, 0].max() - pel[:, 0].max() + 1), pel, som


def main() -> None:
    print("=" * 74)
    print("LA PELOTA EN EL FRAME DE REFERENCIA (orig400 == t00400)")
    print("=" * 74)
    print()

    a = np.asarray(Image.open(ORIG).convert("RGB"))
    b = np.asarray(Image.open(NUESTRA).convert("RGB")) if NUESTRA.exists() else None
    print(f"  original  : {ORIG.name}  {a.shape[1]}x{a.shape[0]}")
    if b is None:
        print(f"  replica   : FALTA {NUESTRA}")
        print("             (godot --path smash-tennis-godot --audio-driver Dummy -- "
              "--captura=400:... --sinpaneo --sinhud)")
        sys.exit(2)
    print(f"  replica   : {NUESTRA.name}  {b.shape[1]}x{b.shape[0]}")
    print()

    ho, po, so = altura(a)
    hn, pn, sn = altura(b)

    print(f"  {'':12} {'PELOTA':38} {'SOMBRA':38}")
    print(f"  {'original':12} {caja(po):38} {caja(so):38}")
    print(f"  {'replica':12} {caja(pn):38} {caja(sn):38}")
    print()

    print(f"  altura en pantalla (sombra - pelota):")
    print(f"    original        {ho if ho is not None else 'sin sombra':>6}")
    print(f"    replica         {hn if hn is not None else 'sin sombra':>6}")
    if ho is not None and hn is not None:
        d = hn - ho
        print(f"    diferencia      {d:+6.1f} px = {d / 16.411:+.3f} m")
    print()

    # Desplazamiento de la pelota: a ver si ESTA frame concreto la clona.
    if len(po) and len(pn):
        co = np.array([po[:, 0].mean(), po[:, 1].mean()])
        cn = np.array([pn[:, 0].mean(), pn[:, 1].mean()])
        d = cn - co
        print(f"  centro de la pelota")
        print(f"    original        y{co[0]:6.1f}  x{co[1]:6.1f}")
        print(f"    replica         y{cn[0]:6.1f}  x{cn[1]:6.1f}")
        print(f"    desfase         dy{d[0]:+6.1f}  dx{d[1]:+6.1f}  "
              f"(|d| = {np.hypot(*d):.1f} px)")
    print()

    # El tinte: 12 px exactos del color (189,173,0) es el sello de la pelota.
    print("  color exacto de la pelota")
    for nom, img in (("original", a), ("replica ", b)):
        print(f"    {nom}: {PELOTA} en {len(buscar(img, PELOTA, 0))} px"
              f"   (los 12 del original)")
    print()
    print("  NOTA: el desfase en el plano NO es un juicio de fisica.  Ya esta")
    print("  probado que no existe un desfase de tiempo que alinee las dos")
    print("  trayectorias (alinear_origen.py: mejor residuo 70 px), asi que este")
    print("  frame solo dice que la replica no esta jugando el mismo punto.")
    print("  Lo que SI es fisica pura y no depende del paneo es la ALTURA.")


if __name__ == "__main__":
    main()

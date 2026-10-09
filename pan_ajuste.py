#!/usr/bin/env python3
"""Ajusta los PARAMETROS DE LA CAMARA a lo medido en el original.

Tres cosas medidas sobre los MISMOS frames de la pista noche:

  * el paneo          -> `salida/bandas_noche.csv`   (pan_banda.py)
  * la pelota y su
    sombra            -> `salida/fisica_original.csv`
  * la pista          -> frame 400, paneo 0

Y con ellas se ajustan los numeros que gobiernan la camara del clon, que en
`camera.gd` son X_BORDE, X_GANANCIA, Z_BORDE, Y_GANANCIA y los topes
PAN_X_MIN/MAX y PAN_Y_MIN/MAX.

Se prueban DOS formas de modelar el horizontal:

  A) pantalla:   el umbral esta en pixeles de pantalla, igual para toda la
                 pista (es lo que hace ahora el clon);
  B) normalizado: el umbral esta en SEMIANCHOS DE PISTA a la profundidad de la
                 pelota, o sea que de lejos dispara antes.

Y para el vertical, lo mismo en metros (z) y en fila de pantalla.

Se ajusta por BARRIDO con el error medio absoluo, que es lo que importa
cuando lo que se quiere son los TOPES.

Uso:
    python pan_ajuste.py
"""

from __future__ import annotations

import csv
import math
import os
import sys

import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "salida")
sys.path.insert(0, os.path.join(BASE, "..", "smash-tennis-py"))

from src.render.camera import Camera          # noqa: E402
from src.sim import court                     # noqa: E402


def leer(nombre: str) -> list[dict[str, float]]:
    out = []
    with open(os.path.join(SALIDA, nombre), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = {}
            for k, v in r.items():
                try:
                    d[k] = float(v)
                except (TypeError, ValueError):
                    d[k] = float("nan")
            out.append(d)
    return out


def modo(vals: list[float]) -> float:
    c: dict[float, int] = {}
    for v in vals:
        c[v] = c.get(v, 0) + 1
    return max(c.items(), key=lambda t: t[1])[0]


def barrido(au: np.ndarray, sg: np.ndarray, obs: np.ndarray,
            bs, ks, ls) -> tuple[float, float, float, float]:
    """pan = signo * clip(K * (|u| - B), -L, L).

    El error es EQUILIBRADO entre los frames en los que la camara se ha
    movido y los que no: si se promedia tal cual, gana siempre el modelo que
    no panearia nunca, porque los frames en el neutro son la mayoria.
    """
    mov = np.abs(obs) >= 2.0
    quiets = ~mov
    if mov.sum() == 0 or quiets.sum() == 0:
        mov = np.ones_like(obs, dtype=bool)
        quiets = np.ones_like(obs, dtype=bool)
    mejor = None
    for B in bs:
        for K in ks:
            bruto = K * (au - B)
            for L in ls:
                # el clip por abajo es 0: la zona muerta es zona muerta
                pred = np.clip(bruto, 0.0, L) * sg
                err = np.abs(pred - obs)
                e = 0.5 * float(err[mov].mean()) + 0.5 * float(err[quiets].mean())
                if mejor is None or e < mejor[0]:
                    mejor = (e, float(B), float(K), float(L))
    assert mejor is not None
    return mejor


def main() -> int:
    pan = {int(r["frame"]): r for r in leer("bandas_noche.csv")}
    fis = {int(r["frame"]): r for r in leer("fisica_original.csv")}
    ref = pan[400]

    cam = Camera(256, 224)
    ancho_vent = float(cam.rect[2])
    print(f"camara: cx={cam.cx}  rect={cam.rect}  (ancho {ancho_vent})")

    # ------------------------------------------------------------------ #
    #  1. los pares medidos, con el NEUTRO restado
    # ------------------------------------------------------------------ #
    bx, by, pxs, pys = [], [], [], []
    for f, p in pan.items():
        if p["bueno"] != 1:
            continue
        pxs.append(p["pan_x"])
        pys.append(p["pan_y"])
        q = fis.get(f)
        if q is None:
            continue
        if not math.isnan(q.get("pel_x", float("nan"))):
            bx.append((q["pel_x"] - p["pan_x"] - 128.0,
                       p["pan_x"],
                       q.get("sombra_y", float("nan")) - p["pan_y"]))
        if not math.isnan(q.get("sombra_y", float("nan"))):
            by.append((q["sombra_y"] - p["pan_y"], p["pan_y"]))
    neutro_x = modo(pxs)
    neutro_y = modo(pys)
    print(f"neutro medido: x={neutro_x:+.0f} px   y={neutro_y:+.0f} px")

    HX = [(u, dx - neutro_x, v) for u, dx, v in bx if abs(u) >= 25]
    VY = [(v, dy - neutro_y) for v, dy in by if 140.0 <= v <= 235.0]
    print(f"pares horizontales: {len(HX)}   verticales: {len(VY)}")

    # ------------------------------------------------------------------ #
    #  2. HORIZONTAL
    # ------------------------------------------------------------------ #
    u = np.array([t[0] for t in HX])
    dx = np.array([t[1] for t in HX])
    v = np.array([t[2] for t in HX])
    ok = ~np.isnan(v)
    u, dx, v = u[ok], dx[ok], v[ok]
    sg = np.where(u > 0, -1.0, 1.0)      # signo INVERTIDO: la camara SIGUE
    au = np.abs(u)

    print("\n=== HORIZONTAL  (pan = signo * clip(K*(|u|-B), -L, L)) ===")
    print(f"  frames: {len(u)}   con paneo (|dx|>=2): "
          f"{int((np.abs(dx) >= 2).sum())}")
    bs = [x * 1.0 for x in range(40, 131, 2)]
    ks = [x * 0.05 for x in range(1, 61)]
    ls = (10.0, 11.0, 12.0, 13.0)
    eA, BA, KA, LA = barrido(au, sg, dx, bs, ks, ls)
    print(f"  A) pantalla     : B={BA:5.1f} px  K={KA:.2f}  tope={LA:.1f}  "
          f"error={eA:.2f} px")
    print(f"       X_BORDE = {BA / (ancho_vent / 2.0):.4f}   "
          f"X_GANANCIA = {KA:.2f}   PAN_X = ±{LA:.0f}")

    # B) normalizado por el semiancho de la pista a esa profundidad
    sem = np.array([cam.escala_x(cam.z_de_y(x)) * court.DOUBLES_HALF_W
                    for x in v])
    r = au / sem
    eB, RB, KB, LB = barrido(r, sg, dx,
                             [x * 0.02 for x in range(10, 91)],
                             [x * 0.5 for x in range(1, 121)],   # 0.5..60
                             ls)
    print(f"  B) normalizado  : R={RB:5.2f} semianchos  K={KB:.2f}  "
          f"tope={LB:.1f}  error={eB:.2f} px")

    # el clon de ahora, con sus dos signos
    bruto = 1.8 * (au - 0.80 * ancho_vent / 2.0)
    bruto = np.clip(bruto, 0.0, 16.0)
    p_ahora = bruto * np.where(u > 0, 1.0, -1.0)
    p_corr = bruto * sg
    print(f"  el clon de HOY (signo actual, ±16, borde "
          f"{0.80 * ancho_vent / 2.0:.1f} px): "
          f"{np.abs(p_ahora - dx).mean():.2f} px")
    print(f"  el clon de HOY solo con el signo cambiado: "
          f"{np.abs(p_corr - dx).mean():.2f} px")

    # ------------------------------------------------------------------ #
    #  3. VERTICAL
    # ------------------------------------------------------------------ #
    print("\n=== VERTICAL  (pan = -clip(K*(eje - X), 0, L)) ===")
    ys = np.array([t[0] for t in VY])
    dyv = np.array([t[1] for t in VY])
    zs = np.array([cam.z_de_y(x) for x in ys])

    print("  fila de la sombra -> z (camara del clon):")
    for fila in (170, 180, 185, 190, 195, 200, 204, 210, 215, 220, 230):
        print(f"    fila {fila:3d} -> z={cam.z_de_y(float(fila)):7.3f} m")

    mejor = None
    for Z in [x * 0.005 for x in range(1800, 2400)]:     # 9.0..12.0
        base = zs - Z
        for K in [x * 0.5 for x in range(2, 241)]:       # 1..120 px/m
            bruto = K * base
            for L in (26.0, 28.0, 30.0, 31.0, 32.0):
                pred = -np.clip(bruto, 0.0, L)
                e = float(np.abs(pred - dyv).mean())
                if mejor is None or e < mejor[0]:
                    mejor = (e, float(Z), float(K), L)
    eC, ZC, KC, LC = mejor
    print(f"  en metros    : Z_BORDE={ZC:.3f} m  Kv={KC:.1f} px/m  "
          f"tope={LC:.1f}  error={eC:.2f} px")
    print(f"       Z_BORDE = {ZC:.4f}   Y_GANANCIA = {KC:.1f}   "
          f"PAN_Y_MIN = {-LC:.0f}")

    mejor = None
    for R in [x * 1.0 for x in range(150, 231, 2)]:      # fila 150..230
        base = ys - R
        for K in [x * 0.1 for x in range(1, 201)]:       # 0.1..20 px/fila
            bruto = K * base
            for L in (26.0, 28.0, 30.0, 31.0, 32.0):
                pred = -np.clip(bruto, 0.0, L)
                e = float(np.abs(pred - dyv).mean())
                if mejor is None or e < mejor[0]:
                    mejor = (e, float(R), float(K), L)
    eD, RD, KD, LD = mejor
    print(f"  en filas     : fila de arranque={RD:.0f}  Kr={KD:.2f} px/fila  "
          f"tope={LD:.1f}  error={eD:.2f} px")

    pred_v = -np.clip(44.0 * (zs - 11.30), -26.0, 0.0)
    print(f"  el clon de HOY (Z_BORDE 11.30, 44 px/m, tope -26): "
          f"{np.abs(pred_v - dyv).mean():.2f} px")

    # ------------------------------------------------------------------ #
    #  4. resumen de topes
    # ------------------------------------------------------------------ #
    print("\n=== TOPES MEDIDOS ===")
    print(f"  horizontal: {dx.min():+.0f} .. {dx.max():+.0f} px  "
          f"(clon: ±16)")
    print(f"  vertical  : {dyv.min():+.0f} .. {dyv.max():+.0f} px  "
          f"(clon: -26 .. +2)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

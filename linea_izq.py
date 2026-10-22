# -*- coding: utf-8 -*-
"""VERIFICA (herramienta de la brecha #3) que la pista ESTADIO usa la MISMA
proyeccion que la noche (la referencia de camera.gd), o sea que NO tiene
geometria propia.

USO:  python linea_izq.py

CONCLUSION (#3 cerrada como NO-ISSUE, medida, no supuesta):
  El frame de campana f10258 (estadio, pan por CABLE dx=-3, ambos laterales
  de dobles visibles) sigue la formula separacion_original(y)=209+2*floor(
  (y-127)/10) EXACTAMENTE (error +0 en filas 130..202), y su centro de pista
  cae en 126.5 de mundo = identico a la noche (orig400). Luego la estadio
  comparte la proyeccion global; camera.gd NO necesita correccion por pista.

  Las discrepancias que antes sugirian "geometria propia" eran ARTEFACTOS de
  medicion sobre buf_6128.png (pan demo +~19..20):
    (a) deltas +32 en filas 55..70: el CLON dibuja la linea LEJANA en blanco
        puro (pasa el umbral 248) pero el ROM la renderiza tenne (~148), asi
        que el script emparejaba runs distintos (no la misma linea).
    (b) a pan +19..20 la linea DERECHA de dobles cae en el borde/off-screen,
        no se podia medir la separacion, y el analisis "offset vs centro
        asumido" producia un crecimiento falso (-1..-5).

  Por eso este script ahora mide f10258 (pan -3, limpio) contra la formula.
"""
from pathlib import Path

import numpy as np
from PIL import Image

EST = Path(r"K:\Documents\Mesen2\LuaScriptData\spc_oficiales\p1")
NOCHE = Path(r"K:\Documents\Proyecto predeterminado\romtools\orig400.png")

# pan por CABLE del frame f10258: dx=-3 (xini=6->-3, xfin=241->-3, coinciden).
# A este pan ambos laterales de dobles caen en pantalla, asi que la
# separacion es medible sin recortes ni suposiciones.
PAN_X = -3
CENTRO_MUNDO = 126.5  # el de la noche (orig400), referencia de camera.gd


def sep_formula(y: int) -> int:
    """la separacion de dobles que dibuja el clon (camera.gd)."""
    return 209 + 2 * int(np.floor((y - 127) / 10))


def laterales(a, y, thr=200):
    """(izq, der) de la linea de dobles en la fila y; blancos >= thr."""
    row = a[y].astype(int)
    msk = (row[:, 0] >= thr) & (row[:, 1] >= thr) & (row[:, 2] >= thr)
    idx = np.where(msk)[0]
    if len(idx) < 2:
        return None
    return int(idx[0]), int(idx[-1])


frame = next(EST.glob("of_k1_f10258_*.png"))
est = np.asarray(Image.open(frame).convert("RGB"))
noc = np.asarray(Image.open(NOCHE).convert("RGB"))

print("f10258 (estadio, pan cable -3)  vs  formula del clon")
print("fila | estadio(iz,der,sep) | formula | err_sep | err_centro")
ok = True
for y in [130, 140, 150, 160, 170, 180, 190, 195, 200, 202]:
    lat = laterales(est, y)
    if not lat:
        continue
    iz, der = lat
    sep = der - iz
    centro = (iz + der) / 2.0
    err_sep = sep - sep_formula(y)
    err_centro = centro - (CENTRO_MUNDO + PAN_X)
    if abs(err_sep) > 0 or abs(err_centro) > 0.5:
        ok = False
    print("%4d | (%3d,%3d,%3d)      | %3d    | %+d      | %+.1f"
          % (y, iz, der, sep, sep_formula(y), err_sep, err_centro))

# contraste: la noche (orig400, pan 0) debe seguir la MISMA formula.
print("\nnoche orig400 (pan 0) contra la misma formula:")
for y in [130, 150, 170, 190, 200]:
    lat = laterales(noc, y, thr=135)
    if not lat:
        continue
    iz, der = lat
    print("%4d | sep %3d | formula %3d | err %+d"
          % (y, der - iz, sep_formula(y), (der - iz) - sep_formula(y)))

print("\n#3 => %s"
      % ("NO-ISSUE: la estadio comparte la proyeccion (err_sep=0, centro=126.5)."
         if ok else "REVISAR: hay desvio real de la estadio."))

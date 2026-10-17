# -*- coding: utf-8 -*-
# gate_hud_texto.py - Puerta pixel del HUD nativo (marcador + subrayada).
#
# Compara capturas del clon hechas con --marcador + --panfuerza (los paneos
# medidos de panos.csv para cada frame) contra los natives del probe:
#     t00150 "30 / 0"  <- --captura=150  --panfuerza=-15:0 --marcador=2:0
#     t00750 "40 / 0"  <- --captura=750  --panfuerza=1:0  --marcador=3:0
#     t01220 "40 / 15" <- --captura=1220 --panfuerza=1:0  --marcador=3:1
#
# Metricas (medir, no suponer):
#   * fidelidad: % de pixeles de TEXTO (blanco 231,231,231 / sombra 41,0,0
#     en filas 7..21) y de SUBRAYADA (los 5 spans medidos) del native que el
#     clon reproduce con RGB identico.  Puerta: >= 99%.
#   * tinta extra: pixeles de texto del clon donde el native no lo tiene
#     (texto desplazado, de mas o doblado).  Puerta: 0.
#   * contexto: igualdad en la region filas 5..30 cols 0..100 (cesped y
#     eventos: informativo, NO es puerta porque pelota/jugadores difieren).
#
# Uso: python gate_hud_texto.py   (sola, desde romtools/)
from pathlib import Path
import sys

import numpy as np
from PIL import Image

M7 = Path(r"K:\Documents\Mesen2\LuaScriptData\m7probe")
CAP = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")

BLANCO = (231, 231, 231)
SOMBRA = (41, 0, 0)
# subrayada medida en los tres natives: (fila, x0, x1)
SUB = [(23, 11, 84), (24, 10, 85), (25, 9, 86), (26, 8, 87), (27, 8, 87)]

CASOS = [
    ("cap_t150.png", 150, "30 / 0"),
    ("cap_t750.png", 750, "40 / 0"),
    ("cap_t1220.png", 1220, "40 / 15"),
]


def cargar_native(n):
    return np.asarray(Image.open(M7 / ("t%05d.png" % n)).convert("RGB"))


def cargar_cap(nombre):
    im = Image.open(CAP / nombre).convert("RGB")
    return np.asarray(im.resize((256, 224), Image.NEAREST))


def mascara_texto(nat):
    """Pixeles que el native dedica al HUD: texto blanco/sombra en filas
    7..22 cols 8..95 (la 22 es el borde de la sombra), mas TODAS las
    celdas de los spans de la subrayada."""
    m = np.zeros(nat.shape[:2], bool)
    banda = nat[7:23, 8:96]
    m[7:23, 8:96] = (np.all(banda == np.array(BLANCO), axis=-1)
                     | np.all(banda == np.array(SOMBRA), axis=-1))
    for fila, x0, x1 in SUB:
        m[fila, x0:x1 + 1] = True
    return m


def main():
    ok = True
    for cap_nom, frame, texto in CASOS:
        ruta = CAP / cap_nom
        if not ruta.exists():
            print("FALLA  falta la captura %s (ver la cabecera)" % cap_nom)
            ok = False
            continue
        nat = cargar_native(frame)
        clo = cargar_cap(cap_nom)
        m = mascara_texto(nat)
        total = int(m.sum())
        iguales = int((np.all(clo == nat, axis=-1) & m).sum())
        fid = 100.0 * iguales / total if total else 0.0
        m_clo = mascara_texto(clo)
        extra = int((m_clo & ~m).sum())
        reg = np.zeros(nat.shape[:2], bool)
        reg[5:31, 0:101] = True
        ctx = 100.0 * int((np.all(clo == nat, axis=-1) & reg).sum()) / int(reg.sum())
        bueno = fid >= 99.0 and extra == 0
        if not bueno:
            ok = False
        print("%s frame %5d  %-8s  texto %3d px: fidelidad %6.2f%%  "
              "tinta extra %d px  contexto %6.2f%%"
              % ("OK     " if bueno else "FALLA  ",
                 frame, texto, total, fid, extra, ctx))
    print("PUERTA HUD:", "TODO CORRECTO" if ok else "HAY FALLOS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

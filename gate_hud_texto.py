# -*- coding: utf-8 -*-
# gate_hud_texto.py - Puerta pixel del HUD nativo (marcador + subrayada).
#
# Compara capturas del clon hechas con --marcador + --panfuerza (los paneos
# medidos de panos.csv para cada frame) contra los natives del probe:
#     t00150 "30 / 0"  <- --captura=150  --panfuerza=-15:0 --marcador=2:0
#     t00750 "40 / 0"  <- --captura=750  --panfuerza=1:0  --marcador=3:0
#     t01220 "40 / 15" <- --captura=1220 --panfuerza=1:0  --marcador=3:1
#     s56998 "DEUCE"    <- --captura=150  --marcador=3:3   (sin panfuerza)
#     s57918 "40 / Adv" <- --captura=150  --marcador=3:4   (sin panfuerza)
#     s70115 "Adv / 40" <- --captura=150  --marcador=4:3   (sin panfuerza)
#     l01829 "FINAL SET" <- --captura=350 --llamada="FINAL SET" --sinpaneo
#     buf_4848 "NET"     <- --captura=350 --llamada=NET --sinpaneo
#     buf_5600 "OUT"     <- --captura=350 --llamada=OUT --sinpaneo
#   Los dos ultimos (banda MEDIA de llamadas, filas 111..134) usan como
#   native el framebuffer FL15 del demo (fl15_pantalla/png/buf_*.png),
#   donde el LAYER de VRAM renderizado coincide IoU=1.000 (fase 5c de
#   exporta_fuente_hud.py).  Solo se compara la tinta medida: texto
#   blanco/sombra en la bbox 111..126 x 106..151 y su subrayada propia
#   en 127..131 (el resto de escena difiere: camara del demo vs clon).
# OJO: SIN --headless (con el renderer dummy se cuelga antes de guardar).
# OJO2: --llamada lleva espacio; en PowerShell hay que entrecomillarlo
#       entero o PowerShell lo parte y llega "FINAL".
#
# Metricas (medir, no suponer):
#   * fidelidad: % de pixeles de TEXTO (blanco 231,231,231 / sombra 41,0,0
#     en filas 7..22) y de SUBRAYADA (los 5 spans medidos) del native que el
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

M7 = Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe")
FL15 = Path(r"R:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
CAP = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")

BLANCO = (231, 231, 231)
SOMBRA = (41, 0, 0)
# subrayada medida en los tres natives: (fila, x0, x1)
SUB = [(23, 11, 84), (24, 10, 85), (25, 9, 86), (26, 8, 87), (27, 8, 87)]

CASOS = [
    ("cap_t150.png", "t", 150, "30 / 0"),
    ("cap_t750.png", "t", 750, "40 / 0"),
    ("cap_t1220.png", "t", 1220, "40 / 15"),
    # natives de BUFFER (volcados de sonda_marcador, etiquetados por WRAM):
    # el compuesto DEUCE (grupo identico f56998/f60491/f61722) y el
    # compuesto "Adv" (grupo f57918/f61118/f61200).  Sin panfuerza: el
    # contexto de la cancha no ha de cuadrar, solo el texto.
    ("cap_s56998.png", "s", 56998, "DEUCE"),
    ("cap_s57918.png", "s", 57918, "40 / Adv"),
    # s70115 "Adv / 40": la variante izquierda de la ventaja.  El frame
    # tiene basura fuera de la banda (cols > 96), pero el texto es limpio
    # y el bloque "Adv" izquierdo (prediccion del modelo: x0=10) cuadra
    # al 100% con el clon.
    ("cap_s70115.png", "s", 70115, "Adv / 40"),
    # llamada del arbitro (cosecha larga: 7 frames votados, compuesto
    # + subrayada propia medidos en la fase 5b del extractor).
    ("cap_l01829.png", "l", 1829, "FINAL SET"),
    # llamadas de la banda MEDIA (fase 5c): el native es el framebuffer
    # FL15 del demo; el texto esta medido del LAYER en VRAM y verificado
    # IoU=1.000 contra este mismo framebuffer.
    ("cap_llam_NET.png", "m", 4848, "NET"),
    ("cap_llam_OUT.png", "m", 5600, "OUT"),
]

# subrayada de la llamada FINAL SET medida (x0 del texto = 67): filas
# 191..195, negro/gris/violeta/violeta/negro con el escalonado +-3.
SUB_L = [(191, 67, 188), (192, 66, 189), (193, 65, 190), (194, 64, 191),
         (195, 64, 191)]

# subrayada de las llamadas medias NET/OUT (x0 del texto = 106, base
# 111): filas 127..131, mismos 5 colores con escalonado +-2.
SUB_M = [(127, 107, 148), (128, 106, 149), (129, 105, 150), (130, 104, 151),
         (131, 104, 151)]
# bbox del texto de la banda media (medida del LAYER: 106..151 x
# 111..126, la sombra ya esta dentro)
Caja_M = (111, 127, 106, 152)


def cargar_native(pref, n):
    if pref == "m":
        # framebuffer FL15 del demo (256x224 ya)
        return np.asarray(Image.open(FL15 / ("buf_%d.png" % n)).convert("RGB"))
    return np.asarray(Image.open(M7 / ("%s%05d.png" % (pref, n))).convert("RGB"))


def cargar_cap(nombre):
    im = Image.open(CAP / nombre).convert("RGB")
    return np.asarray(im.resize((256, 224), Image.NEAREST))


def mascara_texto(nat, pref="t"):
    """Pixeles que el native dedica al HUD.  Marcador: texto blanco/
    sombra en filas 7..22 cols 8..95 (la 22 es el borde de la sombra),
    mas TODAS las celdas de los spans de la subrayada.  Llamada: el
    bbox medido del texto (filas 175..190, cols 67..188; la sombra
    baja a 190 y corre +1,+1) mas las celdas de su subrayada propia."""
    m = np.zeros(nat.shape[:2], bool)
    if pref == "m":
        # banda media: la bbox medida del texto (blanco/sombra) mas las
        # 5 filas de su subrayada propia
        y0, y1, x0, x1 = Caja_M
        banda = nat[y0:y1, x0:x1]
        m[y0:y1, x0:x1] = (np.all(banda == np.array(BLANCO), axis=-1)
                           | np.all(banda == np.array(SOMBRA), axis=-1))
        for fila, a, z in SUB_M:
            m[fila, a:z + 1] = True
        return m
    if pref == "l":
        banda = nat[175:191, 67:189]
        m[175:191, 67:189] = (np.all(banda == np.array(BLANCO), axis=-1)
                              | np.all(banda == np.array(SOMBRA), axis=-1))
        for fila, x0, x1 in SUB_L:
            m[fila, x0:x1 + 1] = True
        return m
    banda = nat[7:23, 8:96]
    m[7:23, 8:96] = (np.all(banda == np.array(BLANCO), axis=-1)
                     | np.all(banda == np.array(SOMBRA), axis=-1))
    for fila, x0, x1 in SUB:
        m[fila, x0:x1 + 1] = True
    return m


def sombra_familia(a):
    """Pixeles de la familia de la sombra del HUD (41,0,0 +- tolerancia).
    La escena del clon (cesped, pelota, jugadores) no la produce, asi
    que sirve para medir tinta extra en bandas con escena de por medio
    (la de las llamadas)."""
    return ((a[:, :, 0] >= 25) & (a[:, :, 0] <= 60)
            & (a[:, :, 1] <= 35) & (a[:, :, 2] <= 35))


def main():
    ok = True
    for cap_nom, pref, frame, texto in CASOS:
        ruta = CAP / cap_nom
        if not ruta.exists():
            print("FALLA  falta la captura %s (ver la cabecera)" % cap_nom)
            ok = False
            continue
        nat = cargar_native(pref, frame)
        clo = cargar_cap(cap_nom)
        m = mascara_texto(nat, pref)
        total = int(m.sum())
        iguales = int((np.all(clo == nat, axis=-1) & m).sum())
        fid = 100.0 * iguales / total if total else 0.0
        if pref == "l":
            # en la banda de la llamada la escena del clon (pelota,
            # jugadores) puede meter blancos: la tinta extra se mide
            # solo con la sombra, que la escena nunca produce
            extra = int((sombra_familia(clo) & ~m).sum())
        elif pref == "m":
            # igual que en "l" (sombra, no blanco), pero acotado a la
            # vecindad de la llamada: la escena del demo y la del clon
            # difieren en el resto de la pantalla
            zona = np.zeros(nat.shape[:2], bool)
            zona[111:132, 100:158] = True
            extra = int((sombra_familia(clo) & zona & ~m).sum())
        else:
            m_clo = mascara_texto(clo, pref)
            extra = int((m_clo & ~m).sum())
        reg = np.zeros(nat.shape[:2], bool)
        if pref == "l":
            reg[172:198, :] = True
        elif pref == "m":
            reg[105:140, 96:164] = True
        else:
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

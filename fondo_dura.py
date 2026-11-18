"""fondo_dura.py - Extrae el fondo ESTATICO de la pista `dura` (con publico).

Las 1801 capturas consecutivas del emulador (R:\\Documents\\Mesen2\\LuaScriptData
\\\\captura, f2600..f4400) son de la pista `dura`: COLORES['dura'] = (90,132,115)
dentro y (173,140,115) fuera, y esos son los dos colores dominantes del frame.

Este script responde dos preguntas midiendo, sin suponer:
  1. ¿El fondo (filas 0..48, la grada) panea con la camara o es estatico?
  2. Si es estatico, ¿cual es? Sale a salida/fondo_dura.png.

Ademas calcula, por frame, la mascara de objetos DINAMICOS (pelota y jugadores):
todo pixel que no coincide con el fondo estatico.
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CAPTURA = r"R:\Documents\Mesen2\LuaScriptData\captura"
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")


def cargar(n: int) -> np.ndarray:
    return np.array(Image.open(os.path.join(CAPTURA, f"f{n}.png")).convert("RGB")).astype(np.int16)


def mejor_desplazamiento(a: np.ndarray, b: np.ndarray, y0=0, y1=49,
                         rango=20) -> tuple[int, int, int]:
    """(dx, dy, media_abs) que mejor alinea b sobre a, en las filas y0..y1."""
    mejor = (0, 0, 1 << 30)
    for dy in range(-2, 3):
        for dx in range(-rango, rango + 1):
            ay0, ay1 = y0 + max(dy, 0), y1 + min(dy, 0)
            by0, by1 = y0 + max(-dy, 0), y1 + min(-dy, 0)
            ax0, ax1 = max(dx, 0), 256 + min(dx, 0)
            bx0, bx1 = max(-dx, 0), 256 + min(-dx, 0)
            if ay1 - ay0 <= 0 or ax1 - ax0 <= 0:
                continue
            d = float(np.mean(np.abs(a[ay0:ay1, ax0:ax1] - b[by0:by1, bx0:bx1])))
            if d < mejor[2]:
                mejor = (dx, dy, int(d))
    return mejor


def main() -> None:
    os.makedirs(SALIDA, exist_ok=True)
    frames = sorted(int(f[1:-4]) for f in os.listdir(CAPTURA)
                    if f.startswith("f") and f.endswith(".png"))
    print(f"capturas: {len(frames)}  ({frames[0]}..{frames[-1]})")

    a0 = cargar(frames[0])
    print("\n1) ¿EL FONDO PANEA?")
    for n in (frames[1], frames[10], frames[100], frames[400], frames[-1]):
        an = cargar(n)
        dx, dy, d = mejor_desplazamiento(a0, an, 0, 49)
        print(f"   f{frames[0]} vs f{n}: mejor (dx={dx:+d}, dy={dy:+d}) "
              f"media={d}   sin mover={int(np.mean(np.abs(a0[0:49]-an[0:49])))}")

    # 2) Modo por pixel sobre una muestra: si el fondo es estatico, sale nitido.
    muestra = frames[::8]
    print(f"\n2) MODO POR PIXEL sobre {len(muestra)} frames")
    datos = [cargar(n).astype(np.uint8) for n in muestra]
    arr = np.stack(datos, axis=0)                     # (M, 224, 256, 3)
    # moda por posicion con un histograma de 24 bits comprimido a 15 bits
    # (5 bits por canal, que es lo que admite la paleta del SNES)
    claves = ((arr[..., 0] >> 3).astype(np.int32) << 10 |
              (arr[..., 1] >> 3).astype(np.int32) << 5 |
              (arr[..., 2] >> 3).astype(np.int32))
    moda_k = np.zeros((224, 256), dtype=np.int32)
    cuenta_moda = np.zeros((224, 256), dtype=np.int32)
    kmax = int(claves.max()) + 1
    for y in range(224):
        h = np.zeros((256, kmax), dtype=np.uint16)
        for i in range(claves.shape[0]):
            np.add.at(h, (np.arange(256), claves[i, y]), 1)
        moda_k[y] = np.argmax(h, axis=1)
        cuenta_moda[y] = h[np.arange(256), moda_k[y]]
    # se devuelve la clave 15 bits a RGB555 expandido
    r = ((moda_k >> 10) & 31).astype(np.uint8)
    g = ((moda_k >> 5) & 31).astype(np.uint8)
    b = (moda_k & 31).astype(np.uint8)
    moda = ((r << 3) | (r >> 2)).astype(np.uint8)[..., None] * np.array([1, 0, 0], np.uint8) \
        + ((g << 3) | (g >> 2)).astype(np.uint8)[..., None] * np.array([0, 1, 0], np.uint8) \
        + ((b << 3) | (b >> 2)).astype(np.uint8)[..., None] * np.array([0, 0, 1], np.uint8)
    frac = float(np.mean(cuenta_moda >= max(3, len(muestra) // 4)))
    print(f"   pixeles con la moda dominante (>= {max(3, len(muestra)//4)} "
          f"de {len(muestra)} muestras): {frac*100:.1f} %")
    print(f"   filas 0..48   : {float(np.mean(cuenta_moda[0:49] >= max(3, len(muestra)//4)))*100:.1f} %")
    print(f"   filas 49..223 : {float(np.mean(cuenta_moda[49:] >= max(3, len(muestra)//4)))*100:.1f} %")
    Image.fromarray(moda).save(os.path.join(SALIDA, "fondo_dura.png"))
    print("   -> salida/fondo_dura.png")

    # 3) Diferencia de un frame concreto contra la moda: objetos dinamicos.
    for n in (frames[0], frames[400], frames[900]):
        im = cargar(n).astype(np.uint8)
        dif = np.any(im != moda, axis=2)
        print(f"\n   f{n}: {int(dif.sum())} px distintos del fondo "
              f"({int(dif[0:49].sum())} en filas 0..48)")


if __name__ == "__main__":
    main()

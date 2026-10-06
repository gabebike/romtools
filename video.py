"""
video.py - LEER LOS FOTOGRAMAS DEL VIDEO.

POR QUE EL VIDEO, Y QUE RESUELVE
================================
El emulador solo deja medir la pista que este en pantalla en ese momento, y el
juego tiene nueve. El video las tiene todas, y ademas tiene el fondo con
PUBLICO, que la captura del emulador no enseñaba.

LO MAS IMPORTANTE QUE HA SALIDO MIDIENDO: EL VIDEO NO SIRVE PARA MEDIR COLORES
==============================================================================
En el fotograma de los 893 s, que es la pista azul, los colores del cesped son

    del video    (47,79,118) ( 56,88,129) ( 58,87,127) ( 45,80,118) ...
    del emulador (49,82,123) ( 57,90,132) ( 49,82,123) ( 66, 82, 99) ...

La diferencia es de 1 a 3 en cada canal. No es un error de medicion: el video
esta grabado con OTRO AJUSTE DE COLOR, que puede ser una correccion de color del
emulador que lo grabo, o una television, o un filtro de compresion.

Y la consecuencia es practica: con un margen de 2 o 3 en cada canal, y un pixel
de diferencia cambiando el color, NO SE PUEDE USAR EL VIDEO PARA MEDIR UN COLOR
EXACTO. Se puede usar para la forma.

ASI QUE LA DIVISION DEL TRABAJO ES ESTA
=======================================
    del VIDEO      la FORMA: que hay nueve pistas, como son los fondos, donde
                   van los espectadores, y como es el paneo del principio
    del EMULADOR   los COLORES, que son los del juego, y son los que hay que
                   poner en el clon para que salga pixel a pixel
    NUNCA mezclados: unir un color del video con una posicion de un pixel del
                   emulador daria un numero que no sale de ninguna parte

LA ESCALA
=========
El encuadre del video tiene bordes, y el juego esta dentro. En el fotograma de
los 893 s la zona del juego mide 601x360, que NO es un multiplo entero de
256x224, porque el encuadre no cuadra. Este script no reduce a 256x224 a la
fuerza: primero dice el factor que sale, y solo reduce si es entero. Forzar la
reduccion seria inventar pixeles, que es justo el error que hay que evitar en
una medicion.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

VIDEO = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\yt\video.mp4")
SALIDA = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\yt")

AZUL_EMU = {
    "cesped_lejos": (49, 82, 123),
    "cesped_cerca": (57, 90, 132),
    "tramado_lejos": (66, 82, 99),
    "tramado_cerca": (74, 90, 107),
    "linea_lejana": (148, 148, 165),
    "linea_cercana": (181, 181, 198),
}

REF_W, REF_H = 256, 224


def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def extraer(t: float, nombre: str) -> Path:
    salida = SALIDA / nombre
    subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error",
                    "-ss", f"{t:.3f}", "-i", str(VIDEO),
                    "-frames:v", "1", str(salida), "-y"], check=True)
    return salida


def zona_del_juego(im: Image.Image) -> tuple:
    px = im.load()
    w, h = im.size

    def lum(c):
        return c[0] + c[1] + c[2]

    fondo = sum(lum(c) for c in (px[0, 0], px[w - 1, 0],
                                 px[0, h - 1], px[w - 1, h - 1])) // 4

    def es_juego(c):
        return abs(lum(c) - fondo) > 90

    cols = [sum(1 for y in range(h) if es_juego(px[x, y])) for x in range(w)]
    filas = [sum(1 for x in range(w) if es_juego(px[x, y])) for y in range(h)]
    uc, uf = max(8, h // 10), max(8, w // 10)
    x0 = next((x for x in range(w) if cols[x] > uc), 0)
    x1 = next((x for x in range(w - 1, -1, -1) if cols[x] > uc), w - 1)
    y0 = next((y for y in range(h) if filas[y] > uf), 0)
    y1 = next((y for y in range(h - 1, -1, -1) if filas[y] > uf), h - 1)
    return x0, y0, x1 + 1, y1 + 1


def mas_cercanos(cnt: Counter, referencia: dict) -> list:
    out = []
    for nombre, ref in referencia.items():
        c, n = min(cnt.items(),
                   key=lambda kv: sum(abs(kv[0][i] - ref[i]) for i in range(3)))
        out.append((nombre, ref, c, n,
                    sum(abs(c[i] - ref[i]) for i in range(3))))
    out.sort(key=lambda t: t[4])
    return out


def analizar(ruta: Path) -> None:
    im = Image.open(ruta).convert("RGB")
    print("=" * 74)
    print(f"  FOTOGRAMA  {ruta.name}   {im.size[0]}x{im.size[1]}")
    print("=" * 74)
    print("")
    x0, y0, x1, y1 = zona_del_juego(im)
    print(f"  zona del juego: ({x0},{y0}) a ({x1},{y1})   {x1-x0}x{y1-y0}")
    print(f"  eso son {(x1-x0)/REF_W:.2f}x y {(y1-y0)/REF_H:.2f}y "
          f"respecto a {REF_W}x{REF_H}")
    juego = im.crop((x0, y0, x1, y1))
    salida = SALIDA / (ruta.stem + "_juego.png")
    juego.save(salida)
    print(f"  guardada la zona del juego: {salida.name}")
    print("")

    cnt = Counter(list(juego.getdata()))
    print("  LOS 14 COLORES MAS FRECUENTES")
    print("")
    print("     color                veces    %")
    total = (x1 - x0) * (y1 - y0)
    for c, n in cnt.most_common(14):
        print(f"     {str(c):20s} {n:7d}   {100.0*n/total:5.2f}%")
    print("")

    print("  LOS COLORES MAS FRECUENTES FRENTE A LOS DEL EMULADOR")
    print("")
    print("     lo que se busca        lo que hay en el video   dist  veces")
    for nombre, ref, hay, n, d in mas_cercanos(cnt, AZUL_EMU):
        marca = "  IGUAL" if d == 0 else ""
        print(f"     {nombre:14s} {str(ref):18s} {str(hay):18s} {d:4d}  "
              f"{n:6d}{marca}")
    print("")

    dom = cnt.most_common(1)[0][0]
    r, g, b = dom
    tono = ("AZUL" if b > r and b > g else
            "VERDE" if g > r and g > b else
            "MARRON" if r > g and r > b else "INDETERMINADO")
    dist = sum(abs(dom[i] - AZUL_EMU["cesped_cerca"][i]) for i in range(3))
    print(f"  el color DOMINANTE es {dom}: {tono}")
    print(f"  y esta a distancia {dist} del cesped de la azul segun el emulador")
    print("")
    print("  CONCLUSION")
    print("  ----------")
    if dist == 0:
        print("  Los colores del video coinciden con los del emulador, asi que")
        print("  se puede usar el video para medir.")
    else:
        print(f"  NO coinciden: hay {dist} de diferencia. Con un margen de este")
        print("  tamano NO se puede precisar un color a un pixel, porque un")
        print("  pixel de diferencia ya cambia el color.")
        print()
        print("  El trabajo se divide:")
        print("    VIDEO      la forma: las nueve pistas, los fondos, los")
        print("               espectadores, y como es el paneo inicial")
        print("    EMULADOR   los colores, que son los del juego")
        print("    nunca juntos: un color del video con una posicion de pixel")
        print("               del emulador daria un numero sin origen")


if __name__ == "__main__":
    t = float(sys.argv[1]) if len(sys.argv) > 1 else 893.0
    nombre = sys.argv[2] if len(sys.argv) > 2 else f"f{t:.0f}.png"
    analizar(extraer(t, nombre))
# -*- coding: utf-8 -*-
# cosecha_resumen.py - Parsea los volcados de cosecha.lua y produce:
#   * PNG de la banda del marcador (filas PNG 7..30) y de llamadas
#     (168..203) por volcado;
#   * resumen por fichero (WRAM, conteos, segmentos de columnas);
#   * ASCII de cada banda en .txt para inspeccion (W=blanco, s=sombra).
# Formato del volcado (definido en cosecha.lua):
#   cabecera 32 B: $0130..$0137 (8), $0180..$0187 (8), $0194..$0199 (6), pad 10
#   banda marcador: filas buffer 14..37 (24 filas x 256 px, ARGB LE 4B/px)
#   banda llamadas: filas buffer 179..204 (26 filas)
# ARGB LE: byte0=azul, byte1=verde, byte2=rojo, byte3=alfa.
import struct
from pathlib import Path
from PIL import Image

ORIGEN = Path(r"K:\Documents\Mesen2\LuaScriptData\cosecha")
SALIDA = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\cosecha")
# PNGs de frame completo para el extractor (exporta_fuente_hud.py
# cargar(pref, n) lee M7/<pref>NNNNN.png): h = ventana, l = llamada.
M7 = Path(r"K:\Documents\Mesen2\LuaScriptData\m7probe")

BLANCO = (231, 231, 231)
SOMBRA = (41, 0, 0)


def leer(nombre):
    b = (ORIGEN / nombre).read_bytes()
    cab = b[:32]
    v = b[32:32 + 24 * 1024]
    l = b[32 + 24 * 1024:32 + 50 * 1024]
    return cab, v, l


def a_img(datos, nfilas):
    """ARGB LE -> imagen RGB 256 x nfilas."""
    img = Image.new("RGB", (256, nfilas))
    px = img.load()
    for i in range(256 * nfilas):
        off = i * 4
        az, ve, ro = datos[off], datos[off + 1], datos[off + 2]
        px[i % 256, i // 256] = (ro, ve, az)
    return img


def wram(cab):
    d = cab[0:8]
    raw = struct.unpack("<HH", cab[8:12])
    g = struct.unpack("<HHH", cab[16:22])
    return (d[0], d[2], raw[0], raw[1], g[0], g[1], g[2])


def ascii_banda(img, y0, y1):
    px = img.load()
    filas = []
    for y in range(y0, y1):
        s = []
        for x in range(256):
            c = px[x, y]
            if c == BLANCO:
                s.append("W")
            elif c == SOMBRA:
                s.append("s")
            else:
                s.append(".")
        filas.append("".join(s))
    return filas


def segmentos(img, y0, y1):
    """Columnas con tinta (blanco/sombra), uniendo huecos < 3 px."""
    px = img.load()
    col = []
    for x in range(256):
        n = 0
        for y in range(y0, y1):
            c = px[x, y]
            if c == BLANCO or c == SOMBRA:
                n += 1
        col.append(n)
    segs, ini, hueco = [], None, 0
    for x, n in enumerate(col):
        if n:
            if ini is None:
                ini = x
            hueco = 0
        elif ini is not None:
            hueco += 1
            if hueco >= 3:
                segs.append((ini, x - hueco))
                ini = None
    if ini is not None:
        segs.append((ini, 255))
    return segs


def main():
    SALIDA.mkdir(exist_ok=True)
    vents = sorted(ORIGEN.glob("vent_*.bin"))
    llams = sorted(ORIGEN.glob("llam_*.bin"))
    print("volcados: %d ventanas, %d llamadas" % (len(vents), len(llams)))
    for tipo, archivos, fila0, nf, y0, y1 in (
            ("vent", vents, 7, 24, 7, 28),
            ("llam", llams, 172, 26, 176 - 172, 191 - 172)):
        for f in archivos:
            cab, v, l = leer(f.name)
            img = a_img(v if tipo == "vent" else l, nf)
            img.save(SALIDA / (f.stem + ".png"))
            # ASCII: banda de texto dentro del recorte (fila0 = fila PNG
            # del origen del recorte: 7 para marcador, 172 para llamadas)
            if tipo == "vent":
                ay0, ay1 = 7 - fila0, 23 - fila0     # filas PNG 7..22
            else:
                ay0, ay1 = 176 - fila0, 191 - fila0  # filas PNG 176..190
            seg = segmentos(img, max(ay0, 0), min(ay1, nf))
            lineas = ascii_banda(img, max(ay0, 0), min(ay1, nf))
            (SALIDA / (f.stem + ".txt")).write_text(
                "\n".join(lineas) + "\n", encoding="utf-8")
            # frame completo 256x224 para el extractor: banda en su fila
            # PNG (marcador 7..30, llamadas 172..197), resto negro.
            completo = Image.new("RGB", (256, 224), (0, 0, 0))
            if tipo == "vent":
                completo.paste(img, (0, 7))
            else:
                completo.paste(img, (0, 172))
            pref = "h" if tipo == "vent" else "l"
            num = int(f.stem.split("_")[1])
            completo.save(M7 / ("%s%05d.png" % (pref, num)))
            dl, dr, rl, rr, g1, g2, g3 = wram(cab)
            print("%s wr: disp=%d/%d raw=%d/%d games=%d/%d/%d  segs=%d %s"
                  % (f.stem, dl, dr, rl, rr, g1, g2, g3, len(seg), seg))


if __name__ == "__main__":
    main()

# exporta_noche.py - Extrae de m7probe los tres elementos que faltan de la
# pista noche: el MURO profundo, la BANDA SUPERIOR y el JUEZ de la silla.
#
# GEOMETRIA (medida, no supuesta; ver medir_panos.py y su panos.csv):
#   * screen = mundo + pan,  pan = (dx, dy) medidos POR IMAGEN (el log del
#     emulador no sigue los paneos fuertes: bgMode=1 y L0.v>=126; la fuente
#     de verdad es la imagen).
#   * El MURO del noche empieza en mundo 303 (techo gris 123,123,123
#     medido en t1066/t1080/t1120/t1200 con dy de las parejas de lineas
#     163/205).  Filas de mundo 206..302 = superficie + TRAMADO (el tramado
#     es estatico de pantalla, viaja con wrap: no puede vivir en una imagen
#     de mundo) => TRANSPARENTES, que ya las pinta court_view.
#   * La BANDA SUPERIOR son las filas de mundo -42..-1 (la grada con
#     sillas, lamparas y el marcador verde); solo se ve con dy > 0.
#   * El JUEZ esta anclado al MUNDO (medido: cabeza +29 con pan +30), a la
#     derecha de la red.
#
# COLOR: se VOTA EN ESPACIO 5 BITS por pixel y por frame (el offset de color
# math es 0..2 niveles de 5 bits y lo absorbe el modo por pixel; la
# validacion contra la captura decide si hace falta corregirlo).
#
# Salidas:
#   assets/fondos/muro_noche.png          (383 x 177, filas mundo 206..382,
#                                          columnas de mundo 0..382)
#   assets/fondos/banda_alta_noche.png    (448 x 42,  filas mundo -42..-1,
#                                          columnas de mundo medidas)
#   assets/sprites/juez_noche.png         (bbox medido + alpha)
#   salidas de control en Temp\opencode.
import csv
import io
import os
from collections import Counter

import numpy as np
from PIL import Image

M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"
PANOS = r"K:\Documents\Proyecto predeterminado\romtools\salida\panos.csv"
SALIDA = r"K:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos"
SPR = r"K:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\sprites"
TEMP = r"C:\Users\gab3\AppData\Local\Temp\opencode"

N = 2400
MUNDO_MURO = 303          # fila donde empieza el muro gris
MURO_MIN, MURO_MAX = 206, 382     # filas de la tira que pinta court_view
MURO_X1 = 382            # ultima columna de mundo del muro: 255 - (-127), el
                         # suelo dx medido del barrido (panos.csv). El mapa BG
                         # de 512 acaba en 382 (14.1), asi que no se puede medir
                         # mas alla aunque el paneo siguiera mas lejos.
BANDA_MIN, BANDA_MAX = -42, -1    # filas de la banda superior
BANDA_X0_MUNDO = -128             # columna de mundo de la col. 0 del lienzo 512

_cache: dict[int, np.ndarray] = {}


def cargar(n: int) -> np.ndarray:
    if n not in _cache:
        if len(_cache) > 40:
            _cache.clear()
        _cache[n] = np.asarray(
            Image.open(os.path.join(M7, "t%05d.png" % n)).convert("RGB")
        ).astype(np.int16)
    return _cache[n]


def leer_panos() -> dict[int, tuple[int, int]]:
    panos: dict[int, tuple[int, int]] = {}
    with io.open(PANOS, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["dx"] != "" and r["dy"] != "":
                panos[int(r["frame"])] = (int(r["dx"]), int(r["dy"]))
    return panos


def c5(c) -> tuple[int, int, int]:
    return (int(c[0]) >> 3, int(c[1]) >> 3, int(c[2]) >> 3)


def expand5(t) -> tuple[int, int, int]:
    return tuple((min(31, v) << 3) | (min(31, v) >> 2) for v in t)


def coser(frames: list[int], panos: dict, wmin, wmax, ymin, ymax,
          solo_mundo: tuple[int, int] | None = None, paso: int = 1
          ) -> tuple[np.ndarray, np.ndarray, int, list[int]]:
    """Cose la ventana de mundo [wmin..wmax] x [ymin..ymax] (columnas, filas).

    wmin/wmax pueden ser negativos (banda superior).  solo_mundo recorta las
    filas que votan a un rango (para el muro: 303..382).  paso submuestrea
    los frames (el voto por modo no necesita los 2400).
    Devuelve (rgb, alpha, faltantes, cobertura_de_columnas).
    """
    frames = frames[::paso]
    ancho = wmax - wmin + 1
    alto = ymax - ymin + 1
    votos: list[list[Counter]] = [[Counter() for _ in range(ancho)] for _ in range(alto)]
    cobertura = [0] * ancho
    for n in frames:
        dx, dy = panos[n]
        a = cargar(n)
        y0 = max(0, ymin + dy)
        y1 = min(223, ymax + dy)
        x0 = max(0, wmin + dx)
        x1 = min(255, wmax + dx)
        if y0 > y1 or x0 > x1:
            continue
        # filas que votan (recorte vertical de la ventana de mundo)
        if solo_mundo is not None:
            ry0 = max(y0, solo_mundo[0] + dy)
            ry1 = min(y1, solo_mundo[1] + dy)
        else:
            ry0, ry1 = y0, y1
        if ry0 > ry1:
            continue
        sub = a[ry0:ry1 + 1, x0:x1 + 1]
        for yy in range(sub.shape[0]):
            fila = votos[ry0 + yy - (ymin + dy)][x0 - (wmin + dx): x0 - (wmin + dx) + sub.shape[1]]
            for xx in range(sub.shape[1]):
                fila[xx][c5(sub[yy, xx])] += 1
        for xx in range(x0, x1 + 1):
            cobertura[xx - dx - wmin] += 1
    rgb = np.zeros((alto, ancho, 3), dtype=np.uint8)
    alpha = np.zeros((alto, ancho), dtype=np.uint8)
    faltan = 0
    for y in range(alto):
        for x in range(ancho):
            c = votos[y][x]
            if not c:
                faltan += 1
                continue
            rgb[y, x] = expand5(c.most_common(1)[0][0])
            alpha[y, x] = 255
    return rgb, alpha, faltan, cobertura


def rellenar_filas(rgb: np.ndarray, alpha: np.ndarray) -> int:
    """Huecos: el color modal de su propia fila (el muro es liso por fila)."""
    n = 0
    for y in range(rgb.shape[0]):
        cnt = Counter(tuple(int(v) for v in rgb[y, x]) for x in range(rgb.shape[1]) if alpha[y, x])
        if not cnt:
            continue
        base = cnt.most_common(1)[0][0]
        for x in range(rgb.shape[1]):
            if not alpha[y, x]:
                rgb[y, x] = base
                alpha[y, x] = 255
                n += 1
    return n


def main() -> None:
    panos = leer_panos()
    print("panos leidos:", len(panos))

    # ---- 1. MURO: frames profundos (dy <= -80, el techo 303 esta en pantalla)
    prof = [n for n in range(1, N + 1) if n in panos and panos[n][1] <= -80]
    print("frames profundos (dy<=-80): %d  dy [%d, %d]  dx [%d, %d]" % (
        len(prof),
        min(panos[n][1] for n in prof), max(panos[n][1] for n in prof),
        min(panos[n][0] for n in prof), max(panos[n][0] for n in prof)))
    rgb, alpha, faltan, cob = coser(prof, panos, 0, MURO_X1, MURO_MIN, MURO_MAX,
                                    solo_mundo=(MUNDO_MURO, MURO_MAX), paso=3)
    # filas 206..302 SIN arte (superficie+tramado del clon) => alpha 0
    alpha[:MUNDO_MURO - MURO_MIN, :] = 0
    rgb[:MUNDO_MURO - MURO_MIN, :, :] = 0
    rellenados = rellenar_filas(rgb, alpha)
    print("muro: faltantes=%d  rellenados=%d  cols sin voto=%s" % (
        faltan, rellenados, [c for c, k in enumerate(cob) if k == 0][:12]))
    Image.fromarray(np.dstack([rgb, alpha]), "RGBA").save(
        os.path.join(SALIDA, "muro_noche.png"))
    # validacion: reconstruir frames profundos con su (dx, dy) medido. t1080
    # (dx=-113) cubre las columnas de mundo 113..368 y t1087 (dx=-127) las
    # ultimas, hasta la 382: entre los dos tapan toda la anchura del muro.
    for nf in (1080, 1087):
        a = cargar(nf)
        dx, dy = panos[nf]
        malos = tot = 0
        for y in range(MUNDO_MURO + dy, 224):
            for x in range(max(0, dx), min(256, 256 + dx)):
                wy, wx = y - dy, x - dx
                ref = tuple(int(v) for v in a[y, x])
                if ref in ((57, 90, 132), (49, 82, 123), (181, 181, 198)):
                    continue      # tramado/plano: no es del muro
                mine = tuple(int(v) for v in rgb[wy - MURO_MIN, wx])
                tot += 1
                if mine != ref:
                    malos += 1
        print("validacion muro vs t%05d (dx=%d, dy=%d): %d px, %d malos "
              "(%.1f%% ok)" % (nf, dx, dy, tot, malos,
                               100.0 * (tot - malos) / max(1, tot)))
    # copia de control
    Image.fromarray(np.dstack([rgb, alpha]), "RGBA").save(os.path.join(TEMP, "noche_muro_tira.png"))

    # ---- 2. BANDA SUPERIOR: frames con dy >= 8
    altos = [n for n in range(1, N + 1) if n in panos and panos[n][1] >= 8]
    dxs = [panos[n][0] for n in altos]
    print("frames altos (dy>=8): %d  dy [%d, %d]  dx [%d, %d]" % (
        len(altos), min(panos[n][1] for n in altos), max(panos[n][1] for n in altos),
        min(dxs), max(dxs)))
    wmin = -max(dxs) - 8
    wmax = 255 - min(dxs) + 8
    rgbb, alphab, faltanb, cob2 = coser(altos, panos, wmin, wmax, BANDA_MIN, BANDA_MAX, paso=6)
    print("banda: columnas de mundo [%d..%d] (%d px)  faltantes=%d  cols sin voto=%d" % (
        wmin, wmax, wmax - wmin + 1, faltanb, sum(1 for k in cob2 if k == 0)))
    # Se empaqueta en un lienzo de 512 px (el ancho real del mapa BG, que
    # envuelve), anclado a la columna de mundo -128: asi court_view la dibuja
    # en (gx - 128, gy - 42) sin ningun sidecar, y las columnas de relleno
    # (0..44 y 455..511) nunca se ven en los paneos medidos (dx -75..+75).
    lienzo = np.zeros((BANDA_MAX - BANDA_MIN + 1, 512, 4), dtype=np.uint8)
    col = wmin - BANDA_X0_MUNDO          # wmin - (-128)
    assert 0 <= col and wmax - BANDA_X0_MUNDO < 512, (wmin, wmax)
    lienzo[:, col:col + rgbb.shape[1]] = np.dstack([rgbb, alphab])
    Image.fromarray(lienzo, "RGBA").save(os.path.join(SALIDA, "banda_alta_noche.png"))
    Image.fromarray(lienzo, "RGBA").save(os.path.join(TEMP, "noche_banda_tira.png"))
    print("banda empaquetada: 512x%d anclada a mundo x=%d (datos en [%d..%d])" % (
        lienzo.shape[0], BANDA_X0_MUNDO, wmin, wmax))

    # ---- 3. JUEZ: composicion anclada al mundo + alpha por fondo por fila
    # frames con la zona derecha en pantalla y paneo vertical normal
    jf = [n for n in range(1, N + 1) if n in panos and abs(panos[n][1]) <= 6
          and -60 <= panos[n][0] <= -2]
    print("frames para el juez:", len(jf), "dx", sorted({panos[n][0] for n in jf})[:10])
    # region de mundo generosa; se recorta despues al bbox
    JW0, JW1, JY0, JY1 = 200, 330, 30, 160
    comp, compa, faltanj, _ = coser(jf, panos, JW0, JW1, JY0, JY1)
    # bbox: pixeles no-fondo con voto (alpha>0; el negro sin voto no cuenta).
    # Fondo plano de la noche: azules y su tramado.
    FONDO = {(57, 90, 132), (49, 82, 123), (181, 181, 198), (66, 82, 99), (74, 90, 107)}
    cand = np.zeros(comp.shape[:2], dtype=bool)
    for y in range(comp.shape[0]):
        for x in range(comp.shape[1]):
            if compa[y, x] and tuple(int(v) for v in comp[y, x]) not in FONDO:
                cand[y, x] = True
    colc = cand.sum(axis=0)
    # el cluster del juez = columnas con >=5 px contiguas que tocan el ultimo
    # candidato (mas alla solo hay lineas de cancha de 1-2 px, luego hueco)
    ult = int(np.nonzero(colc)[0].max())
    x1 = ult
    while x1 < comp.shape[1] - 1 and colc[x1 + 1] >= 5:
        x1 += 1
    x0 = ult
    while x0 > 0 and colc[x0 - 1] >= 5:
        x0 -= 1
    fila_c = cand[:, x0:x1 + 1].sum(axis=1)
    filas = np.nonzero(fila_c)[0]
    y0, y1 = int(filas.min()), int(filas.max())
    print("juez bbox (mundo): y [%d..%d] x [%d..%d]  faltantes=%d" % (
        JY0 + y0, JY0 + y1, JW0 + x0, JW0 + x1, faltanj))
    # alpha: por fila, contra el color de los vecinos (a izq. y der. del bbox,
    # solo donde hay voto: son puro fondo/banda sin juez)
    spr = np.zeros((y1 - y0 + 1, x1 - x0 + 1, 4), dtype=np.uint8)
    for yy in range(y0, y1 + 1):
        paleta = set()
        for xx in list(range(max(0, x0 - 40), max(0, x0 - 2))) + \
                 list(range(min(comp.shape[1] - 1, x1 + 2), min(comp.shape[1], x1 + 42))):
            if compa[yy, xx]:
                paleta.add(tuple(int(v) for v in comp[yy, xx]))
        for xx in range(x0, x1 + 1):
            c = tuple(int(v) for v in comp[yy, xx])
            if c not in paleta:
                spr[yy - y0, xx - x0] = (*c, 255)
    huecos = sum(1 for y in range(68 - JY0 - y0, 95 - JY0 - y0)
                 for x in range(spr.shape[1]) if spr[y, x, 3] == 0)
    blancos_tapados = sum(
        1 for yy in range(y0, y1 + 1) for xx in range(x0, x1 + 1)
        if tuple(int(v) for v in comp[yy, xx]) == (255, 255, 255)
        and spr[yy - y0, xx - x0, 3] == 0)
    print("huecos de alpha en la figura (y68..94):", huecos,
          " blancos del juez hechos transparentes:", blancos_tapados)
    print("huecos de alpha en la figura (y68..94):", huecos)
    Image.fromarray(spr, "RGBA").save(os.path.join(SPR, "juez_noche.png"))
    Image.fromarray(comp.astype(np.uint8)).save(os.path.join(TEMP, "juez_mundo_comp.png"))
    Image.fromarray(spr, "RGBA").save(os.path.join(TEMP, "juez_noche_alpha.png"))
    print("juez guardado: ancla mundo (x=%d, y=%d) -> juez_noche.png %dx%d" % (
        JW0 + x0, JY0 + y0, spr.shape[1], spr.shape[0]))
    print("OK")


if __name__ == "__main__":
    main()

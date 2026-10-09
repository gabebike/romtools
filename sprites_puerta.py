"""sprites_puerta.py - LA PUERTA DE LOS SPRITES: SALE 0 SI ESTAN BIEN, 1 SI NO.

QUE CIERRA
==========
`sprites_fondo.py` y `sprites_tira.py` sacan los sprites del ROM sin
emulador (fondo por mediana, mascara por diferencia, sombra cortada).  Los
dos imprimen numeros y los numeros estan en HALLAZGOS §8.9, pero hasta ahora
ninguno de los dos DECIDIA: si un cambio en la alineacion, en el umbral o en
el descarte de candidatos rompia la extraccion, salia igual de verde y nadie
lo veia hasta que alguien miraba las tiras a ojo.

Esta puerta hace cuatro cosas, y solo cuatro:

    1. FICHEROS    las 11 tiras y sus hojas existen y tienen el tamano que
                   tienen que tener (2496x468 por tira, 2496x5148 el conjunto)
    2. CALIDAD     recalcula la metrica de §8.9 en los 11 golpes: % de
                   recuperacion, huecos de verdad y pixeles fuera de la caja
    3. TIRAS       recalcula las 275 celdas y comprueba que solo las 11
                   declaradas quedan sin dato y que el sprite pesa lo razonable
    4. FIGURAS     que los dos PNG de las figuras de los bordes que pinta el
                   juego (smash-tennis-godot/assets/sprites/figura_*.png) siguen
                   midiendo lo medido y, sobre todo, CON PIXELES OPACOS.

LA CUARTA SECCION LA PIDE UN FALLO REAL
=======================================
El 09/10 `generar_figuras.py` se ejecuto contra una captura que YA tenia las
figuras pintadas. Como la mascara salia de comparar el original con esa
captura, `dif` salio todo False y el script se escribio a si mismo los dos PNG
con el alpha a cero. El juego dejo de pintar las dos personas de los bordes,
la cancha bajo de 100,000 % a 99,994 %... y no corto NINGUNA puerta:
`sprites_puerta.py` no miraba esos ficheros y `cancha_100.py` salia con 0.
Ademas la textura ya importada (.godot/imported) seguia siendo la buena, asi
que el fallo no se vio hasta que el `--import` de la exportacion la rehizo.

Lo que se comprueba aqui es exactamente eso:

    - existen los dos PNG;
    - miden la caja medida en orig400 (7x27 la izquierda, 5x53 la derecha);
    - tienen pixeles opacos (73 y 120); con el alpha a cero salen 0;
    - lo opaco pesa lo medido;
    - y lo opaco es, color a color, el de orig400 en esa caja: la figura sigue
      siendo LA MEDIDA y no otra cosa pegada encima.

UMBRALES, TOMADOS DE LA MEDICION, NO PUESTOS A OJO
==================================================
                       medido en los 11      umbral de la puerta
    recuperacion        96,3 .. 113,7 %       95 .. 115 %
    huecos <= 12 px     5 .. 34 px            <= 40 px
    fuera de la caja    4 .. 58 px            <= 60 px
    celdas con dato     264 de 275            >= 264
    px por celda        214 .. 616            180 .. 700
    figura izq opacos   73                    == 73
    figura der opacos   120                   == 120

Las 11 celdas SIN DATO son las de t999 a t1009, y estan declaradas: en ese
tramo la caja esta arriba del todo (y 12..42) y no hay ni un frame candidato
sin el jugador encima, asi que no hay fondo que comparar y decir "esto es el
jugador" ahi seria inventar.  La tira las pinta como `sin dato`.  Si alguna
dia esas 11 se recuperan, la puerta sigue en verde; si se pierde UNA mas, se
cae.

El margen existe y es poco: la puerta no es un archivo de la medicion, es
una red para que un cambio de codigo no destruya la extraccion sin que se
note.  Si algun dia se cambia la medicion a proposito, se cambia el umbral
AQUI y en la tabla de arriba, que las dos tienen que decir lo mismo.

Uso:
    python sprites_puerta.py                todo (unos 4 minutos)
    python sprites_puerta.py --solo-ficheros   secciones 1 y 4, las rapidas (5 s)
    python sprites_puerta.py --sin-tiras       calidad sin recalcular celdas
"""

from __future__ import annotations

import os
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import hitbox as H                               # noqa: E402
import sprites_fondo as SF                       # noqa: E402
import sprites_tira as ST                        # noqa: E402

# los 11 golpes de HALLAZGOS §8.9, en su orden: (sesion, frame)
CASOS = [("t", 500), ("t", 581), ("t", 894), ("t", 943), ("t", 998),
         ("t", 1356), ("t", 1477), ("t", 1567), ("t", 1595),
         ("q", 237), ("q", 328)]

# --- umbrales (ver la cabecera) -------------------------------------------
REC_MIN, REC_MAX = 95.0, 115.0      # % de la caja que recupera la mascara
HUECO_MAX = 40                      # px en regiones cerradas de <= 12 px
FUERA_MAX = 60                      # px de la mascara fuera de la caja
CELDAS_POR_TIRA = ST.ANTES + ST.DESPUES + 1     # 25
CELDAS_TOTAL = len(CASOS) * CELDAS_POR_TIRA     # 275
CELDAS_DATO_MIN = 264               # medido: 264 con dato, 11 sin fondo
PX_CELDA_MIN, PX_CELDA_MAX = 180, 700           # medido 214..616 en region
# las 11 declaradas: estan arriba del todo y no hay fondo limpio ahi
SIN_DATO_CONOCIDOS = {f"t{g}" for g in range(999, 1010)}
TIRA_W = ST.CELDA_W * ST.ESC * ((CELDAS_POR_TIRA + 1) // 2)     # 2496
TIRA_H = (ST.CELDA_H + 14) * 2 * ST.ESC                          # 468

fallos: list = []


def check(nombre: str, cond: bool, detalle: str = "") -> None:
    if cond:
        print(f"  OK    {nombre}")
    else:
        print(f"  FALLA {nombre}   {detalle}")
        fallos.append(nombre)


# --------------------------------------------------------------------------
# 1. los ficheros
# --------------------------------------------------------------------------
def comprobar_ficheros() -> None:
    print("=" * 70)
    print("  1) FICHEROS")
    print("=" * 70)
    perdidos = []
    for sec, f in CASOS:
        for nom in (f"poses_{sec}{f}.png", f"fondo_{sec}_{f}.png",
                    f"sprite_{sec}_{f}.png"):
            if not os.path.exists(os.path.join(H.SALIDA, nom)):
                perdidos.append(nom)
    check("las 33 hojas de los 11 golpes existen", not perdidos,
          f"faltan: {', '.join(perdidos)}")
    if perdidos:
        return

    malas = []
    for sec, f in CASOS:
        w, h = Image.open(os.path.join(H.SALIDA, f"poses_{sec}{f}.png")).size
        if (w, h) != (TIRA_W, TIRA_H):
            malas.append(f"poses_{sec}{f} {w}x{h}")
    check(f"cada tira mide {TIRA_W}x{TIRA_H}", not malas,
          f"mal: {', '.join(malas)}")

    todos = os.path.join(H.SALIDA, "poses_todos.png")
    w, h = Image.open(todos).size
    check(f"poses_todos.png mide {TIRA_W}x{TIRA_H * len(CASOS)}",
          (w, h) == (TIRA_W, TIRA_H * len(CASOS)), f"mide {w}x{h}")

    # una tira a relleno negro seria un fallo que los tamanyos no ven
    vacias = []
    for sec, f in CASOS:
        a = np.asarray(Image.open(os.path.join(H.SALIDA,
                                               f"poses_{sec}{f}.png")))
        if int((a.max(axis=2) > 40).sum()) < 20000:
            vacias.append(f"poses_{sec}{f}")
    check("ninguna tira esta casi vacia", not vacias,
          f" casi negras: {', '.join(vacias)}")


# --------------------------------------------------------------------------
# 2. la calidad de §8.9
# --------------------------------------------------------------------------
def comprobar_calidad() -> None:
    print("=" * 70)
    print("  2) CALIDAD DE LA EXTRACCION (los 11 golpes)")
    print("=" * 70)
    filas = []
    for sec, f in CASOS:
        meta = SF.cargar(sec)
        rgb = np.asarray(Image.open(
            os.path.join(H.M7, f"{sec}{f:05d}.png")).convert("RGB"))
        lado = SF.lado_contacto(sec, f)
        cajas = H.jugadores_frame(rgb)
        caja = cajas[0] if lado == 0 else cajas[1]
        if caja is None:
            check(f"{sec}{f} tiene caja de jugador", False, "no hay caja")
            continue
        x0, y0, x1, y1, n = caja
        region = (max(0, x0 - 6), max(0, y0 - 6),
                  min(256, x1 + 7), min(224, y1 + 7))
        med, usados, _aline, _malos = SF.fondo_de(sec, f, meta, region)
        if med is None:
            check(f"{sec}{f} tiene fondo valido", False,
                  f"solo {usados} frames candidatos")
            continue
        mask = np.abs(rgb.astype(np.int16) - med).max(axis=2) > SF.UMBRAL
        dentro = int(mask[y0:y1, x0:x1].sum())
        fuera = int(mask[region[1]:region[3],
                         region[0]:region[2]].sum()) - dentro
        rec = 100.0 * dentro / max(1, n)
        try:
            from scipy import ndimage
            sub = mask[region[1]:region[3], region[0]:region[2]]
            hue = ndimage.binary_fill_holes(sub) & ~sub
            _lab, nh = ndimage.label(hue)
            if nh:
                tam = ndimage.sum(hue, _lab, range(1, nh + 1))
                chicos = int(sum(t for t in tam if t <= 12))
            else:
                chicos = 0
        except Exception:
            chicos = -1
        filas.append((sec + str(f), n, dentro, rec, chicos, fuera))
        print(f"    {sec + str(f):>7}  caja {n:4d}  dentro {dentro:4d} "
              f"({rec:5.1f} %)  huecos {chicos:3d}  fuera {fuera:3d}")

    check(f"{len(CASOS)} golpes con fondo y caja", len(filas) == len(CASOS),
          f"solo {len(filas)}")
    if not filas:
        return
    recs = [t[3] for t in filas]
    huecos = [t[4] for t in filas]
    fuera = [t[5] for t in filas]
    check(f"recuperacion entre {REC_MIN} y {REC_MAX} %",
          all(REC_MIN <= r <= REC_MAX for r in recs),
          f"va de {min(recs):.1f} a {max(recs):.1f} %")
    check(f"huecos <= 12 px: maximo {HUECO_MAX}",
          all(0 <= h <= HUECO_MAX for h in huecos),
          f"el peor golpe tiene {max(huecos)} px")
    check(f"fuera de la caja: maximo {FUERA_MAX}",
          all(0 <= f <= FUERA_MAX for f in fuera),
          f"el peor golpe tiene {max(fuera)} px")


# --------------------------------------------------------------------------
# 3. las 275 celdas
# --------------------------------------------------------------------------
def comprobar_tiras() -> None:
    print("=" * 70)
    print(f"  3) CELDAS: {CELDAS_TOTAL} recalculadas")
    print("=" * 70)
    sin_dato, pesadas, ligeras = set(), [], []
    con_dato = 0
    for sec, f in CASOS:
        meta = SF.cargar(sec)
        lado = SF.lado_contacto(sec, f)
        n_tira = 0
        for g in range(f - ST.ANTES, f + ST.DESPUES + 1):
            mask, caja, _rgb = ST.sprite_de(sec, g, lado, meta)
            if mask is None or caja is None:
                sin_dato.add(f"{sec}{g}")
                continue
            con_dato += 1
            n_tira += 1
            # EN LA REGION del jugador, no en toda la pantalla: lo que hay
            # fuera (el otro jugador, la pelota, la grada) no es el sprite
            x0, y0, x1, y1 = caja
            reg = (max(0, x0 - 6), max(0, y0 - 6),
                   min(256, x1 + 7), min(224, y1 + 7))
            n = int(mask[reg[1]:reg[3], reg[0]:reg[2]].sum())
            if n > PX_CELDA_MAX:
                pesadas.append(f"{sec}{g}={n}")
            elif n < PX_CELDA_MIN:
                ligeras.append(f"{sec}{g}={n}")
        print(f"    {sec}{f}: {n_tira}/{CELDAS_POR_TIRA} celdas con dato")
    nuevas = sorted(sin_dato - SIN_DATO_CONOCIDOS)
    check(f"las celdas sin dato son solo las {len(SIN_DATO_CONOCIDOS)} "
          f"declaradas", not nuevas, f"nuevas: {', '.join(nuevas[:8])}")
    check(f"hay datos en {CELDAS_DATO_MIN} celdas como minimo "
          f"(hay {con_dato})", con_dato >= CELDAS_DATO_MIN,
          f"solo {con_dato}")
    check(f"cada celda pesa entre {PX_CELDA_MIN} y {PX_CELDA_MAX} px",
          not pesadas and not ligeras,
          f"muy ligeras: {', '.join(ligeras[:6])}   "
          f"muy pesadas: {', '.join(pesadas[:6])}")


# --------------------------------------------------------------------------
# 4. las dos figuras de los bordes que pinta el JUEGO
# --------------------------------------------------------------------------
# Medidas en orig400.png; quien las escribe es generar_figuras.py (con su
# propia guarda desde el 09/10). Los pixeles opacos son los medidos:
#
#     figura_izq.png   caja x0..6    y94..120   7x27    73 opacos
#     figura_der.png   caja x251..255 y68..120   5x53   120 opacos
#
FIGURAS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "..", "smash-tennis-godot", "assets", "sprites")
FIGURAS = [
    # nombre            ancho alto opacos  caja en orig400 (x0, y0, x1, y1)
    ("figura_izq.png",     7,   27,    73, (0, 94, 6, 120)),
    ("figura_der.png",     5,   53,   120, (251, 68, 255, 120)),
]


def comprobar_figuras() -> None:
    print("=" * 70)
    print("  4) FIGURAS DE LOS BORDES (lo que pinta el juego)")
    print("=" * 70)
    import generar_figuras as GF
    orig = np.asarray(Image.open(GF.ORIG).convert("RGB"))
    faltan = [n for n, *_ in FIGURAS
              if not os.path.exists(os.path.join(FIGURAS_DIR, n))]
    check("los 2 PNG de las figuras existen", not faltan,
          f"faltan: {', '.join(faltan)}")
    if faltan:
        return
    for nom, w, h, peso, caja in FIGURAS:
        rgba = np.asarray(Image.open(os.path.join(FIGURAS_DIR, nom))
                          .convert("RGBA"))
        ok_tam = rgba.shape[1] == w and rgba.shape[0] == h
        check(f"{nom} mide {w}x{h}, la caja medida", ok_tam,
              f"mide {rgba.shape[1]}x{rgba.shape[0]}")
        if not ok_tam:
            continue
        opacos = int((rgba[:, :, 3] > 0).sum())
        # ESTA es la linea que se cae con el alpha a cero: era el fallo del
        # 09/10, y con el juego corriendo no se veia.
        check(f"{nom} tiene {peso} pixeles opacos", opacos == peso,
              f"tiene {opacos}; para regenerar: python generar_figuras.py "
              f"<captura sin figuras>")
        if opacos == 0:
            continue
        x0, y0, x1, y1 = caja
        recorte = orig[y0:y1 + 1, x0:x1 + 1]
        m = rgba[:, :, 3] > 0
        check(f"{nom} lo opaco es el color de orig400 en la caja",
              bool(np.all(rgba[:, :, :3][m] == recorte[m])),
              "hay pixeles opacos que no son los del original")


def main(argv) -> int:
    solo_ficheros = "--solo-ficheros" in argv
    sin_tiras = "--sin-tiras" in argv or solo_ficheros
    t0 = time.time()
    comprobar_ficheros()
    comprobar_figuras()
    if not solo_ficheros:
        comprobar_calidad()
        if not sin_tiras:
            comprobar_tiras()
    print("=" * 70)
    if fallos:
        print(f"  {len(fallos)} FALLAS: {', '.join(fallos)}")
        return 1
    print(f"  SPRITES OK  ({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

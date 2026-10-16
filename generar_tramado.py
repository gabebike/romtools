"""
generar_tramado.py - LA MASCARA DEL TRAMADO, MEDIDA Y GUARDADA EN EL PROYECTO.

QUE ES
======
El tramado del cesped son 4.263 pixeles, el 7,43% de la imagen, y despues de
arreglar el fondo y las lineas es el 55% de TODO el error que queda. Es lo
unico que importa para la coincidencia pixel a pixel.

Este script saca la mascara de orig400.png y la escribe en el proyecto de Godot,
para que court_view.gd la pueda pintar.

POR QUE UNA MASCARA GUARDADA Y NO UNA FORMULA
=============================================
Se ha intentado porformula y no sale. Lo que se ha medido, sin suponer nada:

  1. La autocorrelacion de la mascara en la pantalla no da NINGUN periodo.
     Lo mejor de 1.056 desplazamientos es del 36,5% con dx=16, y el azar es del
     4%. O sea que hay algo de estructura pero no es un patron repetido.

  2. En el mundo, en metros, tampoco. Se probaron 3.600 combinaciones de periodo
     entre 0,05 y 3,00 m y lo mejor fue del 9,4%, o sea nada.

  3. En la mitad IZQUIERDA de la pantalla, con los periodos de 1 a 16 px, no
     sale NINGUNO. Lo mismo en la derecha.

  4. El tramado de x y el de x+128 coincide el 4,0%, o sea el azar.

  5. Los tiles de la VRAM que hay (romtools/m7vram/vram.bin) no contienen
     ningun tile con una densidad del 7,4%: los que se parecerian son
     fragmentos de sprites. Y ademas esa VRAM es de la pista VERDE.

Y ESTO SI SE HA VISTO, Y EXPLICA POR QUE NO ES UN PERIODO
=========================================================
La mascara es periodica de 8 px en x DENTRO DE TRAMOS, y el periodo de un tramo
al siguiente se desplaza, y el cambio cae siempre alrededor de x=128. Medido en
la fila 130: los tramados estan en x = 5, 21, 29, 45, 61, 77, 85, 101, 117, o
sea en x=5 modulo 8, y luego de x=117 en adelante pasan a estar en x=136, 152,
168, 176, 192, 208, 224, 232, 248, o sea en x=0 modulo 8. El corte esta entre
117 y 136.

Eso es la firma de un TILE que se RE-MUESTREA al proyectarlo: cada celda del
mapa de Modo 7 son 8x8 pixeles de pantalla, pero el mapa esta desplazado por el
scroll y la transformada no cae entera, con lo que las celdas quedan alineadas
en unas filas y desalineadas en otras.

Y x=128 es ppu.mode7.centerX, que ya se tiene medido del PPU.

O SEA QUE LA FORMULA CORRECTA SERIA
====================================
    para cada pixel:   MapX, MapY = la transformada de Modo 7
                       celda = (MapX >> 3, MapY >> 3)
                       bit  = el plano de bits del TILE[celda]
                       color = tramado si el bit es 1

Y PARA HACERLA FALTAN DOS COSAS
===============================
    1. La VRAM de la PISTA AZUL. La que hay es de la verde, y sin los tiles
       correctos el bit no se puede leer.
    2. El mapa de tiles con la paleta y la posicion de scroll de ESE frame.

Las dos cosas las lee el emulador, y el emulador tiene que estar en la pista
azul. Mientras tanto, lo que hay es la mascara medida, que es un dato de verdad:
son 4.263 pixeles, contando uno a uno, del frame de referencia.

LO QUE NO ES ESTO
=================
No es el mecanismo del ROM. Es la foto del tramado de UN frame, la misma que
miden las demas tablas del proyecto (AJUSTE_FILA, PANEO_ARRANQUE, las lineas de
fuera). Puesto que el render es el de ese frame, acierta el 100% ahi.

Y AL MOVER LA CAMARA
====================
La mascara se desplaza con el paneo, en el mismo eje y la misma cantidad que
la pista, que es lo medido en camera.gd. Eso NO es lo que haria el ROM, que
remeja el tile al proyectarlo y lo deformaria al cambiar la escala. Asi que
mientras la camara esta en su posicion neutra el tramado es exacto, y paneando
se desplaza bien pero no se deforma como el original. Cuando se lea la VRAM se
sustituye esta funcion por la transformada y no hay que tocar nada mas.

ESTRUCTURA DEL FICHERO: EL MUNDO, NO LA PANTALLA
=================================================
tramado.bin es una rejilla de MUNDO de 383 columnas x 303 filas (1 byte por
celda: 0 = limpio, 1 = punto lejano, 2 = punto cercano), con el MISMO formato
de antes pero mas grande, porque orig400.png solo ve las filas 0..223 y las
columnas 0..255 de ese mundo:

  * filas   0..223, columnas   0..255   -> orig400.png (paneo 0), medida pixel
                                           a pixel, la referencia validada;
  * el resto de filas 0..302 y columnas 0..382 -> VOTADA de los 185 frames del
                                           dip del arranque (m7probe t01035..
                                           t01219 con salida/panos.csv).

El voto es exacto, comprobado: en las filas 207..223, donde las DOS fuentes
dan datos, el jaccard contra la mascara de orig400 es 1.000 (310/310). Y el
relleno es 100% FIJO DE MUNDO, no de pantalla: en pantalla el jaccard entre dos
frames del dip es 0,020 (azar) y en mundo 0,890 (la diferencia es que cada
frame ve columnas distintas, no que el patron cambie).

LAS DOS ZONAS DEL MUNDO, Y EL ENVUELTO QUE YA NO SE HACE
=========================================================
  * filas 0..206 a la izquierda del borde diagonal  = el PLANO de la pista
    (Modo 7): su tramado es de un TILE remuestreado, y al panear se DEFORMA
    (ya documentado arriba). La mascara de orig400 se desplaza rigida y acierta
    "bien pero no exacto" ahi.
  * todo lo demas (el relleno de BG1 por debajo y a la derecha del plano, y
    la cuña y el muro que lo tapan por delante): el tramado es de tiles de BG1
    y es rigido, asi que el voto por coordenadas de MUNDO da 1.000.

ANTES court_view.gd dibujaba la mascara con ENVUELTO (%224 en fila y %256 en
columna), y eso reciclaba las filas del plano sobre el relleno con paneo
profundo (las filas 0..145 de mundo aparecian otra vez en las 78..223 de
pantalla) y pintaba fantasmas en las columnas 0..126 sobre la zona de la
cuña.  Con el envuelto quitado y la rejilla hecha de MUNDO, cada punto va a su
sitio sin trucos.

VALIDACION
==========
  * fase 3: por cada uno de los 185 frames, se re-dibuja la mascara de mundo
    en su (dx,dy) y se coteja contra los puntos del ROM en la zona AÑADIDA
    (las filas >= 224 y las columnas >= 256, que es donde orig400 no llegaba):
    precision y recall por frame.  Se espera ~100% porque es la misma fuente
    que la fase 2.  Lo que NO se puede cotejar aqui es la deformacion del
    plano (Modo 7), que se queda dicha.
"""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from PIL import Image

ORIG = Path(r"K:\Documents\Proyecto predeterminado\romtools\orig400.png")
PROY = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot")
M7 = Path(r"K:\Documents\Mesen2\LuaScriptData\m7probe")
PANOS = Path(r"K:\Documents\Proyecto predeterminado\romtools\salida\panos.csv")
CUNA = PROY / "assets" / "fondos" / "cuna_noche.png"

TRAMADO_LEJOS = (66, 82, 99)
TRAMADO_CERCA = (74, 90, 107)
RELLENO_LISOS = {(49, 82, 123), (57, 90, 132)}
PUNTOS = {TRAMADO_LEJOS, TRAMADO_CERCA}

# La fila en la que el cesped pasa del tono lejano al cercano. Es la fila de la
# RED, la 119, que ya esta medida.
CORTE = 119

# La rejilla de MUNDO: el mapa BG del ROM mide 512x512, pero el suelo medido
# del barrido llega hasta la columna 382 (dx=-127 -> 255+127) y el muro empieza
# en la fila 303, que ya es otra textura.
MUNDO_W = 383
MUNDO_H = 303


def pans() -> dict[int, tuple[int, int]]:
    d: dict[int, tuple[int, int]] = {}
    with open(PANOS, newline="", encoding="utf-8") as f:
        for fila in csv.reader(f):
            if fila and fila[0].isdigit():
                n = int(fila[0])
                if 1035 <= n <= 1219:
                    d[n] = (int(fila[1]), int(fila[2]))
    return d


def fase1_orig400(mascara: bytearray) -> tuple[int, int]:
    """Rellena filas 0..223, columnas 0..255 desde orig400 (la referencia)."""
    im = Image.open(ORIG).convert("RGB")
    px = im.load()
    n_lejos = n_cerca = 0
    for y in range(224):
        for x in range(256):
            c = px[x, y]
            if c == TRAMADO_LEJOS:
                mascara[y * MUNDO_W + x] = 1
                n_lejos += 1
            elif c == TRAMADO_CERCA:
                mascara[y * MUNDO_W + x] = 2
                n_cerca += 1
    return n_lejos, n_cerca


def fase2_voto_dip(mascara: bytearray, frames: dict[int, tuple[int, int]]) -> Counter:
    """Vota el resto del mundo (lo que orig400 no ve) con los frames del dip.

    Por cada celda de mundo se cuentan las vistas que la ven: punto si hay mas
    votos de punto que de relleno liso.  Las celdas que el ROM pinta con otra
    cosa (la cuña, el publico, sprites, el marcador) no votan, y donde no hay
    votos no hay punto: menos es mas arriesgado que inventar.
    """
    dot: Counter = Counter()
    liso: Counter = Counter()
    for frame in sorted(frames):
        dx, dy = frames[frame]
        im = Image.open(M7 / f"t{frame:05d}.png").convert("RGB")
        p = im.load()
        for wy in range(MUNDO_H):
            ys = wy + dy
            if not 0 <= ys < 224:
                continue
            for wx in range(MUNDO_W):
                # la zona de orig400 no se toca: ya esta medida y validada
                if wx < 256 and wy < 224:
                    continue
                xs = wx + dx
                if not 0 <= xs < 256:
                    continue
                c = p[xs, ys][:3]
                if c in PUNTOS:
                    dot[(wx, wy)] += 1
                elif c in RELLENO_LISOS:
                    liso[(wx, wy)] += 1
    n = 0
    for pos, nd in dot.items():
        if nd > liso.get(pos, 0):
            wx, wy = pos
            mascara[wy * MUNDO_W + wx] = 1 if wy < CORTE else 2
            n += 1
    return Counter({"votos_punto": sum(dot.values()),
                    "votos_liso": sum(liso.values()),
                    "celdas_con_punto": n})


def fase3_valida(mascara: bytearray, frames: dict[int, tuple[int, int]]) -> None:
    """Re-dibuja la zona añadida en cada frame y la coteja contra el ROM.

    Solo las celdas AÑADIDAS (fuera de orig400) y sin tapar por la cuña, que
    se dibuja encima del tramado en court_view: ahi el punto de la mascara no
    se ve, y lo que se ve es la cuña.
    """
    cuna_px = Image.open(CUNA).convert("RGBA").load()
    cw, ch = Image.open(CUNA).size
    tapa = set()
    for ty in range(ch):
        for tx in range(cw):
            if cuna_px[tx, ty][3] != 0:
                tapa.add((288 + tx, 48 + ty))

    peores = []
    for frame in sorted(frames):
        dx, dy = frames[frame]
        im = Image.open(M7 / f"t{frame:05d}.png").convert("RGB")
        p = im.load()
        aciertos = nuestros = del_rom = 0
        for wy in range(MUNDO_H):
            ys = wy + dy
            if not 0 <= ys < 224:
                continue
            for wx in range(MUNDO_W):
                if wx < 256 and wy < 224:
                    continue            # zona de orig400, no añadida
                if (wx, wy) in tapa:
                    continue            # la cuña lo tapa
                xs = wx + dx
                if not 0 <= xs < 256:
                    continue
                hay_nosotros = mascara[wy * MUNDO_W + wx] != 0
                hay_rom = p[xs, ys][:3] in PUNTOS
                if hay_nosotros:
                    nuestros += 1
                    if hay_rom:
                        aciertos += 1
                if hay_rom:
                    del_rom += 1
        prec = 100.0 * aciertos / nuestros if nuestros else 100.0
        rec = 100.0 * aciertos / del_rom if del_rom else 100.0
        peores.append((min(prec, rec), frame, prec, rec, nuestros, del_rom))
    peores.sort()
    print("  validacion de la zona añadida (filas >=224 o cols >=256):")
    for _, frame, prec, rec, nn, nr in peores[:5]:
        print(f"    t{frame:05d}: precision {prec:5.1f}% ({nn} nuestros) "
              f"recall {rec:5.1f}% ({nr} del ROM)")
    print(f"    peor {peores[0][0]:.1f}%   "
          f"mejor {peores[-1][0]:.1f}%")
    if peores[0][0] < 97.0:
        raise SystemExit("FALLO: la zona añadida no coteja contra el ROM")


def main() -> None:
    mascara = bytearray(MUNDO_W * MUNDO_H)

    print("=" * 74)
    print("  LA MASCARA DEL TRAMADO (rejilla de MUNDO)")
    print("=" * 74)
    print("")

    n_lejos, n_cerca = fase1_orig400(mascara)
    print(f"  fase 1, {ORIG.name} (filas 0..223, cols 0..255):")
    print(f"    tramado LEJOS (66,82,99):   {n_lejos} px")
    print(f"    tramado CERCA (74,90,107):  {n_cerca} px")
    print(f"    total:                      {n_lejos + n_cerca} px  "
          f"({100.0 * (n_lejos + n_cerca) / 57344:.2f}% de la imagen)")

    frames = pans()
    print(f"")
    print(f"  fase 2, voto de los {len(frames)} frames del dip "
          f"(t{min(frames)}..t{max(frames)}):")
    est = fase2_voto_dip(mascara, frames)
    print(f"    vistas de punto:   {est['votos_punto']}")
    print(f"    vistas de liso:    {est['votos_liso']}")
    print(f"    celdas con punto:  {est['celdas_con_punto']}")

    destino = PROY / "tramado.bin"
    destino.write_bytes(bytes(mascara))
    print("")
    print(f"  escrito {destino}   {destino.stat().st_size} bytes  "
          f"(1 byte por celda, {MUNDO_W}x{MUNDO_H} de MUNDO)")
    print(f"  valor 0 = cesped limpio, 1 = tramado lejano, 2 = tramado cercano")
    print("")

    fase3_valida(mascara, frames)

    png = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\tramado_mascara.png")
    vista = Image.new("RGB", (MUNDO_W, MUNDO_H), (0, 0, 0))
    vp = vista.load()
    for y in range(MUNDO_H):
        for x in range(MUNDO_W):
            v = mascara[y * MUNDO_W + x]
            if v == 1:
                vp[x, y] = (255, 40, 40)
            elif v == 2:
                vp[x, y] = (40, 120, 255)
    vista.resize((MUNDO_W * 2, MUNDO_H * 2), Image.NEAREST).save(png)
    print("")
    print(f"  la mascara de MUNDO vista, 2x, en {png}")
    print(f"     rojo  = tramado lejano, filas 0 a {CORTE-1}")
    print(f"     azul  = tramado cercano, filas {CORTE} a {MUNDO_H-1}")


if __name__ == "__main__":
    main()

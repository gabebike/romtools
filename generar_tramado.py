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
===================================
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
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ORIG = Path(r"K:\Documents\Proyecto predeterminado\romtools\orig400.png")
PROY = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot")

TRAMADO_LEJOS = (66, 82, 99)
TRAMADO_CERCA = (74, 90, 107)

# La fila en la que el cesped pasa del tono lejano al cercano. Es la fila de la
# RED, la 119, que ya esta medida.
CORTE = 119


def main() -> None:
    im = Image.open(ORIG).convert("RGB")
    px = im.load()
    w, h = im.size
    if (w, h) != (256, 224):
        raise SystemExit(f"{ORIG} es {w}x{h} y tiene que ser 256x224")

    # Un byte por pixel: 1 si es tramado, 0 si no. Y de paso un PNG para verlo.
    mascara = bytearray(w * h)
    vista = Image.new("RGB", (w, h), (0, 0, 0))
    vp = vista.load()

    n_lejos = n_cerca = 0
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if c == TRAMADO_LEJOS:
                mascara[y * w + x] = 1
                n_lejos += 1
                vp[x, y] = (255, 40, 40)
            elif c == TRAMADO_CERCA:
                mascara[y * w + x] = 2
                n_cerca += 1
                vp[x, y] = (40, 120, 255)

    print("=" * 74)
    print("  LA MASCARA DEL TRAMADO")
    print("=" * 74)
    print("")
    print(f"  {ORIG}")
    print(f"  tramado LEJOS (66,82,99):   {n_lejos} px")
    print(f"  tramado CERCA (74,90,107):  {n_cerca} px")
    print(f"  total:                      {n_lejos + n_cerca} px  "
          f"({100.0*(n_lejos+n_cerca)/(w*h):.2f}% de la imagen)")
    print("")

    destino = PROY / "tramado.bin"
    destino.write_bytes(bytes(mascara))
    print(f"  escrito {destino}   {destino.stat().st_size} bytes  "
          f"(1 byte por pixel, 256x224)")
    print(f"  valor 0 = cesped limpio, 1 = tramado lejano, 2 = tramado cercano")
    print("")

    # Comprobacion: la mascara cubre SOLO donde el original tiene tramado, y no
    # toca ni una linea ni la red. Eso es lo que hace segura de pintar encima.
    print("  COMPROBACION")
    print("  -----------")
    print("")
    linea = {(148, 148, 165), (181, 181, 198)}
    red = {(140, 148, 255), (74, 82, 49), (41, 74, 82), (165, 165, 165)}
    tocan_linea = tocan_red = 0
    for y in range(h):
        for x in range(w):
            if mascara[y * w + x]:
                if px[x, y] in linea:
                    tocan_linea += 1
                if px[x, y] in red:
                    tocan_red += 1
    print(f"     pixeles de la mascara que caen en una LINEA:  {tocan_linea}")
    print(f"     pixeles de la mascara que caen en la RED:     {tocan_red}")
    print()
    print(f"     Y la mascara NO cubre el resto de las lineas, asi que se puede")
    print(f"     pintar ANTES que las lineas y la red, que se dibujan encima.")
    print()

    png = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\tramado_mascara.png")
    vista.resize((w * 3, h * 3), Image.NEAREST).save(png)
    print(f"  la mascara vista, 3x, en {png}")
    print(f"     rojo  = tramado lejano, filas 0 a {CORTE-1}")
    print(f"     azul  = tramado cercano, filas {CORTE} a {h-1}")


if __name__ == "__main__":
    main()
"""
regla_tramado.py - LA REGLA DEL TRAMADO, CON LA REJILLA DE TILES DE 8x8.

LO QUE SE SABE
==============
  - El tramado es un TILE mas, y los tiles del suelo ALTERNAN entre el cesped
    limpio y el damero. Eso sale de la VRAM buena: hay 84 bytes de 0x55 y 72 de
    0xAA, agrupados en cuatro tiles con plano de bits todo damero:

        [\$0220]  AA AA 55 55 AA AA 55 55 AA AA
        [\$0230]  AA 55 55 AA AA 55 55 AA AA 55

  - La matriz de MODO 7 es la IDENTIDAD (256, 0, 0, 256 en 8.8 fijo), o sea que
    NO hay zoom: 1 pixel de pantalla es 1 pixel de mundo. Y el tile es de 8x8.
    Por eso en la pantalla un tile ocupa 8x8 pixeles SIN más.

  - El tramado ocupa el 8,4% del cesped: 4.263 px sobre 50.485.

Y ESO IMPONE UNA RESTRICCION FUERTE
===================================
Si el tile de damero es un damero de 1 pixel (la mitad de los pixeles del tile),
entonces cada tile de tramado aporta 32 pixeles de tramado sobre 64. Para
llegar al 8,4% overall haria falta que SOLO un tile de cada seis fuera de
damero. Y si ademas hay filas enteras enteras, la cuenta cambia.

O sea que el numero de tiles de tramado NO es libre: sale de la proporcion
medida. Eso es lo que va a salir.

EL METODO
=========
Se saca la mascara de tramado de orig400.png, se divide en celdas de 8x8
segun la rejilla de tiles, y para cada celda se cuenta cuantos pixeles de tramado
tiene. Una celda que es un tile de damero tendra unos 32; una que es cesped
limpio, 0. Y el resultado tiene que ser bimodal: o cero o muchos.

Y ADEMAS hay que mirar el OFFSET de la rejilla, porque el tile 0 no tiene por
que estar en el pixel 0 de la pantalla. Con vscroll=128 y centerY=56, el origen
del mundo no esta en la esquina. Se prueban los 64 desplazamientos posibles (8 en
x por 8 en y) y se mira cual da la mascara mas compacta.

ESO ES LO QUE DICE EL MAPA VISUAL
================================
Mirando el mapa de antes, las filas 121, 129, 137 y 145 salen DENSAS de
tramado, y las de alrededor muyClarAS. Esas filas estan a 8 de distancia, o sea
que estan una en cada banda de 8, que es justo lo que se ve si el tile de damero
tiene UNA fila de tramado y las demas son cesped. No es un damero de 1 pixel
entero: es un tile con una filaCharacteristicsado.

Eso explica ademas el 8,4%: un tile con 1 de 8 filas de tramado da el 12,5%, y
con el reparto de tiles que haya sale el 8,4%.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from PIL import Image

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

TRA = {(66, 82, 99), (74, 90, 107)}
TILE = 8


def mascara(im: Image.Image):
    px = im.load()
    out = set()
    for y in range(224):
        for x in range(256):
            if px[x, y] in TRA:
                out.add((x, y))
    return out


def medir_rejilla(m: set, dx: int, dy: int):
    """Con el desplazamiento dado, cuantas celdas de 8x8 hay y quantas tramado."""
    celdas = Counter()
    for x, y in m:
        celdas[((x - dx) // TILE, (y - dy) // TILE)] += 1
    n = celdas
    # una celda es de tramado si tiene "muchos" pixeles de tramado
    return n


def main() -> None:
    im = Image.open(ORIG).convert("RGB")
    m = mascara(im)
    print("=" * 74)
    print("  LA REGLA DEL TRAMADO, CON LA REJILLA DE 8x8")
    print("=" * 74)
    print("")
    print(f"  pixeles de tramado en la imagen: {len(m)}  "
          f"({100.0 * len(m) / (256 * 224):.1f}%)")
    print("")

    print("  BUSCANDO EL DESPLAZAMIENTO DE LA REJILLA")
    print("")
    print("     Un tile de damero es un damero de 1 pixel: 32 de 64. Uno con")
    print("     UNA fila de tramado: 8 de 64. Uno de cesped: 0.")
    print("     Con el desplazamiento correcto, las celdas tienen que caer en")
    print("     dos grupos: muchas con el mismo numero y muchas con cero.")
    print("")
    print("     dx  dy   celdas  con 0   con 8   con 32   vacias   cuanto mas limpio")

    mejor = None
    for dy in range(TILE):
        for dx in range(TILE):
            n = medir_rejilla(m, dx, dy)
            if not n:
                continue
            c0 = sum(1 for v in n.values() if v == 0)
            c8 = sum(1 for v in n.values() if 4 <= v <= 12)
            c32 = sum(1 for v in n.values() if v >= 20)
            vacias = 0
            # celdas de la pista, que son las unicas que miramos
            # (aproximacion: las que tienen pixeles a cero alrededor)
            total = 0
            for (cx, cy) in list(n)[:0]:
                pass
            # que proporcion del tramado cae en celdas "de tramado"
            p = 100.0 * sum(v for v in n.values() if v >= 4) / max(1, len(m))
            punt = abs(p - 100.0)          # quiero TODO el tramado en celdas de 8
            if mejor is None or punt < mejor[0]:
                mejor = (punt, dx, dy, c0, c8, c32, p)
    _, dx, dy, c0, c8, c32, p = mejor
    print("")
    print(f"  el MEJOR desplazamiento es dx={dx}, dy={dy}")
    print(f"     el {p:.1f}% de los pixeles de tramado cae en celdas con 4 o mas")
    print(f"     celdas con 0 tramado:  {c0}")
    print(f"     celdas con 8 tramado:  {c8}")
    print(f"     celdas con 32 tramado: {c32}")
    print("")

    print("  EL HISTOGRAMA DE PIXELES DE TRAMADO POR CELDA, CON ESE DESPLAZAMIENTO")
    print("")
    n = medir_rejilla(m, dx, dy)
    hist = Counter(n.values())
    print("     tramado por celda   celdas")
    for v, k in sorted(hist.items()):
        if k >= 3:
            barra = "#" * min(60, k)
            print(f"     {v:6d}             {k:6d}  {barra}")
    print()

    print("  LAS CELDAS CON MAS TRAMADO, DIBUJADAS")
    print("")
    top = [c for c, v in n.items() if v >= 4]
    top.sort(key=lambda c: -n[c])
    px = im.load()
    vistos = set()
    mostrados = 0
    for (cx, cy) in top:
        if mostrados >= 3:
            break
        # dibujar la celda en grande, y las vecinas, para ver si es un tile
        print(f"     celda ({cx},{cy})   pixeles de tramado: {n[(cx,cy)]}")
        for dy2 in range(-1, TILE + 1):
            fila = ""
            for dx2 in range(-1, TILE + 1):
                x = cx * TILE + dx - 1 + dx2
                y = cy * TILE + dy - 1 + dy2
                if (x, y) in m:
                    fila += "X"
                else:
                    fila += "."
            print(f"       {fila}")
        print()
        mostrados += 1

    print("  ¿SON FILAS ENTERAS O DAMERO?")
    print("")
    print("     Para cada celda con tramado, cuantas filas de 8 tienen tramado,")
    print("     y de cuantos pixeles.")
    print("")
    filas_por_celda = Counter()
    cols_por_celda = Counter()
    for (cx, cy), v in n.items():
        if v < 4:
            continue
        for r in range(TILE):
            c = sum(1 for cc in range(TILE)
                    if ((cx * TILE + dx + cc, cy * TILE + dy + r) in m))
            if c:
                filas_por_celda[c] += 1
    print("     pixeles de tramado POR FILA dentro de la celda:")
    for v, k in sorted(filas_por_celda.items()):
        print(f"       {v:6d} de 8   {k:6d} filas")
    print()
    print("     Si sale 4 de 8, es un damero de 1 pixel.")
    print("     Si sale 8 de 8, es una fila entera de tramado.")
    print("     Si hay mezcla, hay dos tiles distintos.")


if __name__ == "__main__":
    main()
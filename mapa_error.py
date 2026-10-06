"""
mapa_error.py - DONDE ESTA EL ERROR, CLASIFICADO. NO CUANTOS PIXELES.

POR QUE ESTE SCRIPT
===================
comparar_godot.py dice que el clon coincide el 74,8% de los pixeles. Pero eso
no dice que hacer. Un 74,8% puede ser un 90% en el cesped y un 10% en el fondo,
o un 74,8% repartido a partes iguales, y las dos cosas necesitan arreglos
completamente distintos.

Asi que aqui no se cuenta "cuantos pixeles fallan" sino "que color pone el
original donde el clon se equivoca, y que color pone el clon ahi". De ahi sale
directamente la lista de trabajos.

LAS TRES PREGUNTAS QUE CONTESTA
================================
    1. ¿Que color tiene el ORIGINAL en el pixel que falla?
       Si el color es el tramado, el arreglo es implementar el tramado.
       Si es una linea, el arreglo es mover la linea.
       Si es un color que no es de la pista, el arreglo es el fondo.

    2. ¿Que color pone el CLON en ese pixel?
       Si pone el color correcto y el original tiene el tramado, el clon esta
       bien de geometria y solo le falta el tramado.

    3. ¿Que franjas de la imagen concentran el error?
       Una franja al 40% y otra al 95% dice que hay un elemento desplazado.

Y ADEMAS UN MAPA DE LA IMAGEN
=============================
Se escribe un PNG donde cada pixel fallido es rojo y cada pixel que coincide es
gris. Eso se mira de un vistazo y dice si el error es una forma (una linea movida,
un tramado) o esta disperso (ruido).
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ORIG = Path(r"K:\Documents\Proyecto predeterminado\romtools\orig400.png")
SAL = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mapa_error.png")

# Los seis colores medidos de la pista azul. Son los unicos que tienen que salir.
CESPED_LEJOS = (49, 82, 123)
CESPED_CERCA = (57, 90, 132)
TRAMADO_LEJOS = (66, 82, 99)
TRAMADO_CERCA = (74, 90, 107)
LINEA_LEJOS = (148, 148, 165)
LINEA_CERCA = (181, 181, 198)

PISTA = {
    CESPED_LEJOS: "cesped lejos",
    CESPED_CERCA: "cesped cerca",
    TRAMADO_LEJOS: "TRAMADO lejos",
    TRAMADO_CERCA: "TRAMADO cerca",
    LINEA_LEJOS: "linea lejos",
    LINEA_CERCA: "linea cerca",
}


def nombre(c) -> str:
    return PISTA.get(c, str(c))


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("uso: python mapa_error.py <captura.png>")
    cap = Path(sys.argv[1])
    a = Image.open(ORIG).convert("RGB")
    b = Image.open(cap).convert("RGB")
    if a.size != (256, 224) or b.size != (256, 224):
        raise SystemExit(f"tamanos: {ORIG.name}={a.size} {cap.name}={b.size}")

    pa, pb = a.load(), b.load()
    total = 256 * 224

    mapa = Image.new("RGB", (256, 224), (40, 40, 40))

    # el error del ORIGINAL: que color tiene ahi
    err_orig: Counter = Counter()
    # y el error del CLON: que color pone ahi
    err_clon: Counter = Counter()
    # y el par completo, que es lo que dice que hay que hacer
    pares: Counter = Counter()

    filas_mal = [0] * 224
    for y in range(224):
        for x in range(256):
            ca, cb = pa[x, y], pb[x, y]
            if ca == cb:
                continue
            filas_mal[y] += 1
            err_orig[ca] += 1
            err_clon[cb] += 1
            pares[(ca, cb)] += 1
            mapa.putpixel((x, y), (230, 40, 40))
    mapa.save(SAL)

    malos = sum(filas_mal)

    print("=" * 74)
    print("  DONDE ESTA EL ERROR")
    print("=" * 74)
    print("")
    print(f"  original: {ORIG.name}")
    print(f"  clon:     {cap.name}")
    print(f"  pixeles que NO coinciden: {malos} de {total}  "
          f"({100.0 * malos / total:.1f}%)")
    print(f"  mapa escrito en: {SAL}")
    print("    gris = coincide, rojo = falla")
    print("")

    print("  1. QUE COLOR TIENE EL ORIGINAL EN EL PIXEL QUE FALLA")
    print("     (esto dice QUE hay que dibujar)")
    print("")
    acum = 0
    for c, n in err_orig.most_common(12):
        acum += n
        etiqueta = nombre(c)
        barra = "#" * max(1, int(40.0 * n / err_orig.most_common(1)[0][1]))
        print(f"     {etiqueta:18s} {n:6d}  {100.0*n/malos:5.2f}%  "
              f"{100.0*n/err_orig.most_common(1)[0][1]:5.1f}% del max  {barra}")
    print("")
    print(f"     Y de los {malos} px que fallan, {acum} son de estos doce.")
    print("")

    print("  2. QUE COLOR PONE EL CLON EN ESE MISMO PIXEL")
    print("     (esto dice POR QUE falla)")
    print("")
    maxc = err_clon.most_common(1)[0][1]
    for c, n in err_clon.most_common(12):
        etiqueta = nombre(c)
        barra = "#" * max(1, int(40.0 * n / maxc))
        print(f"     {etiqueta:18s} {n:6d}  {100.0*n/malos:5.2f}%  "
              f"{100.0*n/maxc:5.1f}% del max  {barra}")
    print("")

    print("  3. LOS PARES, QUE DICEN EL TRABAJO CONCRETO")
    print("     original -> clon")
    print("")
    for (ca, cb), n in pares.most_common(14):
        et = nombre(ca)
        print(f"     {et:18s} -> {nombre(cb):18s} {n:6d}  "
              f"{100.0*n/malos:5.2f}%")
    print("")

    print("  4. POR FRANJAS DE 16 FILAS")
    print("")
    print("     filas        % que coincide   donde falla")
    for y0 in range(0, 224, 16):
        y1 = min(224, y0 + 16)
        n = 256 * (y1 - y0)
        m = sum(filas_mal[y0:y1])
        ok = 100.0 * (n - m) / n
        barra = "#" * int(round(ok / 100.0 * 40.0))
        print(f"     {y0:3d}-{y1-1:3d}      {ok:5.1f}%          "
              f"{100.0*m/n:5.1f}%  {barra}")
    print("")

    peor = max(range(224), key=lambda y: filas_mal[y])
    print(f"  la fila que PEOR coincide: y={peor}  "
          f"({100.0*filas_mal[peor]/256:.1f}% de la fila falla)")
    print()
    print(f"  que hay en el original en la fila {peor}, cada 32 px:")
    cnt = Counter(pa[x, peor] for x in range(256))
    for c, n in cnt.most_common(4):
        print(f"     {nombre(c):18s} {n:3d} px")
    print()
    print(f"  y que pone el clon en la fila {peor}, cada 32 px:")
    cnt = Counter(pb[x, peor] for x in range(256))
    for c, n in cnt.most_common(4):
        print(f"     {nombre(c):18s} {n:3d} px")
    print()

    # el reparto del tramado: si el clon pone el cesped donde el original tiene
    # el tramado, la geometria esta bien y solo falta el tramado.
    solo_tramado = 0
    for (ca, cb), n in pares.items():
        if ca in (TRAMADO_LEJOS, TRAMADO_CERCA) and \
                cb in (CESPED_LEJOS, CESPED_CERCA):
            solo_tramado += n
    print("  5. EL TRAMADO, QUE ES EL TRABAJO GRANDE")
    print("     ------------------------------------")
    print("")
    print(f"     pixeles donde el original tiene TRAMADO y el clon tiene CESPED:")
    print(f"     {solo_tramado} px  ({100.0*solo_tramado/malos:.1f}% de todo el error)")
    print("")
    if solo_tramado > 0:
        print(f"     O sea que el {100.0*solo_tramado/total:.1f}% de la imagen es tramado")
        print(f"     que falta. Y si se dibuja, la coincidencia pasaria del")
        print(f"     {100.0*(total-malos)/total:.1f}% al "
              f"{100.0*(total-malos+solo_tramado)/total:.1f}%.")
        print()
        print(f"     Y EL RESTO, {100.0*(malos-solo_tramado)/total:.1f}% de la imagen,")
        print(f"     que es lo que falta para llegar al 95%: NO es tramado.")
    print("")


if __name__ == "__main__":
    main()
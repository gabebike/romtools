"""
tramado_mundo.py - ¿EL TRAMADO ESTA EN EL MUNDO O EN LA PANTALLA?

LA PREGUNTA
===========
El tramado del cesped son 4.263 px (el 7,4% de la imagen) en dos colores, y no
tiene periodo regular en pantalla: buscando un motivo k x k repetido, el mejor
ajuste es k=8 con solo el 52% de una clase, y con k=2,3,4,5,6 sale parejo, que
es justo lo que pasa cuando NO hay motivo.

Eso deja dos explicaciones:

    A) el tramado depende de un estado del juego y no se puede sacar de un
       solo frame
    B) el tramado es una funcion de la POSICION EN EL MUNDO, y como la camara
       panea, aparenta no tener periodo en pantalla pero si lo tiene en el mundo

La pista de que es (B) es que esto es Mode 7: el cesped no es un plano de
pixeles, es un mapa de tiles que el PPU remuestrea. Si el tramado esta grabado
en los tiles del suelo, es periodico en el mundo por construccion.

LA INVERSION, QUE ES DONDE ME EQUIVOQUE LA PRIMERA VEZ
=======================================================
Para pasar de un pixel de pantalla a su posicion en el mundo hay que deshacer
la proyeccion, que es:

    sx = int(cx + x * e) + px        px = int(pan_x * pan_scale)

Deshacerla es:

    x = (sx - px - cx) / e

La PRIMERA VERSION de este script hacia

    x = (sx - cx) / e

es decir, se le olvidaba el termino px. Con eso, cuando el paneo lateral no era
cero, la "posicion en el mundo" que salia era la posicion desplazada, y el
buscador de paneo compensaba el error con un paneo erroneo: por eso la primera
tirada dio "pan_x = -16, 100% de acierto", que es el valor del tope y por lo
mismo mismo sospechoso. Un paneo que da un acierto perfecto pero esta pegado al
limite del clamp no es un hallazgo, es un sintoma.

POR ESO AHORA SE VALIDA
=======================
Un resultado solo vale si ademas:

    1. la clase ganadora cubre una fraccion razonable de la pista. Si cubre el
       2%, entonces solo agrupa el tramado pero no dice nada del resto, y
       cualquier patron disperso daria lo mismo agrupando su clase mas llena.
    2. hay una RELACION entre la fraccion de tramado y el tamano de la clase:
       si la clase es pequena, agrupa pocos pixeles y el 100% no significa
       nada. Se mide tambien cuantos pixeles de CESPED hay en la clase.

Un patron de verdad tiene que cumplir las dos.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from PIL import Image

sys.path.insert(0, r"K:\Documents\Proyecto predeterminado\smash-tennis-py")
from src.render.camera import Camera  # noqa: E402
from src.sim import court as C  # noqa: E402

ORIG = Path(r"K:\Documents\Proyecto predeterminado\romtools\orig400.png")

TRA_LEJOS = (66, 82, 99)
TRA_CERCA = (74, 90, 107)
CES_LEJOS = (49, 82, 123)
CES_CERCA = (57, 90, 132)


def mapa_mundo(cam, pan_x: float, pan_y: float):
    """(x, z) de cada pixel de la pista, y si es tramado o cesped limpio.

    Devuelve una lista de (x, z, es_tramado) para TODOS los pixeles que caen
    dentro de la pista, no solo los del tramado. hace falta el cesped limpio
    para poder medir la proporcion de la clase.
    """
    p = Image.open(ORIG).convert("RGB").load()
    cam.set_pan(pan_x, pan_y)
    ppx = int(round(pan_x * cam.pan_scale))
    salida = []
    for sy in range(224):
        z = cam.z_de_y(float(sy))
        if abs(z) > C.BASELINE_HALF:
            continue
        e = cam.escala_x(z)
        if e < 0.001:
            continue
        for sx in range(256):
            x = (float(sx) - float(ppx) - cam.cx) / e
            if abs(x) > C.DOUBLES_HALF_W:
                continue
            c = p[sx, sy]
            salida.append((x, z, c == TRA_LEJOS or c == TRA_CERCA))
    return salida


def clase_de(x: float, z: float, P: int):
    """La clase de una rejilla de P x P en metros. El seno va en negativo z."""
    return (int(x / P) % P, int(-z / P) % P)


def analizar(mapa, P: int):
    """La clase que mas tramado se lleva, con su proporcion y su cobertura."""
    tra = Counter()
    ces = Counter()
    for x, z, es_tra in mapa:
        cl = clase_de(x, z, P)
        (tra if es_tra else ces)[cl] += 1
    if not tra:
        return 0.0, 0.0, 0, None
    mejor = max(tra.items(), key=lambda kv: kv[1])
    cl = mejor[0]
    return (mejor[1] / max(1, len(mapa)),           # tramado de la clase
            ces[cl] / max(1, len(mapa)),            # cesped limpio de la clase
            mejor[1],                               # pixeles de tramado
            cl)


def main() -> None:
    print("=" * 74)
    print("  EL TRAMADO: ¿REJILLA EN EL MUNDO?")
    print("=" * 74)
    print("")
    print("  Barrido de paneo y periodo. La inversion de la proyeccion ahora")
    print("  tiene en cuenta el paneo lateral, que antes se le olvidaba.")
    print("  Se exige ademas que la clase ganadora tenga cesped limpio, para que")
    print("  el 100% no sea el agrupar cuatro pixeles sueltos.")
    print("")

    cam = Camera(256, 224)
    resultados = []
    for py in range(0, 128):
        for px in range(-16, 17):
            mapa = mapa_mundo(cam, float(px), float(py))
            if len(mapa) < 5000:
                continue
            for P in (2, 3, 4, 6, 8, 12, 16):
                frac, cobertura, n, cl = analizar(mapa, P)
                # un acierto de verdad: la clase es pequeña Y casi toda tramado
                if cobertura < 0.02 or cobertura > 0.60:
                    continue
                resultados.append((frac, cobertura, n, P, py, px, cl))
    resultados.sort(reverse=True)

    if not resultados:
        print("  NINGUN RESULTADO pasa el filtro. No hay rejilla en el mundo con")
        print("  este modelo, asi que el tramado hay que sacarlo del emulador.")
        return

    print("  LOS DIEZ MEJORES RESULTADOS")
    print("")
    print("     tramado   cesped    px    periodo  paneo_v  paneo_h  clase")
    for frac, cob, n, P, py, px, cl in resultados[:10]:
        print(f"     {100.0 * frac:5.1f}%  {100.0 * cob:5.1f}%  {n:5d}"
              f"   {P:4d} m   {py:5d}   {px:+5d}   {cl}")

    mejor = resultados[0]
    frac, cob, n, P, py, px, cl = mejor
    print("")
    if frac > 0.85 and cob < 0.30:
        print(f"  HAY REJILLA CLARA: el {100.0 * frac:.0f}% del tramado cae en")
        print(f"  la clase {cl} de una rejilla de {P} m, que cubre el "
              f"{100.0 * cob:.0f}% de la pista,")
        print(f"  con paneo v={py} h={px}.")
        print("")
        print("  OJO: paneo_h pegado al tope del clamp (-16) sigue siendo")
        print("  sospechoso. Habria que confirmar el paneo real de ese frame")
        print("  con el emulador antes de darlo por bueno.")
    else:
        print("  NO HAY REJILLA CLARA. El tramado no es una funcion de la")
        print("  posicion en el mundo con este modelo, asi que hay que sacarlo")
        print("  del emulador: leer el mapa de tiles de Mode 7 y los parametros")
        print("  de scroll del frame exacto.")


if __name__ == "__main__":
    main()
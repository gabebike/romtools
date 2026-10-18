# -*- coding: utf-8 -*-
"""Segmenta panos.csv (ROM, m7probe) y describe el comportamiento de camara.

panos.csv: frame,dx,dy medidos por imagen (damero/filas) en los PNG del
probe m7probe (frames 1..2400).  dx,dy son desplazamientos de FOTOGRAMA:
no nulos solo cuando la camara se mueve.

Segmentos esperados:
  * 1..1034     gameplay previo a la intro (paneos de juego)
  * 1035..1219  paneo de ARRANQUE (tabla _PANEO_ARRANQUE)
  * 1221..2400  gameplay posterior: aqui la camara NO queda fija, acompaña
                a la pelota a ambos lados (peticion del usuario)

USO:  python analiza_panos.py
"""
import csv
from pathlib import Path

SAL = Path(__file__).parent / "salida"


def cargar():
    out = []
    with open(SAL / "panos.csv", newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        cab = next(rd)
        for r in rd:
            if len(r) >= 3 and r[0]:
                out.append((int(r[0]), int(r[1]), int(r[2])))
    return cab, out


def tramos(rows, umbral=0):
    """Rachas de frames con movimiento (dx o dy != 0)."""
    out = []
    for fr, dx, dy in rows:
        mov = abs(dx) > umbral or abs(dy) > umbral
        if mov:
            if out and fr == out[-1][1] + 1:
                out[-1][1] = fr
                out[-1][2] = max(out[-1][2], abs(dx))
                out[-1][3] = max(out[-1][3], abs(dy))
            else:
                out.append([fr, fr, abs(dx), abs(dy)])
        # los huecos se cierran solos al no entrar aqui
    return out


def resumen(nombre, rows):
    if not rows:
        print("%s: vacio" % nombre)
        return
    xs = [r[1] for r in rows]
    ys = [r[2] for r in rows]
    mov = sum(1 for dx, dy in zip(xs, ys) if dx or dy)
    der = sum(1 for dx in xs if dx > 0)
    izq = sum(1 for dx in xs if dx < 0)
    arr = sum(1 for dy in ys if dy < 0)   # dy negativo = sube? ver abajo
    aba = sum(1 for dy in ys if dy > 0)
    print("%s: %d frames | con movimiento %d (%.1f%%) | dx>0 %d, dx<0 %d | "
          "dy>0 %d, dy<0 %d"
          % (nombre, len(rows), mov, 100.0 * mov / len(rows), der, izq,
             aba, arr))
    tr = tramos(rows)
    print("  rachas de movimiento: %d" % len(tr))
    for a, b, mdx, mdy in tr[:40]:
        print("    f%4d..%4d (%3d f)  |dx|max=%d |dy|max=%d"
              % (a, b, b - a + 1, mdx, mdy))
    if len(tr) > 40:
        print("    ... (%d mas)" % (len(tr) - 40))


def main():
    cab, rows = cargar()
    print("cabecera:", cab)
    print("total:", len(rows), "frames", rows[0], "...", rows[-1])
    print()
    segs = [
        ("previo (1..1034)", [r for r in rows if r[0] <= 1034]),
        ("intro   (1035..1219)", [r for r in rows if 1035 <= r[0] <= 1219]),
        ("post    (1221..2400)", [r for r in rows if r[0] >= 1221]),
    ]
    for nombre, seg in segs:
        resumen(nombre, seg)
        print()
    # En el segmento post: desplazamiento ACUMULADO (si dx es por frame,
    # la suma da el paneo total; si es offset absoluto, sirve igual como
    # escala) y signos por tramos de 100 frames.
    post = segs[2][1]
    print("post por bloques de 100 frames (suma dx, suma dy, frames con "
          "movimiento):")
    for i in range(0, len(post), 100):
        b = post[i:i + 100]
        print("  f%4d..%4d  sumdx=%+5d sumdy=%+5d mov=%d"
              % (b[0][0], b[-1][0], sum(r[1] for r in b),
                 sum(r[2] for r in b), sum(1 for r in b if r[1] or r[2])))


if __name__ == "__main__":
    main()

"""
pelota_medir.py - LA PELOTA DEL ORIGINAL: TAMANO, COLOR Y POSICION.

POR QUE
=======
El clon la dibuja como un cuadrado de un solo color, con un multiplicador de
1,53 que salio de comparar a ojo. Y el usuario pide dos cosas:

    1. que la pelota sea MAS GRANDE
    2. que tenga SOMBRA para calcular la altura

Las dos se pueden hacer bien, pero no a ojo: hay que medir la pelota del
original. Y para eso hace falta encontrarla en el frame.

COMO SE BUSCA
=============
La pelota es un objeto PEQUENO y compacto: un par de pixeles de un color que no
es de la pista. O sea que no se busca "un pixel raro", sino un grupo de pixeles
vecinos que forma una mancha pequena y separada de todo lo demas.

Asi que:
    1. Se quitan los colores que se saben que son de la pista, de las lineas,
       de la red y de los jugadores.
    2. Se buscan las manchas porundedidad (conexas de 4 vecinos).
    3. Se mide cada mancha: de cuanto es, que color tiene, y donde esta.

Y OJO, POR QUE NO SE USA SIMPLEMENTE "EL COLOR MAS RARO"
=========================================================
Porque los pixeles sueltos son ruido de la captura, y porque los sprites de los
jugadores son manchas grandes. Lo que se busca es una mancha de 2 a 30 pixeles,
redonda, con el color de una pelota de tenis del ROM.
"""

from __future__ import annotations

from collections import Counter, deque
from pathlib import Path

from PIL import Image

ORIG = Path(r"R:\Documents\Proyecto predeterminado\romtools\orig400.png")

# Los colores que ya se saben: la pista, las lineas y la red.
PISTA = {
    (49, 82, 123), (57, 90, 132), (66, 82, 99), (74, 90, 107),
    (148, 148, 165), (181, 181, 198),
    (74, 82, 49), (140, 148, 255), (41, 74, 82), (165, 165, 165),
}


def manchas(px, w, h, otros: set) -> list:
    """Las manchas de 4 vecinos de los pixeles que NO son de `otros`."""
    visto = [[False] * w for _ in range(h)]
    out = []
    for y0 in range(h):
        for x0 in range(w):
            if visto[y0][x0] or px[x0, y0] in otros:
                continue
            dq = deque([(x0, y0)])
            visto[y0][x0] = True
            grupo = []
            while dq:
                x, y = dq.popleft()
                grupo.append((x, y))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and not visto[ny][nx] \
                            and px[nx, ny] not in otros:
                        visto[ny][nx] = True
                        dq.append((nx, ny))
            out.append(grupo)
    return out


def main() -> None:
    im = Image.open(ORIG).convert("RGB")
    px = im.load()
    w, h = im.size

    print("=" * 74)
    print("  LA PELOTA DEL ORIGINAL")
    print("=" * 74)
    print("")
    print(f"  {ORIG}   {w}x{h}")
    print("")

    for nombre, otros in (("la pista y las lineas y la red", PISTA),
                          ("solo la superficie (cesped y tramado)",
                           {(49, 82, 123), (57, 90, 132),
                            (66, 82, 99), (74, 90, 107)})):
        print(f"  --- quitando {nombre} ---")
        print()
        ms = manchas(px, w, h, otros)
        ms.sort(key=len, reverse=True)
        print(f"     {len(ms)} manchas. Las 14 mas grandes:")
        print()
        print("        px    x de .. a   y de .. a   colores")
        for g in ms[:14]:
            xs = [p[0] for p in g]
            ys = [p[1] for p in g]
            cnt = Counter(px[p[0], p[1]] for p in g)
            print(f"     {len(g):5d}   {min(xs):4d}..{max(xs):4d}   "
                  f"{min(ys):4d}..{max(ys):4d}   {str(dict(cnt.most_common(2)))[:44]}")
        print()
        # las manchas pequenas y redondas son la pelota
        print("     Y las manchas PEQUEÑAS, que son las candidatas a pelota:")
        print()
        print("        px    x de .. a   y de .. a   colores")
        for g in ms:
            if not (1 <= len(g) <= 40):
                continue
            xs = [p[0] for p in g]
            ys = [p[1] for p in g]
            if max(xs) - min(xs) > 12 or max(ys) - min(ys) > 12:
                continue
            cnt = Counter(px[p[0], p[1]] for p in g)
            print(f"     {len(g):5d}   {min(xs):4d}..{max(xs):4d}   "
                  f"{min(ys):4d}..{max(ys):4d}   {str(dict(cnt.most_common(2)))[:44]}")
        print()

    # El clon dibuja la pelota como un cuadrado de (226,226,60). Se busca ese
    # color y los parecidos en el original, que es lo mas directo.
    print("  BUSQUEDA DIRECTA DEL COLOR DE LA PELOTA DEL CLON")
    print("  -----------------------------------------------")
    print()
    print("  El clon dibuja la pelota de (226,226,60). Y los colores del original")
    print("  mas cercanos a ese, ordenados por distancia:")
    print()
    todos = Counter(px[x, y] for y in range(h) for x in range(w))
    cerca = sorted(todos.items(),
                   key=lambda kv: sum((a - b) ** 2 for a, b in zip(kv[0], (226, 226, 60))))
    for c, n in cerca[:14]:
        d = sum((a - b) ** 2 for a, b in zip(c, (226, 226, 60))) ** 0.5
        ys = [y for y in range(h) if any(px[x, y] == c for x in range(w))]
        xs = [x for x in range(w) if any(px[x, y] == c for y in range(h))]
        print(f"     {str(c):18s} {n:5d} px   distancia {d:6.1f}   "
              f"filas {min(ys):3d}-{max(ys):3d}   x {min(xs):3d}-{max(xs):3d}")
    print()
    print("  El clon multiplica el radio por 1,53. Con eso:")
    print()
    print("     radio real de una pelota de tenis  0,033 m")
    print(f"     el clon usa                        {0.033*1.53:.4f} m de radio")
    print(f"     o sea {2*0.033*1.53*100:.1f} cm de diameter, que es el doble")
    print("     de una pelota de tenis de verdad.")
    print("     Ojo: el 1,53 no sale de medir el original, sino de compararlo a")
    print("     ojo. Hay que medirlo.")


if __name__ == "__main__":
    main()
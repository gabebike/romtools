# -*- coding: utf-8 -*-
"""Que poses ponen los jugadores DESPUES de un punto (ROM, sin suponer).

Toma de anim.json las ventanas en las que la pelota DESAPARECE (fin de punto
= ball tracker ausente) y lista las poses de cerca/lejos en los 160 frames
siguientes, contra el ciclo de espera medido (HALLAZGOS 15.8):

    espera cerca: 079446f5 -> 7e09ce42 -> 4ce8354f -> 7e09ce42
    espera lejos:  7b4bec33 -> 31028afa -> 7b4bec33 -> 2acc9615
    pasos cerca:   8cde04bd, 227cdaa9, 8750db39, 6c5b435b
    pasos lejos:   9558934a, d6f4f68c, b24bf5b8, 0f5d8640

Si tras el punto aparecen hashes FUERA de esos ciclos, esas son las poses de
reaccion (el usuario dice: el de arriba mirando hacia abajo y el de abajo
mirando hacia arriba).

USO:  python tras_punto.py
"""
import json
from pathlib import Path

SAL = Path(__file__).parent / "salida" / "anim"

ESPERA_C = {"079446f592dc", "7e09ce42c314", "4ce8354f8455"}
ESPERA_L = {"7b4bec330bc0", "31028afacec3", "2acc96157e33"}
PASOS_C = {"8cde04bd", "227cdaa9", "8750db39", "6c5b435b"}
PASOS_L = {"9558934a", "d6f4f68c", "b24bf5b8", "0f5d8640"}


def pref(h, base):
    return any(h.startswith(b) for b in base)


def main():
    d = json.loads((SAL / "anim.json").read_text(encoding="utf-8"))
    pelota = d["pelota"]           # [[f, x, y], ...]
    cerca = d["cerca"]             # [[hash, r0, dur], ...]
    lejos = d["lejos"]
    f0, f1 = d["frames"]

    # huecos SIN pelota (candidatos a muerte de punto / preparacion)
    bolas = sorted(int(p[0]) for p in pelota)
    en_bola = set(bolas)
    huecos = []
    a = None
    for f in range(f0, f1 + 1):
        hay = f in en_bola
        if not hay and a is None:
            a = f
        elif hay and a is not None:
            huecos.append((a, f - 1))
            a = None
    if a is not None:
        huecos.append((a, f1))
    largos = [(a, b) for a, b in huecos if b - a + 1 >= 130]
    print("huecos totales %d, >=130 f: %d" % (len(huecos), len(largos)))

    # indice de poses: para cada lado, lista ordenada de (r0, r0+dur, hash)
    def idx(lst):
        out = []
        for h, r0, dur in lst:
            out.append((int(r0), int(r0) + int(dur), h))
        out.sort()
        return out

    ic, il = idx(cerca), idx(lejos)

    def en_frame(seq, f):
        # binaria simple
        lo, hi = 0, len(seq) - 1
        while lo <= hi:
            m = (lo + hi) // 2
            if f < seq[m][0]:
                hi = m - 1
            elif f >= seq[m][1]:
                lo = m + 1
            else:
                return seq[m][2]
        return None

    def tira(seq, a, b):
        """runs (hash, n) recortando a [a, b]."""
        out = []
        for r0, r1, h in seq:
            x0, x1 = max(r0, a), min(r1, b + 1)
            if x0 < x1:
                if out and out[-1][0] == h:
                    out[-1][1] += x1 - x0
                else:
                    out.append([h, x1 - x0])
        return out

    n = 0
    for a, b in largos:
        n += 1
        if n > 14:
            break
        tc = tira(ic, a, a + 159)
        tl = tira(il, a, a + 159)
        print("\nhueco %d..%d (%d f)  punto previo termina en %d"
              % (a, b, b - a + 1, a - 1))
        print("  cerca: " + " ".join("%s x%d" % (h[:8], k) for h, k in tc))
        print("  lejos: " + " ".join("%s x%d" % (h[:8], k) for h, k in tl))
        raros_c = [h for h, _ in tc
                   if not pref(h, ESPERA_C | PASOS_C) ]
        raros_l = [h for h, _ in tl
                   if not pref(h, ESPERA_L | PASOS_L)]
        print("  fuera de ciclo cerca: %s" % sorted(set(raros_c)))
        print("  fuera de ciclo lejos: %s" % sorted(set(raros_l)))


if __name__ == "__main__":
    main()

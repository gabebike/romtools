# -*- coding: utf-8 -*-
"""Que poses ponen los jugadores DURANTE el marcador de punto (ROM).

Cruza:
  * salida/ventanas_marcador.json   (detecta_marcador.py: 153 f de marcador)
  * salida/anim/anim.json           (secuencias de poses cerca/lejos + pelota)
  * el fin del rally anterior       (el punto se da al morir la pelota)

Para cada ventana imprime las corridas de poses de cada lado desde el fin del
rally hasta el final del marcador, etiquetando contra lo medido en HALLAZGOS
15.8 (espera/pasos/saque) y marcando como INCONOCIDO lo que no encaje.

Si el usuario tiene razon (el de arriba mirando hacia abajo y el de abajo
hacia arriba), debe salir aqui una pose INCONOCIDA distinta en cada lado,
presente en (casi) todas las ventanas.

USO:  python ventanas_pose.py
"""
import json
from pathlib import Path

SAL = Path(__file__).parent / "salida"

ESPERA_C = {"079446f592dc", "7e09ce42c314", "4ce8354f8455"}
ESPERA_L = {"7b4bec330bc0", "31028afacec3", "2acc96157e33"}
PASOS_C = ["8cde04bd", "227cdaa9", "8750db39", "6c5b435b"]
PASOS_L = ["9558934a", "d6f4f68c", "b24bf5b8", "0f5d8640"]
SAQUE_C = "34d3a422e145"
SAQUE_L = "e8bbd039fdcc"
JUNK = ["89ec490d", "952072bf", "16bb09b8"]


def etiqueta(h, lado):
    if lado == "cerca":
        if h in ESPERA_C:
            return "E"
        if any(h.startswith(p) for p in PASOS_C):
            return "P"
        if h == SAQUE_C:
            return "S"
    else:
        if h in ESPERA_L:
            return "E"
        if any(h.startswith(p) for p in PASOS_L):
            return "P"
        if h == SAQUE_L:
            return "S"
    if any(h.startswith(p) for p in JUNK):
        return "J"
    return "?"


def idx(seq):
    out = [(int(r0), int(r0) + int(dur), h) for h, r0, dur in seq]
    out.sort()
    return out


def tira(seq, a, b):
    out = []
    for r0, r1, h in seq:
        x0, x1 = max(r0, a), min(r1, b + 1)
        if x0 < x1:
            if out and out[-1][0] == h:
                out[-1][1] += x1 - x0
            else:
                out.append([h, x1 - x0])
    return out


def main():
    d = json.loads((SAL / "anim" / "anim.json").read_text(encoding="utf-8"))
    ventanas = json.loads(
        (SAL / "ventanas_marcador.json").read_text(encoding="utf-8"))
    pel = sorted(int(p[0]) for p in d["pelota"])
    fin_rally = [pel[i - 1] for i in range(1, len(pel))
                 if pel[i] - pel[i - 1] > 8]
    ic, il = idx(d["cerca"]), idx(d["lejos"])

    print("ventanas: %d" % len(ventanas))
    usos = {}          # hash -> [ventanas en las que aparece]
    for w0, w1 in ventanas:
        cerc = [fr for fr in fin_rally if w0 - 90 <= fr < w0]
        punto = max(cerc) if cerc else w0 - 34
        tc = tira(ic, punto, w1)
        tl = tira(il, punto, w1)
        print("\nventana %d..%d (punto ~%d, +%d)" % (w0, w1, punto, w0 - punto))
        for lado, t in (("cerca", tc), ("lejos", tl)):
            partes = []
            for h, n in t:
                e = etiqueta(h, lado)
                partes.append("%s%s x%d" % (e, h[:8], n))
                if e == "?":
                    usos.setdefault(h, {}).setdefault(w0, []).append(
                        (lado, n))
            print("  %-6s %s" % (lado, " ".join(partes)))

    print("\n=== INCONOCIDOS (fuera de espera/pasos/saque) ===")
    for h, porv in sorted(usos.items(), key=lambda kv: -len(kv[1])):
        lados = sorted(set(l for v in porv.values() for l, _ in v))
        ej = [(w, v[0][0], v[0][1]) for w, v in sorted(porv.items())[:4]]
        print("  %s  en %2d ventanas  lados=%s  ej: %s"
              % (h, len(porv), lados, ej))


if __name__ == "__main__":
    main()

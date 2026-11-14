#!/usr/bin/env python3
"""Consulta el grafo exportado por Ghidra (romtools/ghidra/salida).

Uso:
    python que.py 819239              # ficha de una funcion
    python que.py --llama 819239      # quienes llaman a esa direccion
    python que.py --desde 819239      # a quienes llama
    python que.py --busca gravedad    # busca por nombre
    python que.py --cerca 8188A1      # funciones a +-32 bytes

Las direcciones se aceptan como 819239, 0x819239, 81:9239 o $81:9239.
Salida pensada para pegar en HALLAZGOS: nombre, tamano, llamadores y llamados.
"""

import csv
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")


def parse_dir(txt):
    t = txt.strip().lower().replace("$", "").replace("0x", "")
    if ":" in t:
        b, o = t.split(":", 1)
        return (int(b, 16) & 0xFF) << 16 | (int(o, 16) & 0xFFFF)
    return int(t, 16)


def cargar(nombre):
    ruta = os.path.join(BASE, nombre)
    if not os.path.exists(ruta):
        sys.exit("falta %s; corre antes importar.ps1" % ruta)
    with open(ruta, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(argv):
    if not argv:
        print(__doc__)
        return 2

    funciones = {int(f["entrada"], 16): f for f in cargar("funciones.csv")}
    llamadas = []
    for r in cargar("llamadas.csv"):
        llamadas.append((int(r["desde"], 16), int(r["hasta"], 16)))

    def ficha(a):
        f = funciones.get(a)
        if not f:
            print("%06X  (no es entrada de funcion)" % a)
            return
        print("%06X  %s  (%s bytes, %s)" % (a, f["nombre"], f["tamano"], f["convencion"]))
        quien = sorted({d for d, h in llamadas if h == a})
        hacia = sorted({h for d, h in llamadas if d == a})
        print("  llamada por : %s" % (", ".join("%06X" % x for x in quien) or "-"))
        print("  llama a     : %s" % (", ".join("%06X" % x for x in hacia) or "-"))

    modo = argv[0]
    if modo == "--llama":
        a = parse_dir(argv[1])
        quien = sorted({d for d, h in llamadas if h == a})
        for x in quien:
            f = funciones.get(x)
            print("%06X  %s" % (x, f["nombre"] if f else "?"))
        if not quien:
            print("nadie llama a %06X en el grafo exportado" % a)
        return 0
    if modo == "--desde":
        a = parse_dir(argv[1])
        hacia = sorted({h for d, h in llamadas if d == a})
        for x in hacia:
            f = funciones.get(x)
            print("%06X  %s" % (x, f["nombre"] if f else "?"))
        if not hacia:
            print("%06X no llama a nadie en el grafo exportado" % a)
        return 0
    if modo == "--busca":
        patron = argv[1].lower()
        for a, f in sorted(funciones.items()):
            if patron in f["nombre"].lower():
                print("%06X  %s  (%s bytes)" % (a, f["nombre"], f["tamano"]))
        return 0
    if modo == "--cerca":
        a = parse_dir(argv[1])
        for x, f in sorted(funciones.items()):
            if abs(x - a) <= 32:
                print("%06X  %+4d  %s" % (x, x - a, f["nombre"]))
        return 0

    ficha(parse_dir(modo))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

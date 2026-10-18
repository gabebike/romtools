# -*- coding: utf-8 -*-
"""Inspecciona la estructura de anim.json (claves, clips y rects).

USO:  python inspecciona_json.py [hash_prefijo]

Muestra el tipo/largo de cada clave top-level y, si se da un prefijo de
hash, sus entradas en 'frames', clips 'cerca'/'lejos' y 'poses'.
"""
import json
import sys
from pathlib import Path

RUTA = Path(__file__).parent / "salida" / "anim" / "anim.json"


def main():
    d = json.loads(RUTA.read_text(encoding="utf-8"))
    for k, v in d.items():
        if isinstance(v, dict):
            print("%-10s dict  %d claves, ej: %s"
                  % (k, len(v), list(v.keys())[:4]))
        elif isinstance(v, list):
            print("%-10s list  %d elems, ej: %s"
                  % (k, len(v), v[:2]))
        else:
            print("%-10s %s" % (k, str(v)[:60]))
    pref = sys.argv[1] if len(sys.argv) > 1 else "7e09ce42"
    print("--- entradas con prefijo", pref)
    for k in ("frames", "cerca", "lejos", "golpes", "puntos"):
        v = d.get(k)
        if isinstance(v, list):
            for i, e in enumerate(v):
                if pref in str(e):
                    print("[%s][%d] %s" % (k, i, str(e)[:200]))
        elif isinstance(v, dict):
            for kk, vv in v.items():
                if pref in str(vv):
                    print("[%s][%s] %s" % (k, kk, str(vv)[:200]))


if __name__ == "__main__":
    main()

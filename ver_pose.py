# -*- coding: utf-8 -*-
"""Extrae una pose del atlas de animacion y la guarda ampliada.

USO:  python ver_pose.py hash salida.png [esc=6]

Lee el rect de la pose en salida/anim/anim.json y recorta esa region del
atlas (salida/anim/atlas.png), ampliada con NEAREST para poder ver la
orientacion (cara vs espaldas) del sprite.
"""
import json
import sys
from pathlib import Path

from PIL import Image

BASE = Path(__file__).parent / "salida" / "anim"


def main():
    h = sys.argv[1]
    salida = Path(sys.argv[2])
    esc = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    doc = json.loads((BASE / "anim.json").read_text(encoding="utf-8"))
    p = doc["poses"].get(h)
    if p is None or "png" not in p:
        print("pose no encontrada:", h)
        return
    print("hash %s lado=%s %sx%s png=%s" %
          (h, p.get("lado", "?"), p.get("w", "?"), p.get("h", "?"),
           p["png"]))
    atlas = Image.open(BASE / p["png"])
    rec = atlas.resize((atlas.width * esc, atlas.height * esc),
                       Image.NEAREST)
    rec.save(salida)
    print("escrito:", salida, rec.size)


if __name__ == "__main__":
    main()

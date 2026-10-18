# -*- coding: utf-8 -*-
"""Pone lado a lado lo renderizado en un frame y la pose fuente del ROM.

USO:  python compara_pose.py frame.png x0 y0 x1 y1 hash salida.png [esc=8]

Recorta (x0,y0,x1,y1) del frame a escala 256x224 (NEAREST), lo pone al
lado de la pose fuente (salida/anim/poses/p<hash>.png) con los pies
alineados abajo y ambos ampliados con NEAREST a la misma escala.
"""
import json
import sys
from pathlib import Path

from PIL import Image

BASE = Path(__file__).parent / "salida" / "anim"


def main():
    frame = sys.argv[1]
    x0, y0, x1, y1 = (int(v) for v in sys.argv[2:6])
    h = sys.argv[6]
    salida = Path(sys.argv[7])
    esc = int(sys.argv[8]) if len(sys.argv) > 8 else 8
    a = Image.open(frame).convert("RGB")
    if a.size != (256, 224):
        a = a.resize((256, 224), Image.NEAREST)
    vent = a.crop((x0, y0, x1, y1))
    doc = json.loads((BASE / "anim.json").read_text(encoding="utf-8"))
    p = doc["poses"][h]
    pose = Image.open(BASE / p["png"]).convert("RGBA")
    print("ventana %sx%s  pose %s %sx%s lado=%s"
          % (vent.width, vent.height, h, pose.width, pose.height,
             p.get("lado", "?")))
    # lienzo: fondo magenta para ver los bordes, pies alineados abajo
    alto = max(vent.height, pose.height)
    ancho = vent.width + 4 + pose.width
    lienzo = Image.new("RGBA", (ancho, alto), (255, 0, 255, 255))
    lienzo.paste(vent, (0, alto - vent.height))
    lienzo.paste(pose, (vent.width + 4, alto - pose.height), pose)
    lienzo = lienzo.resize((ancho * esc, alto * esc), Image.NEAREST)
    lienzo.convert("RGB").save(salida)
    print("escrito:", salida, lienzo.size)


if __name__ == "__main__":
    main()

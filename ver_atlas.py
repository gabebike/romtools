# -*- coding: utf-8 -*-
"""Extrae del atlas DEL JUEGO las rects de unos hashes y las amplia.

USO:  python ver_atlas.py hash1 [hash2 ...] [esc=8]

Lee assets/anim/anim_acciones.json (formato del juego: poses con 'rect'),
recorta cada rect de assets/anim/anim_atlas.png y la guarda ampliada en
Temp como at_<hash>.png para compararla con poses/p<hash>.png.
"""
import json
import sys
from pathlib import Path

from PIL import Image

PROY = Path(r"R:\Documents\Proyecto predeterminado"
            r"\smash-tennis-godot\assets\anim")
SALIDA = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")


def main():
    esc = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 8
    hashes = [a for a in sys.argv[1:] if not a.isdigit()]
    doc = json.loads((PROY / "anim_acciones.json").read_text(
        encoding="utf-8"))
    print("claves top:", list(doc.keys())[:10])
    atlas = Image.open(PROY / "anim_atlas.png").convert("RGBA")
    print("atlas:", atlas.size)
    ps = doc.get("poses", {})
    print("n poses:", len(ps))
    for h in hashes:
        p = ps.get(h)
        if p is None:
            # ¿clave corta?
            cortas = [k for k in ps if k.startswith(h)]
            if not cortas:
                print("hash no encontrado:", h)
                continue
            h = cortas[0]
            p = ps[h]
        r = p.get("rect")
        print("%s lado=%s rect=%s" % (h, p.get("lado", "?"), r))
        if r is None:
            continue
        rec = atlas.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))
        rec = rec.resize((r[2] * esc, r[3] * esc), Image.NEAREST)
        out = SALIDA / ("at_%s.png" % h[:8])
        rec.convert("RGB").save(out)
        print("  escrito:", out)


if __name__ == "__main__":
    main()

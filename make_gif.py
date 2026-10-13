#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_gif.py - Une los PNG que guarda el clon con --grabar en un GIF.

POR QUE
=======
Las capturas sueltas (`--captura`) dicen como se VE un frame, pero no como
se MUEVE el juego: el paneo, el saque automatico de la IA y la pelota solo
se entienden viendo la secuencia.  Este script coge los frames que guarda

    SmashTennis --pista=estadio --grabar=0:300:C:\\temp\\demo\\f_

y hace un GIF de ellos, a la cadencia original (60 frames/s) o bajada.

PALETA GLOBAL
=============
Un GIF por frame con su propia paleta parpadea (cada frame cuantiza a su
manera).  Aqui se cuantiza UNA sola vez, con la paleta del frame del medio,
y se la aplica a todos: mismo mapeo de colores en todo el clip.

USO:
    python make_gif.py <prefijo> <salida.gif> [cadencia] [escala]

    <prefijo>   por ejemplo C:\\temp\\demo\\f_   (busca f_0000.png, ...)
    <salida.gif>
    [cadencia]  1 = 60 fps (default), 2 = 30 fps, 3 = 20 fps...
    [escala]    1.0 = tamano de la ventana (768x672).  0.3333 = 256x224,
                el tamano nativo del original, que es el pixel exacto.
"""

import sys
from pathlib import Path

from PIL import Image


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    prefijo = Path(sys.argv[1])
    salida = Path(sys.argv[2])
    cadencia = max(1, int(sys.argv[3])) if len(sys.argv) > 3 else 1
    escala = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0

    frames = sorted(prefijo.parent.glob(prefijo.name + "*.png"))
    if not frames:
        print(f"no hay frames con prefijo {prefijo}")
        return 1
    usados = frames[::cadencia]
    print(f"{len(frames)} frames, se usan {len(usados)} de cada {cadencia}")

    # la paleta sale del frame del medio y se aplica a todos
    base = Image.open(usados[len(usados) // 2]).convert("RGB")
    if escala != 1.0:
        w = round(base.width * escala)
        h = round(base.height * escala)
        base = base.resize((w, h), Image.NEAREST)
    paleta = base.quantize(colors=255)

    imgs = []
    for i, f in enumerate(usados):
        im = Image.open(f).convert("RGB")
        if escala != 1.0:
            im = im.resize((base.width, base.height), Image.NEAREST)
        imgs.append(im.quantize(palette=paleta))
        if i % 30 == 0:
            print(f"  frame {i}/{len(usados)}")

    # duration en ms por frame del GIF: la cadencia mantiene el tiempo real
    dur = round(1000.0 * cadencia / 60.0)
    imgs[0].save(salida, save_all=True, append_images=imgs[1:],
                 duration=dur, loop=0, optimize=True)
    print(f"-> {salida}  ({salida.stat().st_size / 1024:.0f} KB, "
          f"{imgs[0].width}x{imgs[0].height}, {len(imgs)} frames a {dur} ms)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

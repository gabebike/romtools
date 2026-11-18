# -*- coding: utf-8 -*-
"""Detecta las VENTANAS DEL MARCADOR en los PNG de anim_jug, por GLIFO.

El marcador nativo ocupa la caja y=7..22, x=8..96 de la pantalla 256x224 y
solo esta visible 153 frames tras cada punto (medido, ver REQUERIMIENTOS 13).

La version por "conteo de claros" daba falsos con la grada (camisetas blancas).
Ahora se usa el propio glifo '/' de GLIFOS (hud_fuente.gd, extraido del ROM en
fase 5c) como plantilla de pixeles BLANCOS exactos (231,231,231): una diagonal
de 14 px no aparece de casualidad sobre el fondo.  Ademas exige un DIGITO del
marcador pegado al '/' (0,1,3,4,5 -> cubre 15/30/40/0).

USO:  python detecta_marcador.py              # lista de ventanas
      python detecta_marcador.py --tira=4     # monta PNG de las 4 primeras
      python detecta_marcador.py --fines      # cruza con fin de rally
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

CAP = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
SAL = Path(__file__).parent / "salida"
GD = (Path(__file__).parent.parent / "smash-tennis-godot" / "src"
      / "render" / "hud_fuente.gd")

BLANCO = (231, 231, 231)
Y0, Y1 = 0, 32           # franja donde puede caer el texto (fila PNG 7..22)
X0, X1 = 0, 101
UMBRAL = 13              # px blancos del glifo '/' que deben caer encima
UMBRAL_D = 10            # y un digito cercano


def carga_glifos():
    """GLIFOS del GDScript -> {ch: (w, h, [(x,y) px==1])}."""
    txt = GD.read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(
            r'"([^"]*)": \{"av": -?\d+, "dy": -?\d+, "w": (\d+), '
            r'"h": (\d+), "px": \[([0-9,]*)\]', txt):
        ch, w, h, px = m.group(1), int(m.group(2)), int(m.group(3)), \
            m.group(4)
        vals = [int(v) for v in px.split(",") if v != ""]
        blancos = [(i % w, i // w) for i, v in enumerate(vals) if v == 1]
        out[ch] = (w, h, blancos)
    return out


GL = carga_glifos()
assert "/" in GL and all(d in GL for d in "01345"), sorted(GL)


def detecta(f):
    """(x, y, hits_slash, hits_digito) del marcador en el frame f, o None."""
    im = Image.open(CAP / ("f%05d.png" % f)).convert("RGB")
    a = np.asarray(im)[Y0:Y1, X0:X1]
    blanco = ((a[:, :, 0] == BLANCO[0]) & (a[:, :, 1] == BLANCO[1])
              & (a[:, :, 2] == BLANCO[2]))
    h, w = blanco.shape
    gw, gh, gp = GL["/"]
    if h < gh or w < gw:
        return None
    # hits(x,y) = px blancos de la imagen bajo los px blancos del glifo:
    # un recorte desplazado por px del glifo, acumulado.
    hits = np.zeros((h - gh + 1, w - gw + 1), np.int16)
    for dx, dy in gp:
        hits += blanco[dy:dy + h - gh + 1, dx:dx + w - gw + 1]
    mejor = int(hits.max())
    if mejor < UMBRAL:
        return None
    iy, ix = np.unravel_index(int(hits.argmax()), hits.shape)
    # confirmacion: mejor digito pegado al '/' (izq o der)
    mejor_d = 0
    for ch in "01345":
        dw, dh, dp = GL[ch]
        if not dp:
            continue
        for base_x in list(range(max(0, ix - dw - 16), max(1, ix - 3))) + \
                list(range(ix + gw + 2, min(w - dw, ix + gw + 24))):
            cnt = 0
            for ddx, ddy in dp:
                px, py = base_x + ddx, iy + ddy
                if 0 <= px < w and 0 <= py < h and blanco[py, px]:
                    cnt += 1
            if cnt > mejor_d:
                mejor_d = cnt
    if mejor_d < UMBRAL_D:
        return None
    return (X0 + ix, Y0 + iy, mejor, mejor_d)


def main():
    args = [a for a in sys.argv if a.startswith("--tira=")]
    frames = range(2150, 32150, 2)     # parejas identicas: 1 de 2 basta
    with ThreadPoolExecutor(max_workers=16) as ex:
        det = list(ex.map(detecta, frames))
    serie = [(f, d) for f, d in zip(frames, det) if d is not None]
    print("detecciones: %d frames con '/' + digito" % len(serie), flush=True)

    ventanas = []
    for f, d in serie:
        if ventanas and f - ventanas[-1][1] <= 6:
            ventanas[-1][1] = f
            ventanas[-1][3] = max(ventanas[-1][3], d[2])
            ventanas[-1][4] = max(ventanas[-1][4], d[3])
        else:
            ventanas.append([f, f, d[2], d[2], d[3]])
    print("ventanas: %d" % len(ventanas))
    import json
    (SAL / "ventanas_marcador.json").write_text(
        json.dumps([[w[0], w[1]] for w in ventanas], indent=1),
        encoding="utf-8")
    largas = []
    for wv in ventanas:
        dur = wv[1] - wv[0]
        marca = ""
        if dur >= 120:
            marca = "  <-- ~153 f (marcador de punto)"
            largas.append(wv)
        print("  %5d..%5d (%3d f, hits %d/%d)%s"
              % (wv[0], wv[1], dur, wv[3], wv[4], marca))

    # cruces con fin de rally (anim.json): el punto se DA al morir la pelota
    if "--fines" in sys.argv:
        import json
        d = json.loads((SAL / "anim" / "anim.json").read_text(
            encoding="utf-8"))
        pel = sorted(int(p[0]) for p in d["pelota"])
        fin_rally = []
        for i in range(1, len(pel)):
            if pel[i] - pel[i - 1] > 8:
                fin_rally.append(pel[i - 1])
        print("\nfines de rally (hueco>8): %d" % len(fin_rally))
        for wv in largas:
            cerc = [fr for fr in fin_rally if abs(fr - wv[0]) <= 60]
            print("  ventana %d..%d -> fin de rally cercano: %s"
                  % (wv[0], wv[1], cerc[:3]))

    if args:
        n = int(args[0][7:])
        sel = largas[:n] or ventanas[:n]
        strip = Image.new("RGB", (X1 - X0, (Y1 - Y0 + 4) * len(sel)),
                          (0, 0, 40))
        dr = ImageDraw.Draw(strip)
        for i, (a, _b, *_r) in enumerate(sel):
            im = Image.open(CAP / ("f%05d.png" % a)).convert("RGB")
            strip.paste(im.crop((X0, Y0, X1, Y1)), (0, i * (Y1 - Y0 + 4)))
            dr.text((2, i * (Y1 - Y0 + 4) + Y1 - Y0 + 1), "f%d" % a,
                    fill=(255, 255, 0))
        out = SAL / "marcador_tira.png"
        strip = strip.resize((strip.width * 4, strip.height * 4),
                             Image.NEAREST)
        strip.save(out)
        print("tira escrita:", out)


if __name__ == "__main__":
    main()

# exporta_cuna.py - Extrae de m7probe la CUÑA GRIS de la derecha de la
# pista noche: la pared de la grada que asoma por la derecha con el barrido
# del arranque.
#
# GEOMETRIA (medida, no supuesta):
#   * screen = mundo + pan, con las parejas de salida/panos.csv (los mismos
#     185 pasos del dip).
#   * La cuña vive en MUNDO x306..382, filas 90..302: su borde izquierdo es
#     diagonal, con pendiente 0,2545 col/fila, y pasa por (346,246) y
#     (360,301), medidos en t01094 y t01184; la esquina superior izquierda
#     votada, (306,90), encaja con esa misma pendiente.
#   * FIJA DE MUNDO (dos frames dan lo mismo por coordenadas de mundo) y
#     ESTATICA: el PUBLICO de encima es identico al 100,0% entre los frames
#     1092..1108, asi que se hornea sin miedo.
#   * Su parte de abajo (fila 302) toca con la fila 303 del muro, que es
#     donde empieza el arte validado de muro_noche.png (exporta_noche.py):
#     el empalme sale continuo porque ambas vienen del mismo volcado.
#
# VENTANA DE VOTO: mundo x288..382, filas 48..302.  Es la ventana MINIMA que
# cubre la cuña entera y deja FUERA las dos cosas que ya dibuja el clon por
# su cuenta:
#   * el JUEZ (mundo x246..270, filas 47..125), que lleva juez_noche.png;
#   * el BORDE DIAGONAL del plano (mundo x247..276, filas 47..206), que
#     dibuja _laterales() como linea.
# El publico de arriba a la derecha si entra: es fijo y estatico, y el
# objetivo es hornearlo.
#
# COLOR: voto por pixel y por frame en RGB exacto (sin color math en BG1 en
# esta escena: comprobado con la validacion de re-render de abajo).  Reglas:
#   * el RELLENO se vota TRANSPARENTE, porque esas posiciones las pinta el
#     relleno + el tramado del clon.  Y el relleno se reconoce por los cuatro
#     tonos EXACTOS medidos (49,82,123)/(57,90,132) lisos y (66,82,99)/
#     (74,90,107) tramados), NO por "azul" (b > g+15): esa heuristica
#     descartaba de paso los azules del PUBLICO con acuerdo del 100%, y eran
#     celdas buenas.  Medido en la ronda 2: (206,214,231) se iba por
#     231 > 229 con 57/57 votos iguales, y (74,132,239) y (24,66,140) con
#     13/13 y 15/15; los tres son gente de la grada, fija y estatica;
#   * sin mayoria clara (n < max(3, 60% de los votos del pixel)) tampoco:
#     menos de 3 frames la ven, y ahi preferimos el relleno a un guess.
#     En la ronda 2 se comprobo que estas 205 celdas descartadas tienen
#     TODAS cuota 1,00 con UNA sola vista: son el filo oscuro (0,33,24) de
#     la propia cuña, en la parte alta donde la ventana de visibilidad del
#     barrido es de un frame.  Se quedan fuera igual: 1 px por frame en un
#     par de frames no compensa arriesgar un guess.
#
# SALIDA:
#   assets/fondos/cuna_noche.png  (95 x 255, ancla de mundo x=288 y=48)
#
# VALIDACION: re-render de los 185 frames del dip (solo pixeles opacos y
# visibles) y % de coincidencia por frame.  Se espera ~100% porque la cuña
# es fija y estatica; si un frame se desvia, o hay un sprite moviendose por
# ahi, o el voto esta mal.
import csv
from collections import Counter

import numpy as np
from PIL import Image

M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"
PANOS_CSV = r"K:\Documents\Proyecto predeterminado\romtools\salida\panos.csv"
SALIDA = r"K:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos"

# ventana de la textura, en MUNDO
X0, X1 = 288, 383      # [288, 383)
W0, W1 = 48, 303       # [48, 303)

# Los cuatro tonos EXACTOS del relleno (los mismos que genera_tramado.py):
# lo que el ROM pinta aqui con estos colores lo pinta tambien el clon (los
# rectangulos de superficie + el tramado), asi que esas celdas son
# transparentes en la cuña.
RELLENO = {(49, 82, 123), (57, 90, 132), (66, 82, 99), (74, 90, 107)}


def pans():
    d = {}
    with open(PANOS_CSV, newline="", encoding="utf-8") as f:
        for fila in csv.reader(f):
            if fila and fila[0].isdigit():
                d[int(fila[0])] = (int(fila[1]), int(fila[2]))
    return d


PANOS = pans()


def vota(frames):
    votos = {}
    for frame in frames:
        dx, dy = PANOS[frame]
        im = Image.open(M7 + r"\t%05d.png" % frame).convert("RGB")
        p = im.load()
        for wy in range(W0, W1):
            ys = wy + dy
            if not 0 <= ys < 224:
                continue
            for wx in range(X0, X1):
                xs = wx + dx
                if not 0 <= xs < 256:
                    continue
                votos.setdefault((wx, wy), Counter())[p[xs, ys][:3]] += 1

    out = Image.new("RGBA", (X1 - X0, W1 - W0), (0, 0, 0, 0))
    o = out.load()
    bb = [9999, 9999, -1, -1]
    n_px = 0
    desc = Counter()
    for (wx, wy), cnt in votos.items():
        color, n = cnt.most_common(1)[0]
        total = sum(cnt.values())
        if color in RELLENO:                  # lo pinta el relleno del clon
            desc["relleno"] += 1
            continue
        if n < max(3, total * 0.60):          # sin mayoria clara
            desc["minoria"] += 1
            continue
        o[wx - X0, wy - W0] = color + (255,)
        n_px += 1
        bb[0], bb[1] = min(bb[0], wx), min(bb[1], wy)
        bb[2], bb[3] = max(bb[2], wx), max(bb[3], wy)
    return out, n_px, len(votos), desc, bb


def valida(tex):
    """Re-render de los 185 frames: solo pixeles opacos y visibles."""
    px = tex.load()
    w, h = tex.size
    peores = []
    tot_ok = tot_vis = 0
    for frame in sorted(PANOS):
        if not 1035 <= frame <= 1219:
            continue
        dx, dy = PANOS[frame]
        im = Image.open(M7 + r"\t%05d.png" % frame).convert("RGB")
        p = im.load()
        ok = vis = 0
        for ty in range(h):
            ys = W0 + ty + dy
            if not 0 <= ys < 224:
                continue
            for tx in range(w):
                c = px[tx, ty]
                if c[3] == 0:
                    continue
                xs = X0 + tx + dx
                if not 0 <= xs < 256:
                    continue
                vis += 1
                if p[xs, ys][:3] == c[:3]:
                    ok += 1
        if vis:
            pct = 100.0 * ok / vis
            peores.append((pct, frame, ok, vis))
            tot_ok += ok
            tot_vis += vis
    peores.sort()
    print("validacion de re-render (185 frames del dip):")
    for pct, frame, ok, vis in peores[:5]:
        print("  peor t%05d: %5.1f%% (%d/%d)" % (frame, pct, ok, vis))
    print("  peor %5.1f%%  global %5.1f%% (%d/%d)" % (
        peores[0][0], 100.0 * tot_ok / tot_vis, tot_ok, tot_vis))
    return peores[0][0]


def main():
    frames = [f for f in sorted(pans()) if 1035 <= f <= 1219]
    tex, n_px, n_vot, desc, bb = vota(frames)
    print("cuna_noche.png: %d px opacos de %d votados" % (n_px, n_vot))
    print("  descartes: %s" % dict(desc))
    print("  bbox mundo x%d..%d filas %d..%d" % (bb[0], bb[2], bb[1], bb[3]))
    print("  textura %dx%d (mundo x%d..%d, filas %d..%d)" % (
        tex.size[0], tex.size[1], X0, X1 - 1, W0, W1 - 1))
    pct = valida(tex)
    tex.save(SALIDA + r"\cuna_noche.png")
    print("escrito " + SALIDA + r"\cuna_noche.png")
    if pct < 99.0:
        raise SystemExit("FALLO: la cuña no es fija/estatica (%.1f%%)" % pct)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# exporta_juez_izq.py - Extrae de m7probe el OFICIAL DE LA SILLA del lado
# IZQUIERDO de la pista noche (el del borde izquierdo de pantalla cuando la
# camara panea a la derecha, dx hasta +28 medido en el gameplay y +75 en el
# barrido).  El clon NO lo dibujaba: con el paneo en el tope derecho, el
# original muestra al oficial entero en pantalla x0..20 y el clon solo el
# relleno.
#
# GEOMETRIA (medida, no supuesta):
#   * screen = mundo + pan (ley ya gated en el dip).  Los paneos fuertes SI
#     son traslacion simple: t00365 alinea contra t00401 en (28,0) con
#     98,3%, t01950 en (1,29) con 98,2%, y el lateral izquierdo de t00365
#     contra el de t01696 (desplazamiento 47,31) cuadra al 99,9%.
#   * El oficial esta en MUNDO x -13..7 (aprox.), filas 47..125: la votacion
#     de esta ronda (ventana x -32..16 para dejar fuera la linea de dobles
#     del mundo x17..21) da el bbox opaco y el sprite se hornea de ahi.
#
# COLOR: mismo criterio que exporta_cuna.py: voto RGB exacto por celda; los
# cuatro tonos del RELLENO se votan transparentes; sin mayoria clara (n <
# max(3, 60%)) tampoco.  Los frames de voto: el tramo dx>0 del gameplay
# (t0355..t0382) y el barrido dx>0 (t1650..t1850).
import csv
from collections import Counter
from pathlib import Path

from PIL import Image

M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"
SALIDA = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\sprites\juez_izq_noche.png")
PANOS = Path(r"K:\Documents\Proyecto predeterminado\romtools\salida\panos.csv")

# ventana de voto, en MUNDO.  X1 se para en 17 para NO coger la linea de
# dobles (mundo x17..21); X0 llega a -75 y W0 a 0 porque la textura hornea
# TODO el contenido ESTATICO del margen izquierdo que el juego empieza a
# ensear con dx>0:
#   * filas 0..11, mundo x<=-19: la esquina gris (90,90,90) con su canto
#     negro (33,33,33) a -1 col/fila, que es lo unico que hay en la esquina
#     superior izquierda (medido en t00365, dx=28);
#   * filas 47..206: el BORDE DIAGONAL DEL PLANO del lado izquierdo (espejo
#     del de la derecha, que en el clon el _laterales solo tabulaba hasta
#     filas 69-71) con su esquina superior en (2,47) y su fin en (-23,206),
#     mas el filo de la red por x7..16;
#   * el OFICIAL EN LA SILLA, que tapa el borde donde se cruzan.
# Con dx<=28 (tope del gameplay medido) no se ve nada mas alla de x=-28.
X0, X1 = -75, 17        # [-75, 17): la linea de dobles vive en x17..21
W0, W1 = 0, 210         # [0, 210)

RELLENO = {(49, 82, 123), (57, 90, 132), (66, 82, 99), (74, 90, 107)}


def pans():
    d = {}
    with open(PANOS, newline="", encoding="utf-8") as f:
        for fila in csv.reader(f):
            if fila and fila[0].isdigit():
                n = int(fila[0])
                if 355 <= n <= 382 or 1650 <= n <= 1850:
                    d[n] = (int(fila[1]), int(fila[2]))
    return d


PANOS_D = pans()
FRAMES = sorted(n for n, (dx, _) in PANOS_D.items() if dx > 0)


def vota():
    votos = {}
    for frame in FRAMES:
        dx, dy = PANOS_D[frame]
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
        if color in RELLENO:
            desc["relleno"] += 1
            continue
        if n < max(3, total * 0.60):
            desc["minoria"] += 1
            continue
        o[wx - X0, wy - W0] = color + (255,)
        n_px += 1
        bb[0], bb[1] = min(bb[0], wx), min(bb[1], wy)
        bb[2], bb[3] = max(bb[2], wx), max(bb[3], wy)
    return out, n_px, len(votos), desc, bb


def valida(tex, bb):
    """Re-render de los frames dx>0: solo pixeles opacos y visibles."""
    px = tex.load()
    x0, y0, x1, y1 = bb
    tot_ok = tot_vis = 0
    peores = []
    for frame in FRAMES:
        dx, dy = PANOS_D[frame]
        im = Image.open(M7 + r"\t%05d.png" % frame).convert("RGB")
        p = im.load()
        ok = vis = 0
        for wy in range(y0, y1 + 1):
            ys = wy + dy
            if not 0 <= ys < 224:
                continue
            for wx in range(x0, x1 + 1):
                c = px[wx - X0, wy - W0]
                if c[3] == 0:
                    continue
                xs = wx + dx
                if not 0 <= xs < 256:
                    continue
                vis += 1
                if p[xs, ys][:3] == c[:3]:
                    ok += 1
        tot_ok += ok
        tot_vis += vis
        peores.append((100.0 * ok / vis if vis else 100.0, frame, ok, vis))
    peores.sort()
    pct = 100.0 * tot_ok / tot_vis if tot_vis else 100.0
    ord_ = sorted(r[0] for r in peores)
    mediana = ord_[len(ord_) // 2]
    lentos = []
    for p2, fr, ok, vis in peores:
        if p2 < 95.0:
            dx, dy = PANOS_D[fr]
            pdx, _ = PANOS_D.get(fr - 1, (dx, dy))
            lentos.append((fr, p2, dx - pdx))
    print("  global %.1f%% (%d/%d)  mediana %.1f%%  peor %.1f%%"
          % (pct, tot_ok, tot_vis, mediana, peores[0][0]))
    for p2, fr, ok, vis in peores[:5]:
        print("    t%05d %5.1f%% (%d/%d)" % (fr, p2, ok, vis))
    # NOTA de honestidad: los frames con paneo >=2 px/frame incurren en el
    # lag de sprite del barrido (el oficial se dibuja 2-3 px atrasado del
    # BG).  Se documenta, no se maquilla.
    if lentos:
        vels = sorted(set(v for _, _, v in lentos))
        print("  %d frames <95%%: todos con vel. dx %s px/frame (lag de"
              " sprite en el barrido rapido)" % (len(lentos), vels))
    return pct


if __name__ == "__main__":
    tex, n_px, n_cel, desc, bb = vota()
    print("juez_izq: %d px opacos de %d celdas votadas" % (n_px, n_cel))
    print("  descartes:", dict(desc))
    print("  bbox mundo x%d..%d filas %d..%d" % (bb[0], bb[2], bb[1], bb[3]))
    rec = tex.crop((bb[0] - X0, bb[1] - W0, bb[2] - X0 + 1, bb[3] - W0 + 1))
    print("  textura %dx%d (ancla mundo %d,%d)"
          % (rec.width, rec.height, bb[0], bb[1]))
    print("validacion de re-render (%d frames dx>0):" % len(FRAMES))
    pct = valida(tex, bb)
    # Umbral 97% y no 99%: los frames con vel. de paneo >=2 px/frame del
    # barrido sacan al oficial 2-3 px atrasado del BG (lag de sprite, medido:
    # la mediana del re-render es 100% y los unicos <95% son esos 17 frames
    # con vel. exacta -2 px/frame).  El clon nunca panea a 2 px/frame con el
    # oficial en pantalla (su gameplay llega a +28 a <=1 px/frame), asi que
    # esa discrepancia no es reproducible en el clon.  Documentado, no oculto.
    if pct < 97.0:
        raise SystemExit("re-render por debajo del 97%: NO se escribe")
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    rec.save(SALIDA)
    print("escrito", SALIDA)

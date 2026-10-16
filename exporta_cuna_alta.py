#!/usr/bin/env python3
# exporta_cuna_alta.py - Extrae de m7probe el CUÑA/CANTIL GRIS de la derecha
# EN SU TRAMO ALTO (mundo y0..145), que el clon no pintaba.
#
# POR QUE ESTE FICHERO
# ====================
# Medido con la reconstruccion de mundo de t00075 (paneo -59,+39 confirmado
# al 97,9% por busqueda exhaustiva): el original ahi muestra el muro gris de
# la grada de la derecha (90,90,90 con canto negro y juntas) como un cuña
# diagonal que arranca en el mundo (268,1) y va estrechandose hasta (314,96),
# donde se empalma con la cola de cuna_noche.png (opaca desde mundo (306,90)).
# El clon pintaba TODO eso de relleno azul: 1.449 px malos solo en la ventana
# (219..248, 32..127) de pantalla, y el frame entero t00075 casaba al 93,8%.
#
# LA DIFERENCIA CON exporta_juez_izq.py: AQUI NO SE DESCARTA EL RELLENO.
# ==========================================================================
# En el margen izquierdo el relleno y el tramado del clon ya eran correctos
# (la cuña izquierda esta dentro de la fase1/fase4 del tramado), asi que los
# cuatro tonos de RELLENO se votaban transparentes.  En ESTA zona (mundo
# x256..382, y0..145) el tramado del clon NO TIENE VOTOS: la fase1 solo cubre
# x<=255 y la fase2 el dip, cuyo dy -146..-159 no desciende de y146.  El
# original si trae puntos ahi (medido: (312,120) = (74,90,107), tono de
# tramado), y el relleno plano del clon no los reproduce.  Por eso aqui se
# vota el color EXACTO de cada celda (relleno, punto y muro incluidos) y solo
# se deja transparente sin mayoria clara.
#
# GEOMETRIA (medida, no supuesta)
# ===============================
#   * screen = mundo + pan (ley gated en el dip y reconfirmada en la intro).
#   * Ventana X 256..382 (a la derecha del plano, que acaba en x276 y cuya
#     linea de dobles vive en x(ym)=250+(ym-46)*0,1592 <= 263 para y<=145),
#     filas 0..145.  La fila -1 arriba queda para banda_alta (mundo -42..-1)
#     y la 146+ para cuna/muro, que ya tienen su arte validado.
#   * x319..382 y0..99 no los ve NINGUN frame del probe (habria que juntar
#     dx<=-64 con dy>=-100 y el probe no lo hace): quedan transparentes y
#     documentado.  Lo que SI alcanza el dip intermedio (x hasta ~355 en
#     y100..145) y la intro (x hasta 318) se vota.
#
# VOTOS: los 2400 frames del probe; por celda solo cuentan los frames donde
# la celda cae en pantalla (mismo filtro de visibilidad que juez_izq).
# Umbral: mayoria >= max(3, 60% de los votos de esa celda).
import csv
from collections import Counter
from pathlib import Path

from PIL import Image

M7 = r"K:\Documents\Mesen2\LuaScriptData\m7probe"
SALIDA = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot"
              r"\assets\fondos\cuna_alta_noche.png")
PANOS = Path(r"K:\Documents\Proyecto predeterminado\romtools\salida\panos.csv")

X0, X1 = 256, 383        # [256, 383): a la derecha del plano
W0, W1 = 0, 146          # [0, 146):  la 146+ es de cuna/muro


def pans():
    d = {}
    with open(PANOS, newline="", encoding="utf-8") as f:
        for fila in csv.reader(f):
            if fila and fila[0].isdigit():
                d[int(fila[0])] = (int(fila[1]), int(fila[2]))
    return d


PANOS_D = pans()
FRAMES = sorted(PANOS_D)


def vota():
    votos = {}
    for frame in FRAMES:
        dx, dy = PANOS_D[frame]
        # recorte visible de la ventana en pantalla (una sola pasada por frame)
        sx0, sx1 = max(X0 + dx, 0), min(X1 + dx, 256)
        sy0, sy1 = max(W0 + dy, 0), min(W1 + dy, 224)
        if sx0 >= sx1 or sy0 >= sy1:
            continue
        im = Image.open(M7 + r"\t%05d.png" % frame).convert("RGB")
        px = im.load()
        for wy in range(sy0 - dy, sy1 - dy):
            ys = wy + dy
            for wx in range(sx0 - dx, sx1 - dx):
                cnt = votos.get((wx, wy))
                if cnt is None:
                    cnt = votos[(wx, wy)] = Counter()
                cnt[px[wx + dx, ys][:3]] += 1

    out = Image.new("RGBA", (X1 - X0, W1 - W0), (0, 0, 0, 0))
    o = out.load()
    bb = [9999, 9999, -1, -1]
    n_px = 0
    desc = Counter()
    for (wx, wy), cnt in votos.items():
        color, n = cnt.most_common(1)[0]
        total = sum(cnt.values())
        if n < max(3, total * 0.60):
            desc["minoria"] += 1
            continue
        o[wx - X0, wy - W0] = color + (255,)
        n_px += 1
        bb[0], bb[1] = min(bb[0], wx), min(bb[1], wy)
        bb[2], bb[3] = max(bb[2], wx), max(bb[3], wy)
    desc["mayoria"] = n_px
    return out, n_px, len(votos), desc, bb


def valida(tex, bb):
    """Re-render de TODOS los frames votados: solo pixeles opacos y visibles."""
    px = tex.load()
    x0, y0, x1, y1 = bb
    tot_ok = tot_vis = 0
    peores = []
    for frame in FRAMES:
        dx, dy = PANOS_D[frame]
        im = Image.open(M7 + r"\t%05d.png" % frame).convert("RGB")
        p = im.load()
        ok = vis = 0
        for wy in range(max(y0, -dy), min(y1 + 1, 224 - dy)):
            for wx in range(max(x0, -dx), min(x1 + 1, 256 - dx)):
                c = px[wx - X0, wy - W0]
                if c[3] == 0:
                    continue
                vis += 1
                if p[wx + dx, wy + dy][:3] == c[:3]:
                    ok += 1
        if not vis:
            continue
        tot_ok += ok
        tot_vis += vis
        peores.append((100.0 * ok / vis, frame, ok, vis))
    peores.sort()
    pct = 100.0 * tot_ok / tot_vis if tot_vis else 100.0
    ord_ = sorted(r[0] for r in peores)
    mediana = ord_[len(ord_) // 2]
    print("  global %.1f%% (%d/%d)  mediana %.1f%%  peor %.1f%%"
          % (pct, tot_ok, tot_vis, mediana, peores[0][0]))
    for p2, fr, ok, vis in peores[:5]:
        print("    t%05d %5.1f%% (%d/%d)" % (fr, p2, ok, vis))
    return pct


if __name__ == "__main__":
    tex, n_px, n_cel, desc, bb = vota()
    print("cuna_alta: %d px opacos de %d celdas votadas" % (n_px, n_cel))
    print("  descartes/minoria:", desc["minoria"])
    print("  bbox mundo x%d..%d filas %d..%d" % (bb[0], bb[2], bb[1], bb[3]))
    rec = tex.crop((bb[0] - X0, bb[1] - W0, bb[2] - X0 + 1, bb[3] - W0 + 1))
    print("  textura %dx%d (ancla mundo %d,%d)"
          % (rec.width, rec.height, bb[0], bb[1]))
    print("validacion de re-render (%d frames):" % len(FRAMES))
    pct = valida(tex, bb)
    # Umbral 97%: mismo criterio que exporta_juez_izq.py (los <95% pueden ser
    # lag de sprite en barridos >=2 px/frame; se documenta, no se maquilla).
    if pct < 97.0:
        raise SystemExit("re-render por debajo del 97%: NO se escribe")
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    rec.save(SALIDA)
    print("escrito", SALIDA)

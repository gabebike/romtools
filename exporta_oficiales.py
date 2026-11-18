# -*- coding: utf-8 -*-
"""Extrae los DOS OFICIALES (juez silla + juez izq) de una pista desde las
capturas de spc_oficiales, usando el PAN DEL CABLE (no el registro).

Por que el cable y no el registro/alineacion:
  * El pan del registro (dx=128-hscroll) leido en endFrame se desfasa -2..-7
    del framebuffer real durante el paneo (medido contra el cable).
  * Alinear frames entre si difumina: la camara tiene pan sub-pixel (matrix
    Mode7) que la alineacion entera no fija; ademas el set mezcla replays.
  * El CABLE de la red es un hito blanco en mundo fijo (fila 103+dy, de
    x9 a x245 pintados en pantalla x=pan-1).  Su extremo DERECHO (mundo 244)
    da dx para el juez (dx<=-13, extremo visible); su extremo IZQUIERDO
    (mundo 9) da dx para el juez izq (dx>=+8).  Su FILA da dy.  El extremo
    del cable esta siempre separado del oficial por suelo (mundo 245..250 a
    la derecha del juez; poste 5..6 + suelo a la izq del izq), asi que nunca
    se funde con la silla/camisa blanca del oficial.

Extraction (por oficial y pista):
  1. para cada frame, pan del cable (dx de su extremo visible, dy de la fila).
     Filas 85..120 para esquivar el HUD blanco de la fila 206; umbral 232
     (algunas redes no son 255); run >=150 px (el cable mide ~235).
  2. elige los N frames con cable mas largo y |dy| pequeno (sprite completo).
  3. ventana = bbox del oficial en MUNDO + pan del cable + pad 5.  flood-fill
     desde el borde por la paleta del SUELO (tiras alrededor del oficial,
     EXCLUYENDO blancos: ni la silla blanca ni la camisa blanca se comen).
  4. VOTA los masks/colores en coords de MUNDO (alineados por el pan del
     cable, enteros => nitidos): transitorias (pelota/jugadora) fuera de
     mayoria.  Se queda el blob 4-dir mas grande.
  5. recorta al bbox y ancla en el marco de mundo conocido.

Anclas (validadas estadio+noche, bbox identicos):
  juez:     contenido 15x53, top-left mundo (251,68), marco 15x74 en (251,47)
  juez izq: contenido 12x27, top-left mundo (-7,94), marco 90x207 en (-73,0)

USO:  python exporta_oficiales.py <k> [--salida DIR]
"""
import argparse
import re
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

CAP = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_oficiales")
BD = {0: "resort", 1: "estadio", 2: "templo", 3: "playa", 4: "montana",
      5: "cesped", 6: "dura", 7: "tierra", 8: "noche"}

# bbox del oficial en MUNDO (top-left inclusive, bottom-right exclusive)
JUEZ_MUNDO = (251, 68, 266, 121)     # 15x53
JUEZ_MARCO = (15, 74); JUEZ_ANCLA = (251, 47); JUEZ_CELDA = (0, 21)
IZQ_MUNDO = (-7, 94, 5, 121)         # 12x27
IZQ_MARCO = (90, 207); IZQ_ANCLA = (-73, 0); IZQ_CELDA = (66, 94)
IZQ_XMAX = 4                          # recorta poste rojo (mundo >=5)
PAD = 5

PAT = re.compile(r"_f(\d+)_dx([+-]\d+)_dy([+-]\d+)")


def carga(k):
    fs = []
    for p in sorted((CAP / ("p%d" % k)).glob("of_*.png")):
        m = PAT.search(p.name)
        if not m:
            continue
        a = np.asarray(Image.open(p).convert("RGB")).astype(np.int16)
        fs.append((int(m.group(2)), int(m.group(3)), a))
    return fs


def cable(a):
    """pan del cable: (dy, xini, xfin, row, largo).  None si no hay cable.
    El cable es la linea horizontal uniforme mas larga de la banda 85..121.
    Su COLOR varia por pista (blanco en estadio/noche, gris 165 en
    cesped/dura/tierra...), asi que se detecta por UNIFORMIDAD (tol 12), no por
    blancura.  Su fila da dy; su extremo derecho (mundo 244) da dx para el juez
    y el izquierdo (mundo 9) para el juez izq."""
    best = None
    for y in range(85, 121):
        row = a[y].astype(int)
        x = 0
        while x < 256:
            c = row[x]
            x2 = x + 1
            while x2 < 256 and abs(row[x2] - c).sum() <= 12:
                x2 += 1
            L = x2 - x
            if L >= 150 and (best is None or L > best[0]):
                best = (L, y, x, x2 - 1)
            x = x2
    if best is None:
        return None
    L, y, xini, xfin = best
    return (y - 103, xini, xfin, y, L)


def flood(a, X0, Y0, X1, Y1, izq=False):
    """ventana [X0,X1)x[Y0,Y1) de pantalla -> mascara figura (blob mayor).
    fondo = paleta de las tiras alrededor (4px), EXCLUDING blancos (min>=216)
    para no comer silla/camisa blanca del oficial. flood-connectivity protege
    el interior aunque empardede."""
    X0 = max(0, X0); Y0 = max(0, Y0)
    X1 = min(256, X1); Y1 = min(224, Y1)
    H = Y1 - Y0; W = X1 - X0
    if H < 8 or W < 8:
        return None, None
    reg = a[Y0:Y1, X0:X1]
    # tiras de fondo: 4px fuera de la ventana (arriba/abajo/izq/der)
    cols = Counter()
    for s in (a[max(0, Y0 - 4):Y0, X0:X1], a[Y1:min(224, Y1 + 4), X0:X1],
              a[Y0:Y1, max(0, X0 - 4):X0], a[Y0:Y1, X1:min(256, X1 + 4)]):
        if s.size:
            for c in map(tuple, s.reshape(-1, 3).tolist()):
                cols[c] += 1
    pal = [c for c, n in cols.items() if n >= 3 and min(c) < 216]
    # fondo = emparda con la paleta
    fondo = np.zeros((H, W), bool)
    for c in pal:
        d = (np.abs(reg[:, :, 0] - c[0]) + np.abs(reg[:, :, 1] - c[1])
             + np.abs(reg[:, :, 2] - c[2]))
        fondo |= (d <= 30)
    # flood desde el borde por fondo
    vis = np.zeros((H, W), bool)
    cola = []
    for xx in range(W):
        if fondo[0, xx]:
            cola.append((0, xx))
        if fondo[H - 1, xx]:
            cola.append((H - 1, xx))
    for yy in range(H):
        if fondo[yy, 0]:
            cola.append((yy, 0))
        if fondo[yy, W - 1]:
            cola.append((yy, W - 1))
    while cola:
        y, x = cola.pop()
        if vis[y, x]:
            continue
        vis[y, x] = True
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and fondo[ny, nx] and not vis[ny, nx]:
                cola.append((ny, nx))
    fig = ~vis
    # recorta zona prohibida (izq: poste mundo>IZQ_XMAX) -- coords de pantalla
    # via el caller que pasa el pan; aqui no sabemos el mundo, lo hace fuera.
    return fig, (X0, Y0, X1, Y1)


def close(m):
    """Cierre 3x3 (dilate+erode): puente huecos de 1px dentro del oficial (p.ej.
    el cuello clasificado como fondo separa la cabeza del cuerpo y blob_mayor
    se quedaria solo con el cuerpo).  Rellena huecos interiores pequenos sin
    incorporar islas lejanas (el sprite va con pad 5)."""
    p = np.pad(m, 1, constant_values=False)
    d = np.zeros_like(m)
    for dy in range(3):
        for dx in range(3):
            d |= p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    q = np.pad(d, 1, constant_values=True)
    e = np.ones_like(d)
    for dy in range(3):
        for dx in range(3):
            e &= q[dy:dy + d.shape[0], dx:dx + d.shape[1]]
    return e


def _componentes(fig):
    """Etiqueta componentes 4-conexas.  Devuelve (lab, {id:(size,(y0,y1,x0,x1))})."""
    h, w = fig.shape
    lab = np.zeros((h, w), np.int32)
    cur = 0
    info = {}
    for y0 in range(h):
        for x0 in range(w):
            if not fig[y0, x0] or lab[y0, x0]:
                continue
            cur += 1
            n = 0
            st = [(y0, x0)]
            lab[y0, x0] = cur
            ay0 = ay1 = y0
            ax0 = ax1 = x0
            while st:
                y, x = st.pop()
                n += 1
                ay0 = min(ay0, y); ay1 = max(ay1, y)
                ax0 = min(ax0, x); ax1 = max(ax1, x)
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and fig[ny, nx] \
                            and not lab[ny, nx]:
                        lab[ny, nx] = cur
                        st.append((ny, nx))
            info[cur] = (n, (ay0, ay1 + 1, ax0, ax1 + 1))
    return lab, info


def blob_conectado(fig):
    """La silueta del oficial es UN objeto; el color-flood la parte en 2+ trozos
    en los huecos de 1px (p.ej. el cuello).  Une los componentes significativos
    cuyo bbox esta a <=2px de la union (sin dilatar: NO rellena concavidades
    del contorno como haria un cierre).  Descarta islas pequenas lejanas."""
    lab, info = _componentes(fig)
    if not info:
        return None
    big = max(info, key=lambda t: info[t][0])
    keep = {big}
    while True:
        ys, xs = np.where(np.isin(lab, list(keep)))
        uy0, uy1, ux0, ux1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        added = False
        for cid, (sz, (cy0, cy1, cx0, cx1)) in info.items():
            if cid in keep or sz < 15:
                continue
            if cy0 - 2 <= uy1 and cy1 + 2 >= uy0 and \
                    cx0 - 2 <= ux1 and cx1 + 2 >= ux0:
                keep.add(cid)
                added = True
        if not added:
            break
    return np.isin(lab, list(keep))


def blob_mayor(fig):
    h, w = fig.shape
    lab = np.zeros((h, w), np.int32)
    cur = 0
    sz = {}
    for y0 in range(h):
        for x0 in range(w):
            if not fig[y0, x0] or lab[y0, x0]:
                continue
            cur += 1
            n = 0
            st = [(y0, x0)]
            lab[y0, x0] = cur
            while st:
                y, x = st.pop()
                n += 1
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and fig[ny, nx] \
                            and not lab[ny, nx]:
                        lab[ny, nx] = cur
                        st.append((ny, nx))
            sz[cur] = n
    if not sz:
        return None
    big = max(sz, key=lambda t: sz[t])
    return (lab == big)


def extrae(fs, mundo, marco, ancla, celda, es_juez, tag, verbose=True):
    wx0, wy0, wx1, wy1 = mundo
    # 1. pan del cable por frame + seleccion
    cands = []
    for dxreg, dyreg, a in fs:
        c = cable(a)
        if c is None:
            continue
        dyc, xini, xfin, row, L = c
        if es_juez:
            if xfin >= 251:      # extremo derecho no limpio / cortado
                continue
            dxc = xfin - 244
            if dxc > -13:        # sprite no completo a la derecha
                continue
        else:
            if xini <= 4:        # extremo izquierdo no limpio / cortado
                continue
            dxc = xini - 9
            if dxc < 8:          # sprite no completo a la izquierda
                continue
        # dy que deja el sprite en pantalla
        if not (0 <= wy0 + dyc and wy1 + dyc <= 224):
            continue
        cands.append((L, abs(dyc), dxc, dyc, a))
    if len(cands) < 1:
        print("  [%s] sin frames con cable valido" % tag)
        return None
    cands.sort(key=lambda t: (-t[0], t[1]))
    eleg = cands[:6]
    if verbose:
        print("  [%s] %d frames con cable; uso %d (dx %s)"
              % (tag, len(cands), len(eleg),
                 ",".join("%+d" % t[2] for t in eleg)))
    # 2. flood por frame -> acumular votos en coords de MUNDO
    ww = wx1 - wx0
    wh = wy1 - wy0
    votes = [[Counter() for _ in range(ww)] for _ in range(wh)]
    nsol = 0
    for L, ady, dxc, dyc, a in eleg:
        X0 = wx0 - PAD + dxc
        Y0 = wy0 - PAD + dyc
        X1 = wx1 + PAD + dxc
        Y1 = wy1 + PAD + dyc
        fig, box = flood(a, X0, Y0, X1, Y1)
        if fig is None:
            continue
        BX0, BY0, BX1, BY1 = box
        big = blob_conectado(fig)
        if big is None:
            continue
        nsol += 1
        # recorrer la ventana del oficial en MUNDO, mapear a pantalla
        for wy in range(wy0, wy1):
            for wx in range(wx0, wx1):
                sx = wx + dxc
                sy = wy + dyc
                if not (BX0 <= sx < BX1 and BY0 <= sy < BY1):
                    continue
                ly, lx = sy - BY0, sx - BX0
                if big[ly, lx]:
                    rgb = a[sy, sx]
                    if es_juez is False and wx > IZQ_XMAX:
                        continue
                    votes[wy - wy0][wx - wx0][tuple(int(v) for v in rgb)] += 1
    if nsol == 0:
        print("  [%s] ningun flood produjo figura" % tag)
        return None
    # 3. mayoria -> composicion + mascara
    comp = np.zeros((wh, ww, 3), np.uint8)
    masc = np.zeros((wh, ww), bool)
    for yy in range(wh):
        for xx in range(ww):
            c = votes[yy][xx]
            if not c:
                continue
            col, n = c.most_common(1)[0]
            tot = sum(c.values())
            if n >= 2 and n >= 0.5 * tot:
                comp[yy, xx] = col
                masc[yy, xx] = True
    big = blob_conectado(masc)
    if big is None:
        print("  [%s] sin figura tras voto" % tag)
        return None
    masc = big
    ys, xs = np.where(masc)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    if verbose:
        print("  [%s] figura %dx%d en mundo (%d,%d)..(%d,%d)  %d px (%d frames)"
              % (tag, x1 - x0, y1 - y0, wx0 + x0, wy0 + y0, wx0 + x1,
                 wy0 + y1, masc.sum(), nsol))
    # 4. recorte RGBA + ancla en celda de mundo
    rec = np.dstack([comp, np.where(masc, 255, 0).astype(np.uint8)])[y0:y1,
                                                                     x0:x1]
    fw, fh = marco
    ox, oy = celda
    marco_img = np.zeros((fh, fw, 4), np.uint8)
    marco_img[oy:oy + (y1 - y0), ox:ox + (x1 - x0)] = rec
    return marco_img, (x1 - x0, y1 - y0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("k", type=int)
    ap.add_argument("--salida", default=None)
    a = ap.parse_args()
    out = Path(a.salida) if a.salida else CAP / ("p%d" % a.k)
    out.mkdir(parents=True, exist_ok=True)
    fs = carga(a.k)
    print("p%d (%s): %d capturas" % (a.k, BD[a.k], len(fs)))
    if not fs:
        return
    rj = extrae(fs, JUEZ_MUNDO, JUEZ_MARCO, JUEZ_ANCLA, JUEZ_CELDA, True,
                "juez")
    ri = extrae(fs, IZQ_MUNDO, IZQ_MARCO, IZQ_ANCLA, IZQ_CELDA, False, "izq")
    for nom, res, marco in (("juez", rj, JUEZ_MARCO),
                            ("juez_izq", ri, IZQ_MARCO)):
        if res is None:
            print("  %s: FALLO" % nom)
            continue
        img, tam = res
        p = out / ("%s_%s.png" % (nom, BD[a.k]))
        Image.fromarray(img).save(p)
        print("  escrito:", p.name, marco[0], "x", marco[1],
              " contento %dx%d" % tam)


if __name__ == "__main__":
    main()

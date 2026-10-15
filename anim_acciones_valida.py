# -*- coding: utf-8 -*-
"""Valida el anclaje dx de anim_acciones.json clip a clip.

Si dx es correcto, el recorte de la pose colocado en
x = x_piernas + dx (borde inferior = y1 de la instancia) reproduce
EXACTAMENTE los pixeles aislados del jugador en ese frame -> IoU = 1.0.

Comprueba TODOS los clips del JSON (su propia secuencia con holds, tal cual
la reproducira Godot) y ademas las ventanas de rally, que son donde viven
las poses del ciclo de espera.

Uso: python anim_acciones_valida.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import anim_exporta as AE  # noqa: E402
import anim_acciones as AA  # noqa: E402


def secuencia_clip(clip):
    """[(hash, dx)] uno por frame de la ventana, segun el RLE del clip."""
    seq = []
    for h, d, dx in clip["fotogramas"]:
        seq.extend([(h, dx)] * d)
    return seq


def iou_frames(f0, f1, lado, seq, a, dxt, oams, cgrams, vramobj, cks):
    r0 = max(f0, AA.F_MIN)
    r1 = min(f1, AA.F_MAX)
    ious = []
    estado = {"cerca": None, "lejos": None}
    for R in range(r0, r1 + 1):
        i = R - r0
        if seq is None:                      # modo rally: pose_en + dxt
            h = AA.pose_en(a, lado, R)
            if h is None or h not in dxt:
                continue
            dxp = dxt[h]
        else:
            if i >= len(seq):
                break
            h, dxp = seq[i]
            if h is None:
                continue
        tiles = AE.Tiles(AA.vram_de(vramobj, cks, R))
        objs = AE.objetos(oams[R])
        rgb, mask, dueno = AE.pintar_con_dueno(objs, tiles, cgrams[R])
        info = AE.clasificar(AE.instancias_frame(rgb, dueno, AE.agrupar(objs)))
        cands = [d for d in info if d["tipo"] == "cand"]
        cerca, lejos, _ = AE.asignar_lados(cands, estado)
        d = cerca if lado == "cerca" else lejos
        if d is None:
            continue
        x0r, y0r, x1r, y1r = d["caja"]
        partes = [objs[i] for i in d["idx"]]
        bajos = [o["x"] for o in partes if o["y"] >= y1r - 8] or \
                [o["x"] for o in partes]
        xp = float(np.median(bajos))
        _, g_mask = AE.pintar_entradas(objs, tiles, cgrams[R],
                                       solo_idx=set(d["idx"]))
        if y1r >= g_mask.shape[0] or x1r >= g_mask.shape[1]:
            continue
        real = g_mask[y0r:y1r + 1, x0r:x1r + 1] > 0
        im = np.asarray(Image.open(AA.SAL / "poses" / ("p%s.png" % h))
                        .convert("RGBA"))
        colocado = np.zeros_like(real)
        px = int(round(xp + dxp)) - x0r
        py = (y1r - im.shape[0] + 1) - y0r
        if px < 0 or py < 0 or px + im.shape[1] > real.shape[1] or \
                py + im.shape[0] > real.shape[0]:
            continue
        al = im[:, :, 3] > 0
        colocado[py:py + al.shape[0], px:px + al.shape[1]] = al
        u = (real | colocado).sum()
        if u:
            ious.append((real & colocado).sum() / u)
    return ious


def main():
    a, oams, cgrams, vramobj, cks = AA.cargar()
    doc = json.loads((AA.SAL / "anim_acciones.json").read_text(encoding="utf-8"))
    dxt = {}
    for l in ("cerca", "lejos"):
        for acc, cl in doc["lados"][l]["clips"].items():
            for c in (cl if isinstance(cl, list) else [cl]):
                for h, _, d in c["fotogramas"]:
                    dxt[h] = d

    resultados = []
    for lado in ("cerca", "lejos"):
        for acc, cl in doc["lados"][lado]["clips"].items():
            if not isinstance(cl, list):
                continue                      # espera: ciclo sintetizado
            for i, c in enumerate(cl):
                dur = sum(d for _, d, _ in c["fotogramas"])
                ious = iou_frames(c["f0"], c["f0"] + dur - 1, lado,
                                  secuencia_clip(c), a, dxt, oams, cgrams,
                                  vramobj, cks)
                resultados.append(("%s/%s#%d" % (lado, acc, i), ious))
    # las poses de espera viven en las ventanas de rally
    for f0, f1 in AA.VENTANAS_RALLY:
        for lado in ("cerca", "lejos"):
            ious = iou_frames(f0, f1, lado, None, a, dxt, oams, cgrams,
                              vramobj, cks)
            resultados.append(("espera/rally%d %s" % (f0, lado), ious))

    todos = [v for _, vs in resultados for v in vs]
    if not todos:
        print("SIN MUESTRAS")
        return
    arr = np.array(todos)
    print("GLOBAL: n=%d  IoU media=%.4f  min=%.4f  ==1: %.2f%%" %
          (len(arr), arr.mean(), arr.min(), 100.0 * (arr > 0.999).mean()))
    malos = []
    for nom, vs in resultados:
        if not vs:
            malos.append((nom, 0.0, 0.0, 0))
            continue
        v = np.array(vs)
        malos.append((nom, v.mean(), v.min(), len(v)))
    malos.sort(key=lambda t: (t[2], t[1]))
    print("peores 8:")
    for nom, med, mn, n in malos[:8]:
        print("  %-22s n=%4d media=%.4f min=%.4f" % (nom, n, med, mn))


if __name__ == "__main__":
    main()

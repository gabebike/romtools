# -*- coding: utf-8 -*-
"""Valida el anclaje dx de anim_acciones.json.

Para frames de ejemplo: si dx es correcto, el recorte de la pose colocado en
x = x_piernas + dx (borde inferior = y1 de la instancia) reproduce EXACTAMENTE
los pixeles aislados del jugador en ese frame -> IoU = 1.0.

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


def iou_ventana(f0, f1, lado, a, dxt, oams, cgrams, vramobj, cks):
    ious = []
    estado = {"cerca": None, "lejos": None}
    for R in range(max(f0, AA.F_MIN), min(f1, AA.F_MAX) + 1):
        tiles = AE.Tiles(AA.vram_de(vramobj, cks, R))
        objs = AE.objetos(oams[R])
        rgb, mask, dueno = AE.pintar_con_dueno(objs, tiles, cgrams[R])
        info = AE.clasificar(AE.instancias_frame(rgb, dueno, AE.agrupar(objs)))
        cands = [d for d in info if d["tipo"] == "cand"]
        cerca, lejos, _ = AE.asignar_lados(cands, estado)
        d = cerca if lado == "cerca" else lejos
        if d is None:
            continue
        h = AA.pose_en(a, lado, R)
        if h is None or h not in dxt:
            continue
        x0r, y0r, x1r, y1r = d["caja"]
        partes = [objs[i] for i in d["idx"]]
        bajos = [o["x"] for o in partes if o["y"] >= y1r - 8] or \
                [o["x"] for o in partes]
        xp = float(np.median(bajos))
        # pixeles reales aislados de la instancia, recortados a su bbox
        _, g_mask = AE.pintar_entradas(objs, tiles, cgrams[R],
                                       solo_idx=set(d["idx"]))
        if y1r >= g_mask.shape[0] or x1r >= g_mask.shape[1]:
            continue
        real = g_mask[y0r:y1r + 1, x0r:x1r + 1] > 0
        # recorte de la pose colocado con dx (borde inferior = y1)
        im = np.asarray(Image.open(AA.SAL / "poses" / ("p%s.png" % h))
                        .convert("RGBA"))
        colocado = np.zeros_like(real)
        px = int(round(xp + dxt[h])) - x0r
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
    pruebas = [
        ("saque cerca", 3441, 3495, "cerca"),
        ("saque lejos", 19677, 19730, "lejos"),
        ("buceo cerca", 12572, 12649, "cerca"),
        ("derecha cerca", 15281, 15329, "cerca"),
        ("espera cerca", 8450, 8760, "cerca"),
        ("espera lejos", 8450, 8760, "lejos"),
    ]
    for nom, f0, f1, lado in pruebas:
        ious = iou_ventana(f0, f1, lado, a, dxt, oams, cgrams, vramobj, cks)
        if not ious:
            print("%-14s: sin muestras" % nom)
            continue
        arr = np.array(ious)
        print("%-14s: n=%3d  IoU media=%.4f  min=%.4f  ==1: %.0f%%" %
              (nom, len(arr), arr.mean(), arr.min(),
               100.0 * (arr > 0.999).mean()))


if __name__ == "__main__":
    main()

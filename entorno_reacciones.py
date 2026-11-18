# -*- coding: utf-8 -*-
"""entorno_reacciones.py - QUE OBJETOS REACCIONAN A LA PELOTA.

Tres correlaciones medidas sobre el volcado anim_jug (30000 frames, OAM por
frame + track de pelota de anim.json):

  A. POSTE DE LA RED derecha (x 252..255): tiene DOS poses (9f5d85fa
     x4464 y b12660f05643 x158).  ¿Las 158 coinciden con la pelota
     chocando contra la red / pasando pegada?
  B. ESPECTADULOS de la grada (instancias OBJ en la banda alta, px 80..160,
     que solo aparecen en ALGUNOS frames): ¿aparecen cuando la pelota esta
     cerca / sale hacia el fondo?
  C. NINOS/objeto de las esquinas inferiores (x 0..25, y > 170): ¿aparecen
     al acabar el punto?

Salida: incidencias con sus frames y la posicion de la pelota en esos frames.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import anim_exporta as AE  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CAP = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
AQUI = Path(__file__).parent
F_MIN, F_MAX = 2150, 32149

# hashes ya identificados: juez de silla (x2), y la tira fija del borde
# derecho que NO es el poste (misma caja): se separan por caja.
JUEZ = ("89ec490d", "952072bf", "16bb09b8")


def main() -> int:
    oams = AE.leer_registros(CAP / "oam.bin", 544)
    cgrams = AE.leer_registros(CAP / "cgram.bin", 512)
    vramobj = AE.leer_registros(CAP / "vramobj.bin", 4096)
    cks = AE.checkpoints_vram(CAP)
    anim = json.loads((AQUI / "salida" / "anim" / "anim.json")
                      .read_text(encoding="utf-8"))
    pel = {f: (x, y) for f, x, y in anim["pelota"]}
    frames = sorted(f for f in oams if F_MIN <= f <= F_MAX)
    print("frames:", len(frames))

    estado = {"cerca": None, "lejos": None}
    # A: poses del borde derecho (x>=250, alto>=30, px<120)
    bord = collections.Counter()
    bord_frames = collections.defaultdict(list)
    # B: espectadores (y1<=40, 60<=px<=180)
    espec_frames = collections.defaultdict(list)
    # C: esquinas inferiores (y0>=165)
    rincon_frames = collections.defaultdict(list)

    for i, R in enumerate(frames):
        if i % 2:          # muestreo: la reconstruccion por frame es cara
            continue
        ck = AE.vram_para(R, cks)
        tiles = AE.Tiles(bytes(ck[:0x8000]) + vramobj[R] + bytes(ck[0x9000:]))
        objs = AE.objetos(oams[R])
        rgb, mask, dueno = AE.pintar_con_dueno(objs, tiles, cgrams[R])
        info = AE.clasificar(AE.instancias_frame(rgb, dueno, AE.agrupar(objs)))
        cands = [d for d in info if d["tipo"] == "cand"]
        cerca, lejos, _ = AE.asignar_lados(cands, estado)
        idx_jug = set()
        for d in (cerca, lejos):
            if d:
                idx_jug |= set(d["idx"])
        for d in info:
            if set(d["idx"]) & idx_jug:
                continue
            x0, y0, x1, y1 = d["caja"]
            # hash rapido de la pose aislada
            sel = np.isin(dueno, np.asarray(d["idx"], dtype=np.int16))
            if not sel.any():
                continue
            ys, xs = np.nonzero(sel)
            sub = rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            msub = sel[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            import hashlib
            hh = hashlib.sha1(np.dstack([sub, (msub * 255).astype(np.uint8)])
                              .tobytes()).hexdigest()[:12]
            if hh.startswith(JUEZ):
                continue
            # A: borde derecho, columna vertical alta
            if x0 >= 248 and (y1 - y0) >= 25 and d["px"] < 120:
                bord[hh] += 1
                if len(bord_frames[hh]) < 200:
                    bord_frames[hh].append(R)
            # B: grada
            elif y1 <= 40 and 60 <= d["px"] <= 200:
                espec_frames[hh].append(R)
            # C: esquina inferior
            elif y0 >= 165 and d["px"] >= 40:
                rincon_frames[hh].append(R)
        if i % 5000 == 0:
            print("  ...", R)

    print("\n=== A. BORDE DERECHO (poste de red?) poses ===")
    for hh, n in bord.most_common(8):
        fs = bord_frames[hh]
        # pelota en esos frames: distancia al punto (252..255, centro y)
        ds = []
        for f in fs:
            if f in pel:
                px, py = pel[f]
                ds.append((px, py))
        print("pose %s  x%d frames" % (hh, n))
        if ds:
            arr = np.array(ds)
            print("   pelota media en esos frames: (%.0f, %.0f)  "
                  "cerca_x250: %d/%d" % (arr[:, 0].mean(), arr[:, 1].mean(),
                  int((arr[:, 0] > 200).sum()), len(arr)))
        print("   primeros frames:", fs[:12])

    print("\n=== B. ESPECTADULOS de grada (frames de aparicion) ===")
    for hh, fs in sorted(espec_frames.items(), key=lambda kv: -len(kv[1]))[:15]:
        ds = [(pel[f][0], pel[f][1]) for f in fs if f in pel]
        arr = np.array(ds) if ds else np.zeros((0, 2))
        print("pose %s  x%d frames  pelota_media=(%.0f,%.0f)  "
              "y_pelota<60: %d" % (hh, len(fs),
              arr[:, 0].mean() if len(arr) else -1,
              arr[:, 1].mean() if len(arr) else -1,
              int((arr[:, 1] < 60).sum()) if len(arr) else 0))
        print("   primeros frames:", fs[:14])

    print("\n=== C. ESQUINA INFERIOR ===")
    for hh, fs in sorted(rincon_frames.items(), key=lambda kv: -len(kv[1]))[:10]:
        ds = [(pel[f][0], pel[f][1]) for f in fs if f in pel]
        arr = np.array(ds) if ds else np.zeros((0, 2))
        print("pose %s  x%d frames  pelota_media=(%.0f,%.0f)" %
              (hh, len(fs), arr[:, 0].mean() if len(arr) else -1,
               arr[:, 1].mean() if len(arr) else -1))
        print("   primeros frames:", fs[:14])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

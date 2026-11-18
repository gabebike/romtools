# -*- coding: utf-8 -*-
"""entorno_sonda.py - QUE HACE LA PELOTA TRAS EL PUNTO Y QUE OBJETOS HAY.

Tres preguntas del clon, tres mediciones sobre el volcado anim_jug (30000
frames de partido Com vs Com con OAM+CGRAM+VRAM por frame):

  1. La pelota que nadie devuelve: sigue su trayecto REBOTANDO hasta
     pararse, o se corta en seco?  Se mide por intervalo de presencia
     (puntos_de_pelota): velocidad de la pelota en los ultimos frames,
     huecos internos (atrasos por BG) y rebotes antes de desaparecer.
  2. Que INSTANCIAS hay en la OAM que NO son jugadores ni pelota
     (juez de silla, linieres, ninos recolectores, publico OBJ...): caja,
     hash de pose y si CAMBIA con el tiempo (animacion propia).
  3. Reacciones: si la pelota pasa cerca de una de esas instancias, cambia
     su hash justo despues?  (distinta animacion segun el objeto y el
     evento).

Uso: python -u entorno_sonda.py [--desde=2150] [--hasta=32149] [--paso=1]
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import anim_exporta as AE  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CAP = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
F_MIN, F_MAX = 2150, 32149


def pose_hash(objs, tiles: AE.Tiles, cgram: bytes, idx):
    """Hash de la reconstruccion AISLADA de esas entradas (pos-independent)."""
    rgb, mask = AE.pintar_entradas(objs, tiles, cgram, solo_idx=set(idx))
    h, _ = AE.pose_de(rgb, mask)
    return h


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", type=int, default=F_MIN)
    ap.add_argument("--hasta", type=int, default=F_MAX)
    ap.add_argument("--paso", type=int, default=1)
    ap.add_argument("--cerca", type=float, default=24.0,
                    help="distancia (px pantalla) que cuenta como 'cerca'")
    a = ap.parse_args()

    oams = AE.leer_registros(CAP / "oam.bin", 544)
    cgrams = AE.leer_registros(CAP / "cgram.bin", 512)
    vramobj = AE.leer_registros(CAP / "vramobj.bin", 4096)
    cks = AE.checkpoints_vram(CAP)
    frames = sorted(f for f in oams if a.desde <= f <= a.hasta)
    print("frames: %d (%d..%d, paso %d)" % (len(frames), frames[0],
                                            frames[-1], a.paso))

    # ---- 1. la pelota al final de cada intervalo de presencia
    import json
    anim = json.loads((Path(__file__).parent / "salida" / "anim" /
                       "anim.json").read_text(encoding="utf-8"))
    pel = {f: (x, y) for f, x, y in anim["pelota"]}
    print("\n=== 1. PELOTA: como termina cada intervalo de presencia ===")
    print("intervalo    dur  ultima velocidad (px/f)  desaparece...")
    stats = collections.Counter()
    for f0, f1 in anim["puntos"]:
        if f1 < a.desde or f0 > a.hasta:
            continue
        # velocidad media de los ultimos 6 frames con presencia
        rec = [(f, pel[f]) for f in range(f1 - 5, f1 + 1) if f in pel]
        if len(rec) < 2:
            stats["sin_datos"] += 1
            continue
        v = np.hypot(rec[-1][1][0] - rec[0][1][0],
                     rec[-1][1][1] - rec[0][1][1]) / (rec[-1][0] - rec[0][0])
        # huecos internos (>=4 frames sin pelota)
        huecos = sum(1 for f in range(f0, f1)
                     if f not in pel and f + 1 in pel and f - 1 in pel)
        if v < 0.8:
            stats["frenada"] += 1
        elif rec[-1][1][0] < 8 or rec[-1][1][0] > 248 or \
                rec[-1][1][1] < 8 or rec[-1][1][1] > 216:
            stats["sale_pantalla"] += 1
        else:
            stats["corte_en_vuelo"] += 1
        print("%5d..%5d %4d  v_ult=%4.1f px/f  huecos=%d" %
              (f0, f1, f1 - f0 + 1, v, huecos))
    print("totales:", dict(stats))

    # ---- 2. inventario de instancias que NO son jugadores ni pelota
    print("\n=== 2. INSTANCIAS fijas/lentas (candidatas a NPC/objeto) ===")
    estado = {"cerca": None, "lejos": None}
    # para cada grupo "estable": caja media, poses observadas, frames
    inventario = {}          # caja redondeada -> datos
    for R in frames[:: a.paso]:
        ck = AE.vram_para(R, cks)
        tiles = AE.Tiles(bytes(ck[:0x8000]) + vramobj[R] + bytes(ck[0x9000:]))
        objs = AE.objetos(oams[R])
        rgb, mask, dueno = AE.pintar_con_dueno(objs, tiles, cgrams[R])
        info = AE.clasificar(AE.instancias_frame(rgb, dueno, AE.agrupar(objs)))
        cands = [d for d in info if d["tipo"] == "cand"]
        cerca, lejos, resto = AE.asignar_lados(cands, estado)
        idx_jug = set()
        for d in (cerca, lejos):
            if d:
                idx_jug |= set(d["idx"])
        idx_pel = set()
        for d in info:
            if d["tipo"] in ("pelota", "sombra"):
                idx_jug |= set(d["idx"])   # no confunden: van aparte
        for d in info:
            if d["tipo"] in ("pelota", "sombra", "cand"):
                continue
            if set(d["idx"]) & idx_jug:
                continue
            if d["px"] < 30:
                continue
            x0, y0, x1, y1 = d["caja"]
            # clave: caja redondeada a 8 px (los NPCs estan fijos en pantalla
            # salvo que la camara panea; el paneo se ve en el desplazamiento)
            key = (round(x0 / 8), round(y0 / 8))
            h = pose_hash(objs, tiles, cgrams[R], d["idx"])
            e = inventario.setdefault(key, dict(
                cajas=[], poses=collections.Counter(), px=d["px"],
                caja_media=None))
            e["cajas"].append((R, d["caja"]))
            e["poses"][h] += 1
            e["px"] = max(e["px"], d["px"])
    for key, e in sorted(inventario.items(), key=lambda kv: -kv[1]["px"]):
        cajas = e["cajas"]
        xs = [c[1][0] for c in cajas]
        ys = [c[1][1] for c in cajas]
        print("zona(%2d,%2d) px=%3d  caja~(%d,%d)-(%d,%d)  x %d..%d  "
              "n_frames=%d  poses_distintas=%d" %
              (key[0], key[1], e["px"], np.median(xs), np.median(ys),
               np.median([c[1][2] for c in cajas]),
               np.median([c[1][3] for c in cajas]),
               min(xs), max(xs), len(cajas), len(e["poses"])))
        for h, n in e["poses"].most_common(5):
            print("      pose %s  x%d" % (h, n))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

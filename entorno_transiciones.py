# -*- coding: utf-8 -*-
"""entorno_transiciones.py - QUE OBJETO CAMBIA DE POSE Y CUANDO.

El problema de las correlaciones anteriores: el paneo de la camara confunde
todo.  Un espectador de la grada "aparece" cuando la camara sube (deja de
estar recortado por el borde superior), y eso correlaciona con la pelota en
y<60 sin que haya reaccion ninguna.

La clave es agrupar por POSICION EN PANTALLA y mirar solo los CAMBIOS de pose
DENTRO de la misma posicion: si la camara esta quieta (el objeto no se mueve)
y el objeto cambia de dibujo, eso es animacion, no un efecto del paneo.  Y si
ademas el cambio correlaciona con la distancia de la pelota, es una REACCION.

Para cada posicion fija con mas de una pose se vuelca la secuencia temporal de
poses y la distancia de la pelota en cada frame, para verlo a ojo.

Uso: python -u entorno_transiciones.py [paso]
Salida: stdout + salida/entorno/transiciones.txt
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import anim_exporta as AE  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CAP = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
SAL = Path(__file__).parent / "salida" / "entorno"

# hashes que NO son entorno: jugadores y pelota ya estan fuera por tipo, pero
# el juez de silla contamina la extraccion de jugadores y aqui queremos verlo,
# asi que NO se excluye: se listara como cualquier otro objeto.
JUNK_TILES = {30, 31, 62, 63}   # el hueco de tiles que el clasificador marca


def main() -> int:
    paso = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    SAL.mkdir(parents=True, exist_ok=True)
    oams = AE.leer_registros(CAP / "oam.bin", 544)
    cgrams = AE.leer_registros(CAP / "cgram.bin", 512)
    vramobj = AE.leer_registros(CAP / "vramobj.bin", 4096)
    cks = AE.checkpoints_vram(CAP)
    frames = sorted(oams)
    print("frames:", len(frames), "paso", paso)

    estado = {"cerca": None, "lejos": None}
    # por frame: lista de (x0, y0, x1, y1, hash, tipo) y la pelota
    por_frame = {}
    pelota = {}
    for i, R in enumerate(frames):
        if i % paso:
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
        reg = []
        px = None
        for d in info:
            if d["tipo"] == "pelota":
                x0, y0, x1, y1 = d["caja"]
                px = ((x0 + x1) // 2, (y0 + y1) // 2)
                continue
            if d["tipo"] == "sombra" or set(d["idx"]) & idx_jug:
                continue
            sel = np.isin(dueno, np.asarray(d["idx"], dtype=np.int16))
            ys, xs = np.nonzero(sel)
            y0, y1 = int(ys.min()), int(ys.max())
            x0, x1 = int(xs.min()), int(xs.max())
            sub = rgb[y0:y1 + 1, x0:x1 + 1]
            msub = sel[y0:y1 + 1, x0:x1 + 1]
            h, _ = AE.pose_de(sub, msub)
            if h is None:
                continue
            reg.append((x0, y0, x1, y1, h, d["tipo"]))
        por_frame[R] = reg
        pelota[R] = px

    # --- agrupar por posicion: la caja redondeada a 8 px
    # (la caja puede variar 1-2 px por subpixel del paneo; con 8 px de celda
    # los desplazamientos de paneo corto caen en la misma celda)
    grupos = defaultdict(list)   # clave -> [(R, hash)]
    for R in sorted(por_frame):
        for (x0, y0, x1, y1, h, t) in por_frame[R]:
            k = (round((x0 + x1) / 2 / 8), round((y0 + y1) / 2 / 8))
            grupos[k].append((R, h))

    lineas = []
    lineas.append("=== POSICIONES FIJAS CON MAS DE UNA POSE (animaciones) ===")
    lineas.append("")
    anims = 0
    reacc = 0
    for k in sorted(grupos):
        seq = grupos[k]
        hashes = []
        for _, h in seq:
            if not hashes or hashes[-1] != h:
                hashes.append(h)
        if len(set(hashes)) < 2:
            continue
        # cuantos cambios de pose hay, y con la pelota a que distancia
        cambios = []
        for j in range(1, len(seq)):
            if seq[j][1] != seq[j - 1][1]:
                cambios.append(seq[j][0])
        dists = []
        for c in cambios:
            # el frame del cambio (o el anterior, por si la pelota se fue)
            p = pelota.get(c) or pelota.get(c - paso)
            if p is None:
                continue
            # distancia en pantalla al centro de la celda
            dx = p[0] - k[0] * 8
            dy = p[1] - k[1] * 8
            dists.append((int((dx * dx + dy * dy) ** 0.5), c))
        anims += 1
        cerca_algo = sum(1 for d, _ in dists if d <= 40)
        if dists and cerca_algo / len(dists) >= 0.5:
            reacc += 1
        lineas.append(
            "celda(%3d,%3d)  frames=%4d  poses=%d  cambios=%2d  "
            "dist_pelota=[%s]" % (
                k[0] * 8, k[1] * 8, len(seq), len(set(hashes)), len(cambios),
                ",".join(str(d) for d, _ in dists[:12])))
        # la secuencia de poses con sus frames, para verla
        lineas.append("    " + " ".join(
            "%d:%s" % (R, h[:6]) for R, h in seq[:40]))
    lineas.append("")
    lineas.append("total posiciones animadas: %d   con >=50%% cambios con la"
                  " pelota a <=40px: %d" % (anims, reacc))

    texto = "\n".join(lineas)
    (SAL / "transiciones.txt").write_text(texto, encoding="utf-8")
    print(texto[:6000])
    print("... ->", SAL / "transiciones.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

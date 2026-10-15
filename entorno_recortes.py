# -*- coding: utf-8 -*-
"""entorno_recortes.py - VER QUE SON LOS CANDIDATOS A NPC/REACCION.

Para una lista de frames concretos (donde entorno_reacciones.py vio instancias
reaccionar) reconstruye la capa OBJ de esos frames, recorta cada instancia que
NO es jugador ni pelota, y guarda el recorte a 4x con su hash.  Asi se puede
VER si es un nino recolector, un linier, un espectador de la grada, el juez de
silla o un artefacto de la camara.

Uso: python -u entorno_recortes.py
Salida: salida/entorno/<hash>_<frame>.png
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import anim_exporta as AE  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CAP = Path(r"K:\Documents\Mesen2\LuaScriptData\anim_jug")
SAL = Path(__file__).parent / "salida" / "entorno"

# frames elegidos: cada uno vio una instancia "rara" en entorno_reacciones.py
# (o un frame normal de referencia).
MARCAS = {
    3000: "ref_normal",
    3996: "borde_der_28d2c28c",      # aparece con pelota x>200
    3684: "espec_a445253c",          # pelota (42,58) y<60
    23508: "espec_2321e8a7",         # pelota (59,37) y<60
    23492: "espec_eaf16a10",         # pelota (110,82)
    2192: "espec_30e14f38",          # pelota (223,178)
    3434: "espec_ab5d65dd",          # pelota (56,25) en la grada
    2292: "rincon_7e09ce42",         # pelota (56,27)
    23624: "rincon_ad70c946",        # pelota (108,13)
    16438: "rincon_c3523239",        # pelota (217,30)
    7140: "rincon_3607b784",         # ¿jugador tumbado o NPC?
    4166: "espec_30e14f38_b",        # segunda aparicion
    3640: "borde_b12660f0",          # pose rara del borde derecho
}


def main() -> int:
    SAL.mkdir(parents=True, exist_ok=True)
    for viejo in SAL.glob("*.png"):
        viejo.unlink()
    oams = AE.leer_registros(CAP / "oam.bin", 544)
    cgrams = AE.leer_registros(CAP / "cgram.bin", 512)
    vramobj = AE.leer_registros(CAP / "vramobj.bin", 4096)
    cks = AE.checkpoints_vram(CAP)

    estado = {"cerca": None, "lejos": None}
    for R, nota in sorted(MARCAS.items()):
        if R not in oams:
            print("sin datos:", R)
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
        n = 0
        for d in info:
            if d["tipo"] in ("pelota", "sombra"):
                continue
            if set(d["idx"]) & idx_jug:
                continue
            if d["px"] < 40:
                continue
            sel = np.isin(dueno, np.asarray(d["idx"], dtype=np.int16))
            ys, xs = np.nonzero(sel)
            y0, y1 = ys.min(), ys.max()
            x0, x1 = xs.min(), xs.max()
            sub = rgb[y0:y1 + 1, x0:x1 + 1]
            msub = sel[y0:y1 + 1, x0:x1 + 1]
            h = hashlib.sha1(np.dstack(
                [sub, (msub * 255).astype(np.uint8)]).tobytes()).hexdigest()[:12]
            im = Image.fromarray(np.where(
                msub[..., None], sub, np.array([40, 40, 60], dtype=np.uint8)
            ).astype(np.uint8), "RGB")
            im = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
            ruta = SAL / ("%s_%d_%s_%dx%d.png" % (h, R, nota,
                                                  x1 - x0 + 1, y1 - y0 + 1))
            im.save(ruta)
            n += 1
        print("frame %d (%s): %d instancias" % (R, nota, n))
    print("->", SAL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# -*- coding: utf-8 -*-
"""analiza_traza_outs2.py - Tasa de outs del ROM a partir de traza_outs2.

Entradas (carpeta de datos del script Lua):
  traza2.bin   <u32 frame><1088 B WRAM $1000..$1440><u8 llamada>
  llamas.log   transiciones on/off de la llamada en pantalla
  llam_NNN.bin bandas ARGB (26 filas x 256 px) de firmas nuevas

Pasos:
  1. parsear la traza y detectar botes (criterio de analiza_botes_rally.py:
     vz pasa de negativa a positiva con z entero <= 1);
  2. emparejar cada bote con la llamada que aparece en pantalla poco despues;
  3. resumir: cuantos botes, con que llamada, retardo bote->llamada;
  4. volcar cada banda distinta a PNG para clasificarla (IN / OUT / WALL...).

Uso:  python analiza_traza_outs2.py [carpeta]
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DIR_DEFECTO = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2")
FRANJA_BASE = 0x1000
REG = 4 + 1088 + 1

# offsets relativos a la franja $1000
def rel(addr):
    return addr - FRANJA_BASE


def u8(w, addr):
    return int(w[rel(addr)])


def s16(w, addr):
    # OJO: w es numpy uint8; sin int() el "<< 8" desborda a 0 y todos los
    # valores salen positivos (medido: 0 negativos en toda la traza).
    v = int(w[rel(addr)]) | (int(w[rel(addr) + 1]) << 8)
    return v - 0x10000 if v >= 0x8000 else v


def parsear_traza(path: Path):
    data = path.read_bytes()
    n = len(data) // REG
    frames = np.zeros(n, dtype=np.int64)
    # la franja WRAM empieza tras los 4 bytes de cabecera del registro
    wrams = np.zeros((n, 1088), dtype=np.uint8)
    for i in range(n):
        off = i * REG
        frames[i] = struct.unpack_from("<I", data, off)[0]
        wrams[i] = np.frombuffer(data, dtype=np.uint8,
                                 count=1088, offset=off + 4)
    return frames, wrams


def detectar_botes(frames, wrams):
    """Botes: vz (s16 en $1426) pasa de <0 a >0 con z ($1433) <= 1."""
    n = len(frames)
    vz = np.zeros(n, dtype=np.int32)
    z = np.zeros(n, dtype=np.int32)
    for i in range(n):
        w = wrams[i]
        vz[i] = s16(w, 0x1426)
        z[i] = u8(w, 0x1433)
    botes = []
    for i in range(1, n):
        if vz[i - 1] < 0 <= vz[i] and z[i] <= 1:
            botes.append(i)
    return botes, vz, z


def parsear_llamas(path: Path):
    ons, offs, files = [], [], {}
    for linea in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if linea.startswith("on "):
            # on  frame=N hash=H blancos=B archivo=llam_NNN.bin
            d = {}
            for trozo in linea.split():
                if "=" in trozo:
                    k, v = trozo.split("=", 1)
                    d[k] = v
            ons.append(int(d["frame"]))
            files[int(d["frame"])] = d.get("archivo", "?")
        elif linea.startswith("off"):
            d = {}
            for trozo in linea.split():
                if "=" in trozo:
                    k, v = trozo.split("=", 1)
                    d[k] = v
            offs.append(int(d["frame"]))
    return ons, offs, files


def bandas_a_png(dir_: Path):
    """Vuelca llam_*.bin a PNG (26x256) para clasificarlas a la vista."""
    salidas = []
    for p in sorted(dir_.glob("llam_*.bin")):
        raw = p.read_bytes()
        n = len(raw) // 4
        arr = np.frombuffer(raw, dtype="<u4")[:n]
        argb = np.dstack([(arr >> 16) & 0xFF, (arr >> 8) & 0xFF, arr & 0xFF])
        img = argb.astype(np.uint8)
        out = p.with_suffix(".png")
        # x3 para leerla comoda
        Image.fromarray(img).resize((256 * 3, 26 * 3), Image.NEAREST).save(out)
        salidas.append(out)
    return salidas


def main():
    dir_ = Path(sys.argv[1]) if len(sys.argv) > 1 else DIR_DEFECTO
    traza = dir_ / "traza2.bin"
    if not traza.exists():
        print(f"NO EXISTE {traza}")
        return 1

    frames, wrams = parsear_traza(traza)
    print(f"registros: {len(frames)}  frames {frames[0]}..{frames[-1]}")

    botes, vz, z = detectar_botes(frames, wrams)
    print(f"botes detectados: {len(botes)}")

    llamas = dir_ / "llamas.log"
    ons, offs, files = parsear_llamas(llamas) if llamas.exists() else ([], [], {})
    print(f"transiciones de llamada: {len(ons)} on, {len(offs)} off")

    # ---- emparejar bote -> llamada
    VEN = 60
    print("\nretardo bote -> llamada (frames):")
    retardos = []
    parejas = []  # (idx_bote, frame_llamada, archivo)
    oi = 0
    for k in botes:
        fb = int(frames[k])
        while oi < len(ons) and ons[oi] < fb:
            oi += 1
        if oi < len(ons) and ons[oi] - fb <= VEN:
            retardos.append(ons[oi] - fb)
            parejas.append((k, ons[oi], files.get(ons[oi], "?")))
    if retardos:
        r = np.array(retardos)
        print(f"  con llamada en <= {VEN} frames: {len(retardos)}/{len(botes)}")
        print(f"  mediana {np.median(r):.0f}  min {r.min()}  max {r.max()}")
        hist = {}
        for v in retardos:
            hist[v] = hist.get(v, 0) + 1
        print("  histograma:", sorted(hist.items())[:20])

    # ---- resumen por archivo de llamada
    print("\nbotes por llamada emparejada:")
    cuenta = {}
    for _, _, arch in parejas:
        cuenta[arch] = cuenta.get(arch, 0) + 1
    for arch, n in sorted(cuenta.items(), key=lambda x: -x[1]):
        print(f"  {arch}: {n}")

    # ---- bandas a PNG para clasificar
    pngs = bandas_a_png(dir_)
    print(f"\nbandas volcadas a PNG: {len(pngs)}")
    for p in pngs:
        print(f"  {p.name}")

    # ---- tabla de botes con su llamada (para revision)
    print("\nprimeros 30 botes:")
    parejas_map = {k: (fl, ar) for k, fl, ar in parejas}
    for k in botes[:30]:
        fb = int(frames[k])
        p = parejas_map.get(k)
        print(f"  frame {fb}  vz_post={vz[k]:6d}  "
              + (f"llamada f{p[0]} {p[1]}" if p else "sin llamada"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

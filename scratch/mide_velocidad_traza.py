"""Mide la velocidad real de la pelota en traza2.bin (px/frame y px de pista)."""
from __future__ import annotations

import statistics
import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC = 1093
d = T2.read_bytes()


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 0x10000 if v & 0x8000 else v


def u16(b, o):
    return b[o] | (b[o + 1] << 8)


frames = []
for i in range(len(d) // REC):
    o = i * REC
    fr = struct.unpack_from("<I", d, o)[0]
    w = o + 4
    frames.append(dict(
        f=fr,
        vx=s16(d, w + 0x41E), vy=s16(d, w + 0x422), vz=s16(d, w + 0x426),
        x=u16(d, w + 0x42A), y=u16(d, w + 0x42E), z=u16(d, w + 0x432),
    ))

# solo vuelo: vz != 0 o velocidad distinta de cero
vuelo = [fr for fr in frames if fr["vz"] != 0 or fr["vx"] != 0 or fr["vy"] != 0]
print("frames:", len(frames), "vuelo:", len(vuelo))
print("rango x:", min(fr["x"] for fr in frames), max(fr["x"] for fr in frames))
print("rango y:", min(fr["y"] for fr in frames), max(fr["y"] for fr in frames))
print("rango z:", min(fr["z"] for fr in frames), max(fr["z"] for fr in frames))

# velocidades declaradas (1/256 px/frame) durante el vuelo
for campo in ("vx", "vy", "vz"):
    vals = [abs(fr[campo]) for fr in vuelo]
    vals = [v for v in vals if v > 0]
    print(f"{campo}: n={len(vals)} mediana={statistics.median(vals):.1f}"
          f" p90={sorted(vals)[int(0.9 * len(vals))]:.0f}"
          f" max={max(vals)}  -> px/frame med={statistics.median(vals)/256:.2f}")

# deltas de posicion entre frames consecutivos en vuelo
dxs, dys = [], []
por_frame = {fr["f"]: fr for fr in frames}
for fr in frames:
    nxt = por_frame.get(fr["f"] + 1)
    if not nxt:
        continue
    if fr["vx"] == 0 and fr["vy"] == 0 and fr["vz"] == 0:
        continue
    dx = nxt["x"] - fr["x"]
    dy = nxt["y"] - fr["y"]
    # descarta saltos de reinicio/teletransporte
    if abs(dx) < 2000 and abs(dy) < 2000:
        dxs.append(dx)
        dys.append(dy)

print()
print("delta x por frame: mediana", statistics.median(dxs),
      "p10", sorted(dxs)[len(dxs) // 10], "p90", sorted(dxs)[9 * len(dxs) // 10])
print("delta y por frame: mediana", statistics.median(dys),
      "p10", sorted(dys)[len(dys) // 10], "p90", sorted(dys)[9 * len(dys) // 10])
print("delta y absoluto mediana", statistics.median(abs(v) for v in dys))

# velocidad total declarada en px/frame
tot = [((fr["vx"] ** 2 + fr["vy"] ** 2) ** 0.5) / 256 for fr in vuelo
       if fr["vx"] or fr["vy"]]
print()
print("|v_h| declarada px/frame: mediana", statistics.median(tot),
      "p90", sorted(tot)[9 * len(tot) // 10], "max", max(tot))
print("  a 60 fps y 22.72 px/m: mediana",
      statistics.median(tot) * 60 / 22.72, "m/s")

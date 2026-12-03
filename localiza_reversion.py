"""Para varios botes FONDO, localiza el frame y la posicion (y16, z) del
ultimo cambio de signo de vy (el 'golpe' detectado) ANTES del bote, y
vuelca la trayectoria alrededor de ese cambio.

Pregunta: ¿ocurre en el aire con raqueta cerca (golpe real), contra una
pared trasera (z bajo, y16≈111), o en el propio bote (z=0)?
"""
from pathlib import Path
import struct

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC2 = 1093
UMBRAL_VY = 4
CASOS = [6818, 62625, 28207, 43009, 34087, 46066, 58718, 57383, 38557]


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


d2 = T2.read_bytes()
n2 = len(d2) // REC2
idx2 = {struct.unpack_from("<I", d2, i * REC2)[0]: i for i in range(n2)}


def reg(i):
    w = i * REC2 + 4
    return dict(
        x16=d2[w + 0x42B] | (d2[w + 0x42C] << 8),
        y16=d2[w + 0x42F] | (d2[w + 0x430] << 8),
        z=d2[w + 0x433],
        vx=s16(d2, w + 0x41E), vy=s16(d2, w + 0x422), vz=s16(d2, w + 0x426),
    )


vy_series = [reg(i)["vy"] for i in range(n2)]

for bfr in CASOS:
    bi = idx2.get(bfr)
    if bi is None:
        print(f"\nframe {bfr}: no esta en traza2")
        continue
    # ultimo cambio de signo de vy en (previo, bi]
    rev = None
    for i in range(bi, max(-1, bi - 200), -1):
        if i == 0:
            break
        a, b = vy_series[i - 1], vy_series[i]
        if a != 0 and b != 0 and (a < 0) != (b < 0) and abs(a) + abs(b) >= UMBRAL_VY:
            rev = i
            break
    print(f"\n=== BOTE frame {bfr} | reversion vy en frame "
          f"{struct.unpack_from('<I', d2, rev*REC2)[0] if rev else '?'} ===")
    if rev is None:
        continue
    fr0 = struct.unpack_from("<I", d2, rev * REC2)[0]
    for i in range(max(0, rev - 4), min(n2, rev + 6)):
        r = reg(i)
        fr = struct.unpack_from("<I", d2, i * REC2)[0]
        marca = ""
        if i == rev:
            marca = "  <-- REVERSION vy"
        if i == bi:
            marca += "  <-- BOTE"
        print(f" {fr:5d} | x16 {r['x16']:4d} y16 {r['y16']:4d} z {r['z']:3d} | "
              f"vx {r['vx']:6d} vy {r['vy']:6d} vz {r['vz']:6d}{marca}")

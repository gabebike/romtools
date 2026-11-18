"""Busca en la WRAM tablas HDMA: rampas de palabras con diferencia constante.

Una tabla de scroll por scanline es una sucesion de 16 bits donde la
diferencia entre entradas consecutivas es (casi) constante.  Se buscan rachas
de >= 16 palabras consecutivas con ese patron y se informan.
"""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2")
PASO = 4 + 131072
FR = 2750


def main():
    b = (CARP / "wram.bin").read_bytes()
    w = None
    for i in range(len(b) // PASO):
        off = i * PASO
        if struct.unpack_from("<I", b, off)[0] == FR:
            w = np.frombuffer(b, dtype="<u2", count=65536, offset=off + 4)
            break
    if w is None:
        print("frame no encontrado")
        return
    v = w.astype(np.int64)
    d = np.diff(v)
    # rachas con la misma diferencia
    rachas = []
    ini = 0
    for i in range(1, len(d)):
        if d[i] != d[ini]:
            if i - ini >= 12:
                rachas.append((ini, i, int(d[ini])))
            ini = i
    if len(d) - ini >= 12:
        rachas.append((ini, len(d), int(d[ini])))
    # ordenar por longitud
    rachas2 = []
    for a, b2, delta in rachas:
        if delta == 0:
            continue
        rachas2.append((b2 - a, a, b2, delta))
    rachas2.sort(reverse=True)
    print(f"{len(rachas2)} rachas de >=12 palabras con paso constante")
    for n, a, b2, delta in rachas2[:20]:
        vals = v[a:a + 6]
        print(f"  ${a*2:04X}..${b2*2:04X}  n={n:3d} paso={delta:+6d}  "
              f"ini={[int(x) for x in vals]}")


if __name__ == "__main__":
    main()

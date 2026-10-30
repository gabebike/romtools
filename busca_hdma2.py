"""Busca tablas HDMA por su FORMA: rampas largas y monotonas.

Una tabla de scroll por scanline no tiene paso constante: el paso crece con la
profundidad (es una rampa acelerada).  Aqui se buscan rachas de >= 64 entradas
de 16 bits con el mismo signo y salto pequeno, y tambien lo mismo en 8 bits.
"""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica2")
PASO = 4 + 131072
FR = 2750


def rachas(arr, min_n, max_salto):
    d = np.diff(arr.astype(np.int64))
    sal = []
    ini = 0
    for i in range(1, len(d) + 1):
        corte = (i == len(d) or d[i] == 0 or abs(d[i]) > max_salto
                 or (d[i] > 0) != (d[ini] > 0))
        if corte:
            if i - ini >= min_n:
                sal.append((ini, i, int(d[ini])))
            ini = i if i < len(d) else ini
    return sal


def main():
    b = (CARP / "wram.bin").read_bytes()
    w = None
    for i in range(len(b) // PASO):
        off = i * PASO
        if struct.unpack_from("<I", b, off)[0] == FR:
            w = np.frombuffer(b, dtype=np.uint8, count=131072, offset=off + 4)
            break
    w16 = np.frombuffer(w.tobytes(), dtype="<u2", count=65536)

    print("== rampas de 16 bits (>=64 entradas, salto <= 64) ==")
    for ini, fin, delta in rachas(w16, 64, 64):
        print(f"  ${ini*2:04X}..${fin*2:04X} n={fin-ini:3d} paso={delta:+4d} "
              f"ini={[int(x) for x in w16[ini:ini+4]]} "
              f"fin={[int(x) for x in w16[fin-3:fin]]}")

    print("\n== rampas de 8 bits (>=100 entradas, salto <= 8) ==")
    for ini, fin, delta in rachas(w, 100, 8):
        print(f"  ${ini:04X}..${fin:04X} n={fin-ini:3d} paso={delta:+3d} "
              f"ini={[int(x) for x in w[ini:ini+6]]}")

    # tabla con segunda diferencia constante (cuadratica) en 16 bits
    print("\n== tramos cuadraticos de 16 bits (>=64, d2 constante) ==")
    d2 = np.diff(w16.astype(np.int64), 2)
    ini = 0
    for i in range(1, len(d2) + 1):
        if i == len(d2) or d2[i] != d2[ini]:
            if i - ini >= 64 and abs(int(d2[ini])) <= 8 and d2[ini] != 0:
                print(f"  ${ini*2:04X}..${i*2:04X} n={i-ini:3d} d2={int(d2[ini])} "
                      f"ini={[int(x) for x in w16[ini:ini+4]]}")
            ini = i


if __name__ == "__main__":
    main()

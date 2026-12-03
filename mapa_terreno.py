"""Mapa de terreno: imprime la rejilla $7E9000 (64x64) con un caracter por valor,
mas los botes de traza3 superpuestos, para decidir IN/OUT con las reglas del ROM.

Codificacion de valor de celda:
  0 -> '.'   superficie de cancha (IN)
  8 -> '8'   fondo lejano / lateral lejano
  9 -> '9'   fondo cercano / lateral cercano
  11 -> 'a'  15 -> 'f'  17 -> 'h'  12 -> 'c'  13 -> 'd'  13/17/15 bordes
  resto -> digito hex
"""
from pathlib import Path

REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin").read_bytes()
REG = 1092

CH = {0: ".", 8: "8", 9: "9", 11: "a", 12: "c", 13: "d", 15: "f", 17: "h"}


def ch(v):
    return CH.get(v, format(v & 0xF, "x"))


# botes por celda
botes = {}
fuera = 0
n = len(TRAZA) // REG
for i in range(n):
    off = i * REG
    w = off + 4
    x16 = TRAZA[w + (0x142B - 0x1000)] | (TRAZA[w + (0x142C - 0x1000)] << 8)
    y16 = TRAZA[w + (0x142F - 0x1000)] | (TRAZA[w + (0x1430 - 0x1000)] << 8)
    if x16 >= 512 or y16 >= 512:
        fuera += 1
        continue
    botes[(y16 // 8, x16 // 8)] = botes.get((y16 // 8, x16 // 8), 0) + 1

print("REJILLA $7E9000 (64x64). fila = y16//8, col = x16//8")
print("     " + "".join(str((c // 10) % 10) for c in range(64)))
print("     " + "".join(str(c % 10) for c in range(64)))
for f in range(64):
    linea = "".join(ch(REJ[f * 64 + c]) for c in range(64))
    print(f"{f:3d} {linea}")

print("\nBOTES (digito = nº botes, '#' >= 10):")
print("     " + "".join(str((c // 10) % 10) for c in range(64)))
print("     " + "".join(str(c % 10) for c in range(64)))
for f in range(64):
    linea = "".join("." if botes.get((f, c), 0) == 0 else ("#" if botes[(f, c)] >= 10 else str(botes[(f, c)])) for c in range(64))
    print(f"{f:3d} {linea}")

# Conteo IN/OUT por valor de rejilla
hist = {}
for (f, c), k in botes.items():
    v = REJ[f * 64 + c]
    hist[v] = hist.get(v, 0) + k
print(f"\nbotes por valor de celda: {dict(sorted(hist.items()))}; fuera de mapa: {fuera}")
print(f"total clasificados: {sum(hist.values()) + fuera}")

# Resumen por region de fila
print("\nbotes por banda de fila (con valor de rejilla predominante):")
for f in range(64):
    k = sum(v for (ff, c), v in botes.items() if ff == f)
    if k:
        vals = {}
        for (ff, c), v in botes.items():
            if ff == f:
                vals[REJ[ff * 64 + c]] = vals.get(REJ[ff * 64 + c], 0) + v
        print(f"  fila {f:2d} (y16 {f*8:3d}-{f*8+7:3d}): {k:3d}  valores {dict(sorted(vals.items()))}")

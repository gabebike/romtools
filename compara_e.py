# compara_e.py - Compara el bitmap de la E de FINAL SET (f1875) con la E de
# NET (f4848) para ver si son el mismo glifo (y por que usan tiles distintos).
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
d = Path(r"K:\Documents\Mesen2\LuaScriptData\fl13_cosecha")


def tile_m(V, idx):
    off = 0xA000 + idx * 16
    dd = V[off:off + 16]
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = dd[y * 2], dd[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


def pinta(mat, etiqueta):
    print(etiqueta)
    for row in mat:
        print("  " + "".join("#" if v else "." for v in row))


Vf = np.frombuffer((c / "vram_llam.bin").read_bytes(), dtype=np.uint8)
Vn = np.frombuffer((d / "vram_4848.bin").read_bytes(), dtype=np.uint8)

# E de FINAL SET: sup (176,194) inf (204,205) segun analisis previo
e_fs = np.block([[tile_m(Vf, 176), tile_m(Vf, 194)],
                 [tile_m(Vf, 204), tile_m(Vf, 205)]])
pinta(e_fs, "== E de FINAL SET (tiles 176/194 + 204/205) ==")

# E de NET: sup (513,514) inf (521,522)
e_net = np.block([[tile_m(Vn, 513), tile_m(Vn, 514)],
                  [tile_m(Vn, 521), tile_m(Vn, 522)]])
pinta(e_net, "== E de NET (tiles 513/514 + 521/522) ==")

print("\niguales?", np.array_equal(e_fs, e_net))

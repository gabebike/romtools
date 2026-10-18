# busca_canonica.py - Busca si los glifos grandes de llamada (E de NET,
# O, T, N) existen tambien como bloque 2x2 CONTIGUO (n, n+1, n+64, n+65)
# en la hoja de VRAM 0xA000+ del mismo dump. Si existe una copia canonica
# con disposicion regular, se puede leer el alfabeto completo por bloques.
from pathlib import Path
import numpy as np

d = Path(r"K:\Documents\Mesen2\LuaScriptData\fl13_cosecha")
V = np.frombuffer((d / "vram_4848.bin").read_bytes(), dtype=np.uint8)


def tile_m(i):
    off = 0xA000 + i * 16
    dd = V[off:off + 16]
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = dd[y * 2], dd[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


hoja = np.stack([tile_m(i) for i in range(1536)])  # (1536,8,8)

GLIFOS = {
    "E_NET": (513, 514, 521, 522),
    "O": (261, 262, 276, 277),
    "T_NET": (214, 213, 218, 217),
    "N": (242, 243, 248, 249),
    "U": (122, 175, None, None),
}

print("== busqueda de copias 2x2 contiguas (n, n+1, n+64, n+65) ==")
for nom, (tl, tr, bl, br) in GLIFOS.items():
    if bl is None:
        continue
    q = np.block([[hoja[tl], hoja[tr]], [hoja[bl], hoja[br]]])
    hits = []
    for n in range(1536 - 65):
        if (n % 64) >= 63:
            continue
        if np.array_equal(np.block([[hoja[n], hoja[n + 1]],
                                    [hoja[n + 64], hoja[n + 65]]]), q):
            hits.append(n)
    print(f"  {nom} (tiles {tl},{tr},{bl},{br}): copias contiguas en {hits}")

# tambien: ¿cuantos tiles de la hoja son NO-vacios y estan en el rango de la
# fuente grande (>=256)? perfil de ocupacion
print("\n== ocupacion de la hoja por bloques de 64 ==")
vacio = (hoja == 0).all(axis=(1, 2))
for bloq in range(24):
    a, b = bloq * 64, min(bloq * 64 + 64, 1536)
    n = int((~vacio[a:b]).sum())
    if n:
        print(f"  tiles {a:4d}..{b-1:4d}: {n:2d} no-vacios")

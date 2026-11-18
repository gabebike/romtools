# seg_fl13.py - Segmenta y pinta los glifos de las filas 1-3 y 14-16 del mapa
# en dumps FL13, para identificar que caracteres son (¿digitos?).
from pathlib import Path
import numpy as np

d = Path(r"R:\Documents\Mesen2\LuaScriptData\fl13_cosecha")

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

def capa(V, fila0, nfilas):
    """Compone la capa de nfilas a partir de fila0 (32 cols) -> valor 0..3."""
    out = np.zeros((nfilas * 8, 256), dtype=np.uint8)
    for fi in range(nfilas):
        off = 0xD000 + (fila0 + fi) * 64
        for c in range(32):
            t, a = int(V[off + c * 2]), int(V[off + c * 2 + 1])
            tile = t | ((a & 3) << 8)
            m = tile_m(V, tile)
            if a & 0x80:
                m = m[::-1]
            if a & 0x40:
                m = m[:, ::-1]
            out[fi * 8:(fi + 1) * 8, c * 8:(c + 1) * 8] = m
    return out

def segmenta(mask):
    cols = np.where(mask.any(axis=0))[0]
    if len(cols) == 0:
        return []
    grupos = []
    ini = cols[0]
    prev = cols[0]
    for x in cols[1:]:
        if x > prev + 1:
            grupos.append((ini, prev + 1))
            ini = x
        prev = x
    grupos.append((ini, prev + 1))
    return grupos

def pinta_gifos(capa3, etiqueta):
    """capa3: matriz de 0..3. Tinta = valor>0. Filas: usar todas."""
    tinta = capa3 > 0
    filas = np.where(tinta.any(axis=1))[0]
    if len(filas) == 0:
        print(f"{etiqueta}: vacio")
        return
    grupos = segmenta(tinta)
    # fusiona grupos separados por <2 px (misma letra con huecos) ya no: separacion
    # real de letras es >=3 px; hueco de espacio ~14 px. Cortar grupos muy anchos
    # en subgrupos con hueco >= 3
    finales = []
    for (a, b) in grupos:
        sub = segmenta(np.zeros_like(tinta))
        colsdentro = np.where(tinta[:, a:b].any(axis=0))[0] + a
        ini = colsdentro[0]
        prev = colsdentro[0]
        for x in colsdentro[1:]:
            if x > prev + 3:
                finales.append((ini, prev + 1))
                ini = x
            prev = x
        finales.append((ini, prev + 1))
    print(f"{etiqueta}: {len(finales)} glifos")
    for (a, b) in finales:
        sub = tinta[:, a:b]
        fr = np.where(sub.any(axis=1))[0]
        bmp = sub[fr.min():fr.max() + 1]
        print(f"  x{a}..{b-1} ({b-a}x{bmp.shape[0]}):")
        for row in bmp:
            print("     " + "".join("#" if v else "." for v in row))


casos = [
    (4896, 1, 3, "filas1-3 f4896 (marcador?)"),
    (4848, 14, 3, "filas14-16 f4848"),
    (5296, 1, 3, "filas1-3 f5296"),
    (7392, 14, 3, "filas14-16 f7392"),
]
for f, fila0, nf, et in casos:
    V = np.frombuffer((d / f"vram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    pinta_gifos(capa(V, fila0, nf), f"{et} [x8..255]")

# mapa_fuente.py - Deduce la disposicion de la hoja de fuente residente
# (tiles 2bpp en VRAM 0xA000+) comparando los glifos compuestos de las
# llamadas conocidas (FINAL SET, NET, OUT) con cada tile de la hoja.
# Si la hoja es ASCII lineal, tile = base + (char - off).
from pathlib import Path
import numpy as np

c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
d = Path(r"K:\Documents\Mesen2\LuaScriptData\fl13_cosecha")

Vf = np.frombuffer((c / "vram_llam.bin").read_bytes(), dtype=np.uint8)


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


def capa_llam(V, f0):
    """Compone la capa de 2 filas del mapa a partir de fila f0 (32 cols)."""
    out = np.zeros((16, 256), dtype=np.uint8)
    for fi in range(2):
        off = 0xD000 + (f0 + fi) * 64
        for col in range(32):
            t, a = int(V[off + col * 2]), int(V[off + col * 2 + 1])
            tile = t | ((a & 3) << 8)
            m = tile_m(V, tile)
            if a & 0x80:
                m = m[::-1]
            if a & 0x40:
                m = m[:, ::-1]
            out[fi * 8:(fi + 1) * 8, col * 8:(col + 1) * 8] = m
    return out


def segmenta(tinta):
    """Segmenta columnas de glifos (hueco >= 4 px separa letras)."""
    cols = np.where(tinta.any(axis=0))[0]
    if len(cols) == 0:
        return []
    grupos = []
    ini = prev = cols[0]
    for x in cols[1:]:
        if x > prev + 3:
            grupos.append((ini, prev + 1))
            ini = x
        prev = x
    grupos.append((ini, prev + 1))
    return grupos


def glifos_de(capa):
    tinta = capa == 1  # solo blanco (la sombra, valor 3, esta horneada)
    res = []
    for (a, b) in segmenta(tinta):
        res.append((a, tinta[:, a:b].copy()))  # 16 filas completas
    return res


# llamadas: (dump, fila, texto esperado)
LLAMADAS = [
    (c / "vram_llam.bin", 22, "FINALSET"),
    (d / "vram_4848.bin", 14, "NET"),
    (d / "vram_5600.bin", 14, "OUT"),
]

colectados = {}  # letra -> (bitmap, V del dump)
for ruta, fila, texto in LLAMADAS:
    V = np.frombuffer(ruta.read_bytes(), dtype=np.uint8)
    capa = capa_llam(V, fila)
    glifos = glifos_de(capa)
    print(f"{ruta.name} fila{fila}: {len(glifos)} glifos para {texto!r}")
    letras = [ch for ch in texto if ch != " "]
    if len(glifos) == len(letras):
        for ch, (x, g) in zip(letras, glifos):
            colectados.setdefault(ch, (g, V))
    else:
        print(f"  AVISO: {len(glifos)} != {len(letras)}")

print("\n== busqueda de cada CUADRANTE del glifo en la hoja del MISMO dump ==")
for ch, (g, V) in sorted(colectados.items()):
    h, w = g.shape
    # cuadrantes: (fila0, col0) -> 8x8 (la ultima fila/col puede ser corta)
    cuads = []
    for fr in (0, 8):
        for fc in range(0, w, 8):
            q = g[fr:fr + 8, fc:fc + 8]
            if q.any():
                cuads.append((fr, fc, q))
    for (fr, fc, q) in cuads:
        qh, qw = q.shape
        hits = []
        for i in range(1536):
            t0 = tile_m(V, i) == 1
            ok = False
            for vf in (False, True):
                for hf in (False, True):
                    t = t0
                    if vf:
                        t = t[::-1]
                    if hf:
                        t = t[:, ::-1]
                    if np.array_equal(t[:qh, :qw], q):
                        ok = True
                        break
                if ok:
                    break
            if ok:
                hits.append(i)
        print(f"  {ch} fila{fr} col{fc} ({qw}x{qh}): {hits[:12]}")

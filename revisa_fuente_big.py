# revisa_fuente_big.py - Dos preguntas clave para el clon:
#   1) ¿Los tiles del marcadador superior (filas 1-3, pares 57-69/75-87)
#      son una fuente ESTATICA precargada (f1164+) o se reescriben con
#      cada cambio de marcador?  Si son estaticos, los digitos de
#      tiebreak 2,6,7,8,9 estan AHORA en VRAM aunque el demo no los
#      muestre.
#   2) Verifica pixel a pixel las bandas de llamada medias (filas 14-16)
#      de NET (f4848) y OUT (f5600) contra el framebuffer de FL15
#      (buf_4848.png / buf_5600.png) como se hizo con FINAL SET.
from pathlib import Path
import numpy as np

fl12 = Path(r"R:\Documents\Mesen2\LuaScriptData\fl12_antes")
fl13 = Path(r"R:\Documents\Mesen2\LuaScriptData\fl13_cosecha")
fl15 = Path(r"R:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
llam = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")

PARES = [(t, t + 18) for t in range(57, 70)]  # 57..69 top, 75..87 bottom


def carga(ruta):
    return np.frombuffer(ruta.read_bytes(), dtype=np.uint8)


def tile_b(V, i):
    off = 0xA000 + i * 16
    return bytes(V[off:off + 16])


def tile_m(V, i):
    dd = tile_b(V, i)
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = dd[y * 2], dd[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


# ---------- 1. estaticidad de los tiles del marcador ----------
print("== 1. tiles del marcadador (57-69/75-87) entre frames ==")
frames = [("fl12", 1164), ("fl12", 1168), ("fl12", 1416),
          ("fl13", 1952), ("fl13", 5296), ("fl13", 5664),
          ("fl13", 6128), ("fl13", 7328)]
dumps = {}
for orig, f in frames:
    p = (fl12 if orig == "fl12" else fl13) / f"vram_{f:04d}.bin"
    if p.exists():
        dumps[f"{orig}{f}"] = carga(p)

ref = dumps.get("fl121164")
if ref is not None:
    base = {i: tile_b(ref, i) for i in range(57, 70)}
    for nom, V in dumps.items():
        ig = sum(1 for i in range(57, 70) if tile_b(V, i) == base[i])
        print(f"  {nom:10s}: {ig:2d}/13 tiles iguales a f1164")

# contenido de los 13 pares en el dump de escena (fuente precargada)
print("\n== pares en f1164 (escena recien cargada) ==")
if ref is not None:
    for (ts, ti) in PARES:
        mt = tile_m(ref, ts)
        mb = tile_m(ref, ti)
        print(f"  {ts:3d}/{ti:3d}:")
        for r in range(8):
            print("      " + "".join("#" if v else "." for v in mt[r])
                  + " " + "".join("#" if v else "." for v in mb[r]))

# ---------- 2. bandas de llamada medias: render vs framebuffer ----------
try:
    from PIL import Image
except ImportError:
    raise SystemExit("falta Pillow")

print("\n== 2. verificacion de bandas medias (filas 14-16) ==")
# paleta 0 verificada + paleta del subrayado (4): la leemos del dump de
# CGRAM si existe; si no, usamos la medida.
pal = None
p_pal = llam / "pal_llam.bin"
if p_pal.exists():
    pal = carga(p_pal)


def cgram_rgb(i):
    v = int(pal[i * 2]) | (int(pal[i * 2 + 1]) << 8)
    def c(x):
        return ((x & 31) << 3) | ((x & 31) >> 2)
    return np.array([c(v), c(v >> 5), c(v >> 10)], dtype=np.uint8)


def fb_png(f):
    raw = (fl15 / f"buf_{f}.bin") if (fl15 / f"buf_{f}.bin").exists() else None
    if raw is None:
        # convertir desde png directo
        return np.array(Image.open(fl15 / f"buf_{f}.png").convert("RGB"))
    a = np.frombuffer(raw.read_bytes(), dtype="<u4").reshape(239, 256)
    b = (a & 0xFF).astype(np.uint8)
    g = ((a >> 8) & 0xFF).astype(np.uint8)
    r = ((a >> 16) & 0xFF).astype(np.uint8)
    return np.dstack([r, g, b])[7:231]


def render_banda(V, fila0):
    """Renderiza filas fila0..fila0+2 (24 px) con flips y paletas."""
    out = np.zeros((24, 256, 3), dtype=np.uint8)
    for fi in range(3):
        off = 0xD000 + (fila0 + fi) * 64
        for col in range(32):
            t, a = int(V[off + col * 2]), int(V[off + col * 2 + 1])
            tile = t | ((a & 3) << 8)
            p = (a >> 2) & 7
            m = tile_m(V, tile)
            if a & 0x80:
                m = m[::-1]
            if a & 0x40:
                m = m[:, ::-1]
            for y in range(8):
                for x in range(8):
                    v = int(m[y, x])
                    if v:
                        if pal is not None:
                            out[fi * 8 + y, col * 8 + x] = cgram_rgb(p * 4 + v)
                        else:
                            out[fi * 8 + y, col * 8 + x] = \
                                [(231, 231, 231), (66, 0, 0), (41, 0, 0)][v - 1]
    return out


for f, nom in ((4848, "NET"), (5600, "OUT")):
    V = carga(fl13 / f"vram_{f:04d}.bin")
    banda = render_banda(V, 14)          # filas 14-16 -> PNG 111..134
    fb = fb_png(f)
    # la capa de texto del mapa fila14 = PNG row 14*8-1 = 111
    y0 = 14 * 8 - 1
    zona_fb = fb[y0:y0 + 24]
    # mascara: donde la capa pinta algo distinto de negro cgram0?
    capa = banda.max(axis=2) > 0
    # comparacion: pares blanco(231,231,231) vs sombra(41,0,0) en la capa
    ig = 0
    tot = 0
    mal = []
    for y in range(24):
        for x in range(256):
            if not capa[y, x]:
                continue
            tot += 1
            c1 = tuple(banda[y, x])
            c2 = tuple(int(v) for v in zona_fb[y, x])
            if c1 == c2:
                ig += 1
            else:
                mal.append((x, y, c1, c2))
    print(f"  f{f} {nom}: capa={tot} px, coinciden={ig}"
          + (f" ({ig / tot:.3f})" if tot else ""))
    if mal[:5]:
        print(f"    primeros fallos: {mal[:5]}")
    # guardar la banda renderizada y la zona del fb lado a lado
    comp = np.concatenate([banda, zona_fb], axis=0)
    Image.fromarray(comp).resize((512, 96), Image.NEAREST).save(
        fl15 / f"check_banda_{f}_{nom}.png")
    print(f"    -> check_banda_{f}_{nom}.png (arriba render, abajo FB)")

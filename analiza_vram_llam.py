# analiza_vram_llam.py - Dif VRAM/OAM/paleta reposo (f120) vs FINAL SET (f1875).
#
# Dice COMO se compone la llamada: ¿tiles BG escritos por la activacion?
# ¿mapa nuevo? ¿sprites (OAM)? ¿paleta nueva?  Y localiza los rangos
# cambiados para extraerlos.
import sys
from pathlib import Path
import numpy as np

carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else
               r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam8")

def cargar(nom):
    b = (carpeta / nom).read_bytes()
    return np.frombuffer(b, dtype=np.uint8)

v_idle = cargar("vram_idle.bin")
v_llam = cargar("vram_llam.bin")
assert v_idle.size == 65536 and v_llam.size == 65536, (v_idle.size, v_llam.size)

dif = np.nonzero(v_idle != v_llam)[0]
print(f"VRAM: {v_idle.size} B, {dif.size} bytes distintos")

def rangos(idx, maximo=None):
    """run-length de indices"""
    out = []
    if idx.size == 0:
        return out
    ini = prev = int(idx[0])
    for x in idx[1:]:
        x = int(x)
        if x == prev + 1:
            prev = x
            continue
        out.append((ini, prev))
        ini = prev = x
    out.append((ini, prev))
    if maximo:
        out = out[:maximo]
    return out

for a, b in rangos(dif, 40):
    print(f"  VRAM 0x{a:04X}..0x{b:04X}  ({b-a+1} B)")

# --- OAM ---
try:
    o_idle = cargar("oam_idle.bin")
    o_llam = cargar("oam_llam.bin")
    od = np.nonzero(o_idle != o_llam)[0]
    print(f"OAM: {od.size} bytes distintos")
    for a, b in rangos(od, 30):
        print(f"  OAM 0x{a:03X}..0x{b:03X} ({b-a+1} B)")
    # entradas de sprite: 4 bytes c/u en 0..511 (128 sprites)
    toc = sorted({int(x) // 4 for x in od if x < 512})
    print("  sprites tocados (idx):", toc)
    for i in toc:
        ini, fin = o_idle[i*4:i*4+4], o_llam[i*4:i*4+4]
        def spr(e):
            y, tile, attr, x = int(e[0]), int(e[1]), int(e[2]), int(e[3])
            xr = int(o_idle[512 + i//4] if i % 4 else o_idle[512 + i//4])
            return (f"y={y:3d} x={x:3d} tile={tile:3d} attr={attr:02X}")
        print(f"    spr{i:3d} idle[{','.join(str(int(z)) for z in ini)}] llam[{','.join(str(int(z)) for z in fin)}]")
except Exception as e:
    print("OAM:", e)

# --- paleta ---
try:
    p_idle = cargar("pal_idle.bin")
    p_llam = cargar("pal_llam.bin")
    pd = np.nonzero(p_idle != p_llam)[0]
    print(f"Paleta: {pd.size} bytes distintos")
    for a, b in rangos(pd, 30):
        def bgr5(c):
            c = int(c)
            r = (c & 31) * 8
            g = ((c >> 5) & 31) * 8
            bl = ((c >> 10) & 31) * 8
            return (r, g, bl)
        ci = int(p_idle[a] | (p_idle[a+1] << 8)) if a + 1 < p_idle.size else -1
        cl = int(p_llam[a] | (p_llam[a+1] << 8)) if a + 1 < p_llam.size else -1
        print(f"  CGAM 0x{a:03X}..0x{b:03X}: {ci} {bgr5(ci)} -> {cl} {bgr5(cl)}")
except Exception as e:
    print("Paleta:", e)

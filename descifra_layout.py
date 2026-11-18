# descifra_layout.py - Mapa BG del texto vs bloque ROM de FINAL SET.
#
# Hipotesis: el bloque ROM de 128 B contiene el layout (indices de tile)
# y el mapa VRAM $8000+ es lo que se escribe al activar.  Aqui:
#  1. lista COMPLETA de rangos con diff VRAM pre-vs-llam (¿algo <0x8000?)
#  2. entradas de mapa (16 bits LE) en 0x8340..0x8400 pre y llam
#  3. compara con el bloque 0x31E80 (y 0x31D80/0x31E00/0x39700/0x39800)
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()


def load(n):
    return np.frombuffer((c / n).read_bytes(), dtype=np.uint8)


pre, llam, med = load("vram_pre.bin"), load("vram_llam.bin"), load("vram_med.bin")

# 1. rangos completos
d = np.nonzero(pre != llam)[0]
print(f"VRAM pre-vs-llam: {d.size} B; maximo={d.max():#x}; minimo={d.min():#x}" if d.size else "sin diff")
if d.size:
    bajo = d[d < 0x8000]
    print(f"  por debajo de 0x8000: {bajo.size} B  (0 = tiles residentes)")

# 2. mapa: 16-bit LE por entrada (tile byte par, attr byte impar)
def mapa(v, ini, fin, etiqueta):
    print(f"-- {etiqueta} VRAM 0x{ini:04X}..0x{fin:04X} (entradas tile/attr):")
    fila = []
    for a in range(ini, fin, 2):
        e = int(v[a]) | (int(v[a + 1]) << 8)
        fila.append(f"{e:04X}")
        if len(fila) == 16:
            print("   " + " ".join(fila))
            fila = []
    if fila:
        print("   " + " ".join(fila))

for ini, fin in ((0x8300, 0x8400),):
    mapa(pre, ini, fin, "PRE")
    mapa(llam, ini, fin, "LLAM")
    mapa(med, ini, fin, "MED(f1866)")

# entradas distintas (las que cambian)
print("-- entradas distintas PRE->LLAM (off, tile_pre->tile_llam, attr):")
for a in range(0x8300, 0x8400, 2):
    t0, t1 = int(pre[a]), int(llam[a])
    a0, a1 = int(pre[a + 1]), int(llam[a + 1])
    if t0 != t1 or a0 != a1:
        y = (a // 64) * 8  # fila de pantalla aprox si map lineal 64 B/fila
        print(f"   0x{a:04X} (y~{y:3d}): tile {t0:3d}->{t1:3d}  attr {a0:02X}->{a1:02X}")

# 3. bloques ROM
def bloque(off, etiqueta):
    b = rom[off:off + 128]
    print(f"-- bloque {etiqueta} (0x{off:05X}):")
    for i in range(0, 128, 16):
        print("   " + " ".join(f"{x:02X}" for x in b[i:i + 16]))


for off, nom in ((0x31D80, "e142 $86:9D80"), (0x31E00, "e143 $86:9E00"),
                 (0x31E80, "e144 $86:9E80"), (0x39700, "e145 $87:1700"),
                 (0x39800, "e146 $87:1800")):
    bloque(off, nom)

# 4. decodifica tiles 4bpp de los indices usados en el texto
def tile4bpp(v, idx):
    """VRAM byte-addressable: tile idx ocupa 16 B en word-addr idx*8 -> byte idx*16"""
    b = v[idx * 16:(idx + 1) * 16]
    filas = []
    for y in range(8):
        lo = int(b[y * 2])
        hi = int(b[y * 2 + 1])
        filas.append((lo, hi))
    return filas


def muestra(idx, etiqueta):
    filas = tile4bpp(llam, idx)
    print(f"   tile {idx} ({etiqueta}):")
    for lo, hi in filas:
        s = ""
        for bit in range(7, -1, -1):
            p = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
            s += " .#@X"[p]
        print("     " + s)


# indices candidatos del bloque e144
print("-- tiles del bloque e144 (0x38,0x2F,0x28,0x3F,0x1C,0x1F,0x07,0x0F):")
for idx in (0x38, 0x2F, 0x28, 0x3F, 0x1C, 0x1F, 0x07, 0x0F):
    muestra(idx, "bloque")

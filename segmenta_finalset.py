# segmenta_finalset.py - Segmenta "FINAL SET" en letras (bordes por huecos de
# tinta) y busca cada bitmap de letra en la ROM para localizar la fuente.
from pathlib import Path
import numpy as np

c = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
sal = Path(r"R:\Documents\Proyecto predeterminado\romtools\salidas")
rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()

raw = (c / "scr_llam.bin").read_bytes()
buf = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
FB = np.dstack([(buf >> 16) & 0xFF, (buf >> 8) & 0xFF, buf & 0xFF]).astype(np.int16)
r, g, b = FB[:, :, 0], FB[:, :, 1], FB[:, :, 2]
# blanco (texto) + sombra roja (41,0,0) y su variante (66,0,0)
INK = ((r > 170) & (g > 170) & (b > 170)) | \
      ((r >= 20) & (r <= 80) & (g <= 45) & (b <= 45))

# zona del texto: filas buffer 180..200, columnas 60..195
Y0, Y1, X0, X1 = 180, 200, 60, 195
zona = INK[Y0:Y1, X0:X1]

col_tinta = zona.sum(axis=0)
print("columnas con tinta:", [X0 + i for i, n in enumerate(col_tinta) if n > 0])

# segmentacion por huecos (hueco >= 1 columna sin tinta separa letras;
# el espacio entre FINAL y SET es mas ancho)
letras = []
i = 0
n = len(col_tinta)
while i < n:
    if col_tinta[i] > 0:
        j = i
        while j < n and col_tinta[j] > 0:
            j += 1
        letras.append((i, j))
        i = j
    else:
        i += 1

print(f"\n{len(letras)} segmentos:")
bitmaps = []
for (a, bb) in letras:
    sub = zona[:, a:bb]
    filas = np.where(sub.any(axis=1))[0]
    f0, f1 = filas.min(), filas.max() + 1
    bmp = sub[f0:f1]
    bitmaps.append((X0 + a, Y0 + f0, bmp))
    print(f"  x={X0+a:3d}..{X0+bb-1:3d} (ancho {bb-a}) y={Y0+f0}..{Y0+f1-1} "
          f"tinta={int(bmp.sum())}")
    for row in bmp:
        print("      " + "".join("#" if v else "." for v in row))

# ---- busqueda en ROM: cada letra como filas de bits (ancho w -> bytes) ----
def buscar_en_rom(bmp):
    """Devuelve offsets donde todas las filas (MSB=izquierda, alineado a
    byte izq o der) aparecen consecutivas en la ROM."""
    h, w = bmp.shape
    nbytes = (w + 7) // 8
    hits = []
    for shift in range(8 - (w % 8 if w % 8 else 8)):  # alineaciones posibles
        # empaqueta cada fila con ese desplazamiento (bits hacia la izq)
        filas_b = []
        for row in bmp:
            v = 0
            for x in range(w):
                if row[x]:
                    v |= 1 << (nbytes * 8 - 1 - (x + shift))
            filas_b.append(v.to_bytes(nbytes, "big"))
        patron = b"".join(filas_b)
        if patron == b"\x00" * len(patron):
            continue
        start = 0
        while True:
            k = rom.find(patron, start)
            if k < 0:
                break
            hits.append((k, shift))
            start = k + 1
            if len(hits) > 6:
                return hits
    return hits

print("\n== busqueda de cada letra en ROM (filas consecutivas) ==")
for (x, y, bmp) in bitmaps:
    h, w = bmp.shape
    if w > 16:
        print(f"  letra x={x} ancho {w} >16, omito")
        continue
    hits = buscar_en_rom(bmp)
    print(f"  letra x={x} w={w} h={h}: " +
          (", ".join(f"0x{k:06X}(sift {s})" for k, s in hits) if hits else "NO"))

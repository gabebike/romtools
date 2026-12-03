"""1) Vuelca 57990..58015 (el FONDO con gap 4, x16=457) para ver si es
   otra reflexion de pared (ahora en la esquina, x alta).
2) Recorta y amplia un lateral de la cancha en un PNG de bote para ver si
   el arte dibuja ALLEY DOBLE (dos lineas blancas) o solo linea de singles.
   Si el arte no tiene alley, la zona cell-0 = singles y 0% LATERAL es
   una medida fiable.
"""
from pathlib import Path
import struct

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REC2 = 1093
PNGS = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3")


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


d2 = T2.read_bytes()
n2 = len(d2) // REC2
idx2 = {struct.unpack_from("<I", d2, i * REC2)[0]: i for i in range(n2)}

print("=== 57985..58015 (FONDO x16=457 gap 4) ===")
print(" frame |  x16  y16   z  |    vx     vy     vz")
for fr in range(57985, 58016):
    i = idx2.get(fr)
    if i is None:
        continue
    w = i * REC2 + 4
    x16 = d2[w + 0x42B] | (d2[w + 0x42C] << 8)
    y16 = d2[w + 0x42F] | (d2[w + 0x430] << 8)
    z = d2[w + 0x433]
    marca = "  <-- BOTE" if fr == 58005 else ""
    print(f" {fr:5d} | {x16:4d} {y16:4d} {z:3d} | {s16(d2, w+0x41E):6d} "
          f"{s16(d2, w+0x422):6d} {s16(d2, w+0x426):6d}{marca}")

# --- recortes de sideline
from PIL import Image
src = PNGS / "b_037569.png"
im = Image.open(src).convert("RGB")
print(f"\nPNG {src.name} tamano {im.size}")
# sideline izquierdo de la vista cercana: recorta la zona baja-izquierda
for nombre, caja in (
    ("corte_izq", (0, 100, 90, 224)),
    ("corte_der", (170, 100, 256, 224)),
):
    c = im.crop(caja)
    c = c.resize((c.width * 4, c.height * 4), Image.NEAREST)
    out = PNGS / f"{nombre}_zoom.png"
    c.save(out)
    print(f"  guardado {out}")

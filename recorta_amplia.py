# recorta_amplia.py - Recorta zonas de texto de los PNG de FL15 y las
# amplia 4x (vecino mas cercano) para lectura visual:
#   zona top  = filas 0..40   (mapa filas 1-3, marcador HUD)
#   zona mid  = filas 100..145 (mapa filas 14-16, llamadas)
from pathlib import Path
from PIL import Image

src = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
dst = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png\zoom")
dst.mkdir(exist_ok=True)

ZONAS = {"top": (0, 40), "mid": (100, 145)}

for p in sorted(src.glob("buf_*.png")):
    im = Image.open(p)
    for nom, (y0, y1) in ZONAS.items():
        c = im.crop((0, y0, 256, y1))
        c = c.resize((256 * 4, (y1 - y0) * 4), Image.NEAREST)
        c.save(dst / f"{p.stem}_{nom}.png")
print("listo")

# buf_a_png.py - Convierte buffers ARGB volcados por FL15 a PNG 256x224
# (calibracion: PNG row k = buffer row k+7).
from pathlib import Path
import numpy as np

try:
    from PIL import Image
except ImportError:
    raise SystemExit("falta Pillow")

src = Path(r"R:\Documents\Mesen2\LuaScriptData\fl15_pantalla")
dst = Path(r"R:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
dst.mkdir(exist_ok=True)

for p in sorted(src.glob("buf_*.bin")):
    raw = p.read_bytes()
    assert len(raw) == 61184 * 4, (p.name, len(raw))
    a = np.frombuffer(raw, dtype="<u4").reshape(239, 256)
    b = (a & 0xFF).astype(np.uint8)
    g = ((a >> 8) & 0xFF).astype(np.uint8)
    r = ((a >> 16) & 0xFF).astype(np.uint8)
    img = np.dstack([r, g, b])[7:231]
    Image.fromarray(img, "RGB").save(dst / (p.stem + ".png"))
    print(p.name, "->", dst / (p.stem + ".png"))

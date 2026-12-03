import numpy as np
from PIL import Image
from pathlib import Path
import sys

sys.path.insert(0, 'R:/Documents/Proyecto predeterminado/romtools')
import exporta_sprites as ES

vram_path = Path(r'R:/Documents/Mesen2/LuaScriptData/vram_diff/vram_f02749.bin')
vram = np.frombuffer(vram_path.read_bytes(), dtype=np.uint8)
cg = ES.cgram(2749)

targets = [
    ('efecto_impacto.png', 0x048B, 8),
    ('efecto_sudor_brote.png', 0x0489, 8),
    ('efecto_sudor_salpica.png', 0x048A, 8),
    ('efecto_chispa.png', 0x0488, 8),
]

dest_dirs = [
    Path(r'R:/Documents/Proyecto predeterminado/smash-tennis-godot/assets/sprites'),
    Path(r'R:/Documents/Proyecto predeterminado/smash-tennis-py/assets/sprites'),
    Path(r'R:/Documents/Proyecto predeterminado/romtools/extraidos')
]

for filename, idx, pal in targets:
    im = ES.render(vram, cg, idx, pal)
    img = Image.fromarray(im)
    for d in dest_dirs:
        d.mkdir(parents=True, exist_ok=True)
        img.save(d / filename)
    print(f'Exported {filename} (Tile 0x{idx:04X}) size={img.size}')

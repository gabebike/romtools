import numpy as np
from PIL import Image
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

# In sheet: cols = 32, rows = 16. Each tile is 8x8.
# Sheet width = 256 px, height = 128 px.
# Row 4 in sheet starts at y = 4 * 8 = 32.
# Tile index t in 0..511 is: (y // 8) * 32 + (x // 8).
# Tile in VRAM is 0x400 + t.

def extract_gimmick(sheet_name, x0_tiles, y0_tiles, w_tiles, h_tiles, out_name):
    im = Image.open(SAL / sheet_name)
    crop = im.crop((x0_tiles * 8, y0_tiles * 8, (x0_tiles + w_tiles) * 8, (y0_tiles + h_tiles) * 8))
    # resize 4x for clear inspection
    crop4x = crop.resize((crop.width * 4, crop.height * 4), Image.NEAREST)
    crop4x.save(ART / out_name)
    print(f"Extracted {out_name}: tiles X=[{x0_tiles}..{x0_tiles+w_tiles-1}], Y=[{y0_tiles}..{y0_tiles+h_tiles-1}]")

# Resort skater: row 4 (y=4), columns 18..31
extract_gimmick("sheet_resort_pal8.png", 18, 3, 14, 4, "gimmick_resort_skater.png")

# Beach crab: row 4 (y=4), columns 5..10
extract_gimmick("sheet_playa_pal8.png", 5, 3, 6, 3, "gimmick_playa_crab.png")

# Lodge birds: row 4 (y=4), columns 21..30
extract_gimmick("sheet_lodge_pal8.png", 21, 3, 10, 3, "gimmick_lodge_birds.png")

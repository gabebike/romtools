import numpy as np
from PIL import Image
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")
SPRITES_DIR = Path("R:/Documents/Proyecto predeterminado/smash-tennis-godot/assets/sprites")

# Let's inspect how the tiles in sheet_resort_pal8 line up
# Sheet has 32 columns of 8x8 tiles
im = np.array(Image.open(SAL / "sheet_resort_pal8.png"))

# Look at rows 3, 4, 5
# Let's inspect column by column for x=18..31
# Let's save a composite of rows 3..6 for columns 18..31
crop = im[3*8:6*8, 18*8:32*8]
Image.fromarray(crop).resize((crop.shape[1]*4, crop.shape[0]*4), Image.NEAREST).save(ART / "skater_strip.png")
print("Saved skater_strip.png")

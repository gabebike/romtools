import numpy as np
from PIL import Image
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

# Let's inspect the tiles for resort skater in vram_k0
# Look at sheet_resort_pal8.png:
# Row 3 (y=24..31), Row 4 (y=32..39), Row 5 (y=40..47), Row 6 (y=48..55)
# In sheet_resort, cols 18..31
# Each tile is 8x8.
# Let's extract each distinct animation frame!
im = Image.open(SAL / "sheet_resort_pal8.png")

# Frame 1: Skater skating pose A
# Frame 2: Skater skating pose B
# Frame 3: Skater skating pose C
# Frame 4: Skater tripping
# Frame 5: Skater fallen / dropped tray
# Let's crop and save each frame
f1 = im.crop((18*8, 3*8, 20*8, 6*8)).resize((64, 96), Image.NEAREST)
f1.save(ART / "skater_frame1.png")

f2 = im.crop((20*8, 3*8, 22*8, 6*8)).resize((64, 96), Image.NEAREST)
f2.save(ART / "skater_frame2.png")

f3 = im.crop((22*8, 3*8, 24*8, 6*8)).resize((64, 96), Image.NEAREST)
f3.save(ART / "skater_frame3.png")

f4 = im.crop((24*8, 3*8, 26*8, 6*8)).resize((64, 96), Image.NEAREST)
f4.save(ART / "skater_frame4.png")

f5 = im.crop((26*8, 3*8, 30*8, 6*8)).resize((128, 96), Image.NEAREST)
f5.save(ART / "skater_fall.png")

print("Saved skater frames")

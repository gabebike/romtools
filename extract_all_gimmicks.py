import numpy as np
from PIL import Image
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")
GODOT_SPR = Path("R:/Documents/Proyecto predeterminado/smash-tennis-godot/assets/sprites")
PY_SPR = Path("R:/Documents/Proyecto predeterminado/smash-tennis-py/assets/sprites")

im_resort = np.array(Image.open(SAL / "sheet_resort_pal8.png"))
im_playa = np.array(Image.open(SAL / "sheet_playa_pal8.png"))
im_lodge = np.array(Image.open(SAL / "sheet_lodge_pal8.png"))

# 1. BIRDS: Y: 40..48, X: 176..224
# 3 frames of 16x8:
bird_sheet = np.zeros((8, 48, 4), dtype=np.uint8)
bird_sheet[:, 0:16] = im_lodge[40:48, 176:192]
bird_sheet[:, 16:32] = im_lodge[40:48, 192:208]
bird_sheet[:, 32:48] = im_lodge[40:48, 208:224]

Image.fromarray(bird_sheet).save(GODOT_SPR / "gimmick_birds.png")
Image.fromarray(bird_sheet).save(PY_SPR / "gimmick_birds.png")
Image.fromarray(bird_sheet).save(ART / "gimmick_birds.png")
print("Saved corrected gimmick_birds.png")

# 2. CRAB: 2 frames of 16x16
# Frame 1: y=32..48, x=48..64
# Frame 2: y=32..48, x=64..80
crab_sheet = np.zeros((16, 32, 4), dtype=np.uint8)
# The crab body is in rows 38..48
crab_sheet[:, 0:16] = im_playa[32:48, 48:64]
crab_sheet[:, 16:32] = im_playa[32:48, 64:80]
Image.fromarray(crab_sheet).save(GODOT_SPR / "gimmick_crab.png")
Image.fromarray(crab_sheet).save(PY_SPR / "gimmick_crab.png")
Image.fromarray(crab_sheet).save(ART / "gimmick_crab.png")
print("Saved corrected gimmick_crab.png")

# 3. SKATER:
# Look at columns 12..14 in row 4 & 5 (y=32..48) and row 5..6 (y=40..56)
# There is a complete skating girl at x = 96..112 (columns 12..13)!
# Let's inspect x = 96..112 across y = 16..56
skater_full = im_resort[16:56, 96:120]
Image.fromarray(skater_full).save(ART / "skater_pose1.png")
print("Saved skater_pose1.png")

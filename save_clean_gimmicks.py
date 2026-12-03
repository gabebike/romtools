from pathlib import Path
import numpy as np
from PIL import Image

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
GODOT_SPR = Path("R:/Documents/Proyecto predeterminado/smash-tennis-godot/assets/sprites")
PY_SPR = Path("R:/Documents/Proyecto predeterminado/smash-tennis-py/assets/sprites")

im_resort = np.array(Image.open(SAL / "sheet_resort_pal8.png"))
im_playa = np.array(Image.open(SAL / "sheet_playa_pal8.png"))
im_lodge = np.array(Image.open(SAL / "sheet_lodge_pal8.png"))

# 1. SKATER: three 16x32 frames side by side (48x32)
# Frame 0: Glide forward on skates (x=102..118, y=30..62)
skater_sheet = np.zeros((32, 48, 4), dtype=np.uint8)
skater_f0 = im_resort[30:62, 102:118]
skater_sheet[0:skater_f0.shape[0], 0:skater_f0.shape[1]] = skater_f0

# Frame 1: Push leg (x=78..94, y=30..62)
skater_f1 = im_resort[30:62, 78:94]
skater_sheet[0:skater_f1.shape[0], 16:16+skater_f1.shape[1]] = skater_f1

# Frame 2: Upright glide (x=66..82, y=30..62)
skater_f2 = im_resort[30:62, 66:82]
skater_sheet[0:skater_f2.shape[0], 32:32+skater_f2.shape[1]] = skater_f2

im_s = Image.fromarray(skater_sheet)
im_s.save(GODOT_SPR / "gimmick_skater.png")
im_s.save(PY_SPR / "gimmick_skater.png")

# 2. CRAB: two 16x16 frames side by side (32x16)
crab_sheet = np.zeros((16, 32, 4), dtype=np.uint8)
crab_sheet[:, 0:16] = im_playa[32:48, 48:64]
crab_sheet[:, 16:32] = im_playa[32:48, 64:80]
im_c = Image.fromarray(crab_sheet)
im_c.save(GODOT_SPR / "gimmick_crab.png")
im_c.save(PY_SPR / "gimmick_crab.png")

# 3. BIRDS: three 16x16 frames side by side (48x16)
bird_sheet = np.zeros((16, 48, 4), dtype=np.uint8)
bird_sheet[4:12, 0:16] = im_lodge[40:48, 176:192]
bird_sheet[4:12, 16:32] = im_lodge[40:48, 192:208]
bird_sheet[4:12, 32:48] = im_lodge[40:48, 208:224]
im_b = Image.fromarray(bird_sheet)
im_b.save(GODOT_SPR / "gimmick_birds.png")
im_b.save(PY_SPR / "gimmick_birds.png")

print("Generated clean 48x32 skater, 32x16 crab, 48x16 birds in both Godot and Py assets!")

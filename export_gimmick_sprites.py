from pathlib import Path
import numpy as np
from PIL import Image

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
GODOT_SPR = Path("R:/Documents/Proyecto predeterminado/smash-tennis-godot/assets/sprites")
PY_SPR = Path("R:/Documents/Proyecto predeterminado/smash-tennis-py/assets/sprites")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

GODOT_SPR.mkdir(parents=True, exist_ok=True)
PY_SPR.mkdir(parents=True, exist_ok=True)

# 1. CRAB (Playa)
# In sheet_playa_pal8.png:
# Row 4 (y=32..39), Row 5 (y=40..47)
im_playa = np.array(Image.open(SAL / "sheet_playa_pal8.png"))
# Frame 1: x = 48..64, y = 32..48
crab_f1 = im_playa[32:48, 48:64]
# Frame 2: x = 64..80, y = 32..48
crab_f2 = im_playa[32:48, 64:80]
# Make a 32x16 crab sprite sheet (two 16x16 frames side by side)
crab_sheet = np.zeros((16, 32, 4), dtype=np.uint8)
crab_sheet[:, 0:16] = crab_f1
crab_sheet[:, 16:32] = crab_f2

im_crab = Image.fromarray(crab_sheet)
im_crab.save(GODOT_SPR / "gimmick_crab.png")
im_crab.save(PY_SPR / "gimmick_crab.png")
im_crab.save(ART / "gimmick_crab.png")
print("Saved gimmick_crab.png")

# 2. BIRDS (Lodge)
# In sheet_lodge_pal8.png:
# Row 4 (y=32..40):
im_lodge = np.array(Image.open(SAL / "sheet_lodge_pal8.png"))
# Birds are at columns 22..28 (x = 176..224, y = 32..40)
# Let's make a 48x8 bird sprite sheet (three 16x8 frames)
bird_f1 = im_lodge[32:40, 184:200]
bird_f2 = im_lodge[32:40, 200:216]
bird_f3 = im_lodge[32:40, 216:232]
bird_sheet = np.zeros((8, 48, 4), dtype=np.uint8)
bird_sheet[:, 0:16] = bird_f1
bird_sheet[:, 16:32] = bird_f2
bird_sheet[:, 32:48] = bird_f3

im_birds = Image.fromarray(bird_sheet)
im_birds.save(GODOT_SPR / "gimmick_birds.png")
im_birds.save(PY_SPR / "gimmick_birds.png")
im_birds.save(ART / "gimmick_birds.png")
print("Saved gimmick_birds.png")

# 3. SKATER (Resort)
# In sheet_resort_pal8.png:
# Columns 18..31, rows 3..6
im_resort = np.array(Image.open(SAL / "sheet_resort_pal8.png"))
# Each frame is 16x24
# Glide 1: x = 144..160, y = 24..48
skater_f1 = np.zeros((24, 16, 4), dtype=np.uint8)
skater_f1[0:8, :] = im_resort[24:32, 144:160]   # hat/head
skater_f1[8:16, :] = im_resort[32:40, 144:160]  # torso/tray
skater_f1[16:24, :] = im_resort[40:48, 144:160] # skates

# Glide 2: x = 160..176
skater_f2 = np.zeros((24, 16, 4), dtype=np.uint8)
skater_f2[0:8, :] = im_resort[24:32, 160:176]
skater_f2[8:16, :] = im_resort[32:40, 160:176]
skater_f2[16:24, :] = im_resort[40:48, 160:176]

# Glide 3: x = 176..192
skater_f3 = np.zeros((24, 16, 4), dtype=np.uint8)
skater_f3[0:8, :] = im_resort[24:32, 176:192]
skater_f3[8:16, :] = im_resort[32:40, 176:192]
skater_f3[16:24, :] = im_resort[40:48, 176:192]

# Trip/fall: x = 224..248, y = 24..48 (24x24)
skater_fall = im_resort[24:48, 224:248]

# Assemble into 72x24 sheet (three 16x24 frames + one 24x24 fall frame = 72x24)
skater_sheet = np.zeros((24, 72, 4), dtype=np.uint8)
skater_sheet[:, 0:16] = skater_f1
skater_sheet[:, 16:32] = skater_f2
skater_sheet[:, 32:48] = skater_f3
skater_sheet[:, 48:72] = skater_fall

im_skater = Image.fromarray(skater_sheet)
im_skater.save(GODOT_SPR / "gimmick_skater.png")
im_skater.save(PY_SPR / "gimmick_skater.png")
im_skater.save(ART / "gimmick_skater.png")
print("Saved gimmick_skater.png")

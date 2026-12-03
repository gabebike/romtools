import numpy as np
from PIL import Image
from pathlib import Path

SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida")
im_resort = np.array(Image.open(SAL / "sheet_resort_pal8.png"))

# Let's inspect rows 30..62
# Frame 0: x=102..118
# Frame 1: x=78..94
# Frame 2: x=66..82
# Frame 3: Trip pose! Let's find trip pose between x=192..208 or x=176..192
f0 = im_resort[30:62, 102:118]
f1 = im_resort[30:62, 78:94]
f2 = im_resort[30:62, 66:82]

# Trip pose from col 192..208:
f3_raw = im_resort[24:56, 192:208]

sheet4 = np.zeros((32, 64, 4), dtype=np.uint8)
sheet4[0:f0.shape[0], 0:16] = f0
sheet4[0:f1.shape[0], 16:32] = f1
sheet4[0:f2.shape[0], 32:48] = f2
sheet4[0:f3_raw.shape[0], 48:64] = f3_raw

Image.fromarray(sheet4).save(r"R:\Documents\Proyecto predeterminado\romtools\salida\skater_sheet_4f.png")
print("Saved skater_sheet_4f.png (64x32)")

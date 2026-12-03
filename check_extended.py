import numpy as np
from PIL import Image

im_resort = np.array(Image.open(r"R:\Documents\Proyecto predeterminado\romtools\salida\sheet_resort_pal8.png"))
# Let's inspect x=128..256, y=24..64
# We can save a combined image to inspect
crop = im_resort[24:64, 128:256]
Image.fromarray(crop).save(r"R:\Documents\Proyecto predeterminado\romtools\salida\skater_extended.png")
print("Saved skater_extended.png")

import numpy as np
from PIL import Image

im = Image.open(r"R:\Documents\Proyecto predeterminado\romtools\salida\sheet_resort_pal8.png")
for c in range(16, 32):
    tile_crop = im.crop((c * 8, 24, (c + 2) * 8, 64))
    tile_crop.resize((64, 160), Image.NEAREST).save(fr"R:\Documents\Proyecto predeterminado\romtools\salida\skater_c{c}.png")
print("Saved tile crops")

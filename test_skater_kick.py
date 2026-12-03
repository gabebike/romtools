import numpy as np
from PIL import Image

im = np.array(Image.open("R:/Documents/Proyecto predeterminado/romtools/salida/sheet_resort_pal8.png"))
# crop y = 28 to 60, x = 64 to 100
crop = im[28:60, 64:100]
Image.fromarray(crop).resize((crop.shape[1]*4, crop.shape[0]*4), Image.NEAREST).save("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e/skater_kick.png")
print("Saved skater_kick.png")

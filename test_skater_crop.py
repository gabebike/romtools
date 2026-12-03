import numpy as np
from PIL import Image

im = np.array(Image.open("R:/Documents/Proyecto predeterminado/romtools/salida/sheet_resort_pal8.png"))
# crop y = 24 to 64, x = 96 to 128
crop = im[24:64, 96:128]
Image.fromarray(crop).save("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e/skater_full_test.png")
print("Saved skater_full_test.png")

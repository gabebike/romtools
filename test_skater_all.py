import numpy as np
from PIL import Image

im = np.array(Image.open("R:/Documents/Proyecto predeterminado/romtools/salida/sheet_resort_pal8.png"))
# crop y = 28 to 60, x = 96 to 160
crop = im[28:60, 96:160]
Image.fromarray(crop).save("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e/skater_all_poses.png")
print("Saved skater_all_poses.png")

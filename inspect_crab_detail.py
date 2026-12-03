from PIL import Image
import numpy as np
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

im = np.array(Image.open(SAL / "sheet_playa_pal8.png"))

# In sheet_playa_pal8:
# Let's inspect rows 3, 4, 5 (y = 24 to 48) and columns 5 to 11 (x = 40 to 88)
crop = im[24:48, 40:88]
Image.fromarray(crop).resize((crop.shape[1]*6, crop.shape[0]*6), Image.NEAREST).save(ART / "crab_detail.png")
print("Saved crab_detail.png")

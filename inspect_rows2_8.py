import numpy as np
from PIL import Image
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

im = np.array(Image.open(SAL / "sheet_resort_pal8.png"))
# crop rows 2 to 8 (y = 16 to 64)
crop = im[16:64, :]
Image.fromarray(crop).resize((crop.shape[1]*3, crop.shape[0]*3), Image.NEAREST).save(ART / "sheet_rows2_8.png")
print("Saved sheet_rows2_8.png")

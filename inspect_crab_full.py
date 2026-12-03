from PIL import Image
import numpy as np
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

im = np.array(Image.open(SAL / "sheet_playa_pal8.png"))
# crop y = 30 to 56, x = 46 to 78
crop = im[30:56, 46:78]
Image.fromarray(crop).resize((crop.shape[1]*6, crop.shape[0]*6), Image.NEAREST).save(ART / "crab_full.png")
print("Saved crab_full.png")

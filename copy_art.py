from PIL import Image
import numpy as np
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

for name in ["bg2_playa_top128.png", "bg2_resort_mid.png", "bg2_lodge_top128.png"]:
    im = Image.open(SAL / name)
    im.save(ART / name)
    print(f"Copied {name} to artifact dir")

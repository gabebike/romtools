from PIL import Image
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

im = Image.open(SAL / "raw_bg2_montana.png")
im.crop((0, 0, 512, 160)).save(ART / "bg2_montana_top160.png")
print("Saved bg2_montana_top160.png")

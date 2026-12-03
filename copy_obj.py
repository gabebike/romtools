from PIL import Image
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/extraidos")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

im = Image.open(SAL / "hoja_obj_pal8.png")
im.save(ART / "hoja_obj_pal8.png")
print(f"hoja_obj_pal8 size: {im.size}")

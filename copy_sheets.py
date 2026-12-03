from PIL import Image
from pathlib import Path

SAL = Path("R:/Documents/Proyecto predeterminado/romtools/salida")
ART = Path("C:/Users/gab3/.gemini/antigravity/brain/6e724ae1-b315-4bae-b609-3ede6b69822e")

# Copy resort pal8, pal9, pal10, pal11, pal12, pal13, pal14, pal15
for pal in [8, 9, 10, 11, 12, 13, 14, 15]:
    for name in ["resort", "lodge", "playa"]:
        f = f"sheet_{name}_pal{pal}.png"
        if (SAL / f).exists():
            Image.open(SAL / f).save(ART / f)

print("Copied all sheets to artifacts")

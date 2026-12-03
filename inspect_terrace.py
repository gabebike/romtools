from PIL import Image
import numpy as np

im = Image.open(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos\pista_512_resort.png")
# Crop rows 70 to 140, cols 100 to 412
crop = im.crop((100, 70, 412, 140))
crop.save(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\resort_terrace_detail.png")
print("Saved resort_terrace_detail.png")

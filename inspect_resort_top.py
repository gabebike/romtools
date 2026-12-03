import numpy as np
from PIL import Image

im_pista = Image.open(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos\pista_512_resort.png")
print("Pista 512 resort size:", im_pista.size)

# Let's save a crop of rows 0..200 from pista_512_resort
crop = im_pista.crop((128, 0, 384, 200))
crop.save(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\resort_top_pista.png")
print("Saved resort_top_pista.png")

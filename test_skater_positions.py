from PIL import Image
import numpy as np

pista = Image.open(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos\pista_512_resort.png").convert("RGBA")
skater = Image.open(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\sprites\gimmick_skater.png").convert("RGBA")
f0 = skater.crop((0, 0, 16, 32))

# Let's test feet at Y_pista = 100, 108, 115
for feet_y in [98, 106, 114, 122]:
    test_img = pista.copy()
    top_y = feet_y - 32
    test_img.paste(f0, (200, top_y), f0)
    # crop region around it: x=150..300, y=50..160
    crop = test_img.crop((150, 50, 300, 160))
    crop.resize((150*3, 110*3), Image.NEAREST).save(fr"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e\skater_pos_{feet_y}.png")
    print(f"Feet at Y_pista {feet_y} -> sy = {top_y - 129}")

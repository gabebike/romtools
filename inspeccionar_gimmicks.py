import os
from PIL import Image

sp_dir = r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\sprites"
for f in os.listdir(sp_dir):
    if f.startswith("gimmick"):
        p = os.path.join(sp_dir, f)
        img = Image.open(p)
        print(f, img.size, img.mode)

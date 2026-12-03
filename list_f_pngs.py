from PIL import Image
from pathlib import Path

for p in sorted(Path("R:/Documents/Mesen2/LuaScriptData/spc_pistas").glob("**/*.png")):
    if "f0" in p.name:
        im = Image.open(p)
        print(f"{p.name}: size={im.size} mode={im.mode}")

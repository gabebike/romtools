from PIL import Image
from pathlib import Path

for k in ["k0", "k1", "k2", "k3", "k4"]:
    for f in ["f02399", "f03649", "f03719", "f03859", "f03999", "f04069", "f04209"]:
        p = list(Path(f"R:/Documents/Mesen2/LuaScriptData/spc_pistas").glob(f"**/*{k}*{f}*.png"))
        if p:
            im = Image.open(p[0])
            # crop (40..75, 10..50)
            crop = im.crop((40, 10, 80, 55))
            out_p = Path(f"R:/Documents/Proyecto predeterminado/romtools/salida/crop_{k}_{f}.png")
            crop.save(out_p)
            print(f"Saved {out_p.name} from {p[0].name}")

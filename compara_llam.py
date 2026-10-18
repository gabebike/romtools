# compara_llam.py - Montaje clon vs demo de las llamadas NET y OUT.
# Columnas: [NET clon][NET demo buf_4848][OUT clon][OUT demo buf_5600],
# banda de filas 100..141 cols 96..160 ampliada x4 (NEAREST).
from pathlib import Path
from PIL import Image, ImageDraw

FL15 = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
CAP = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")
OUT = CAP / "compara_llam_NET_OUT.png"
X0, X1, Y0, Y1 = 96, 160, 100, 141
ESC = 4


def banda(ruta):
    im = Image.open(ruta).convert("RGB").resize((256, 224), Image.NEAREST)
    return im.crop((X0, Y0, X1, Y1)).resize(((X1 - X0) * ESC, (Y1 - Y0) * ESC),
                                           Image.NEAREST)


casos = [("NET", CAP / "cap_llam_NET.png", FL15 / "buf_4848.png"),
         ("OUT", CAP / "cap_llam_OUT.png", FL15 / "buf_5600.png")]
bandas = []
for nom, cap, buf in casos:
    bandas.append((nom + " clon", banda(cap)))
    bandas.append((nom + " demo", banda(buf)))

ancho = sum(im.width for _, im in bandas) + 8 * (len(bandas) + 1)
alto = bandas[0][1].height + 28
m = Image.new("RGB", (ancho, alto), (20, 20, 24))
d = ImageDraw.Draw(m)
x = 8
for etq, im in bandas:
    m.paste(im, (x, 24))
    d.text((x + 2, 6), etq, fill=(231, 231, 231))
    x += im.width + 8
m.save(OUT)
print("escrito:", OUT)

from PIL import Image

im = Image.open(r"R:\Documents\Proyecto predeterminado\romtools\extraidos\hoja_obj_pal8.png")
print("hoja_obj_pal8 size:", im.size, "mode:", im.mode)
# If 128x128 or 256x256, how many 8x8 tiles?
tw, th = im.size[0] // 8, im.size[1] // 8
print(f"Tiles: {tw} x {th} = {tw * th} tiles")

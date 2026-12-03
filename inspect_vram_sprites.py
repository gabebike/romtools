import struct
from PIL import Image

def decode_4bpp(tile_bytes):
    # 32 bytes per 8x8 tile in 4bpp
    pixels = [0] * 64
    for y in range(8):
        b0 = tile_bytes[y * 2]
        b1 = tile_bytes[y * 2 + 1]
        b2 = tile_bytes[16 + y * 2]
        b3 = tile_bytes[16 + y * 2 + 1]
        for x in range(8):
            shift = 7 - x
            bit0 = (b0 >> shift) & 1
            bit1 = (b1 >> shift) & 1
            bit2 = (b2 >> shift) & 1
            bit3 = (b3 >> shift) & 1
            color_idx = bit0 | (bit1 << 1) | (bit2 << 2) | (bit3 << 3)
            pixels[y * 8 + x] = color_idx
    return pixels

def decode_cgram(cgram_bytes):
    palette = []
    for i in range(256):
        c = cgram_bytes[i*2] | (cgram_bytes[i*2+1] << 8)
        r = (c & 0x1F) << 3
        g = ((c >> 5) & 0x1F) << 3
        b = ((c >> 10) & 0x1F) << 3
        palette.append((r, g, b, 255 if i % 16 != 0 else 0))
    return palette

with open("R:/Documents/Mesen2/LuaScriptData/spc_pistas/p0/vram_k0_f3850.bin", "rb") as f:
    vram = f.read()
with open("R:/Documents/Mesen2/LuaScriptData/spc_pistas/p0/cgram_k0.bin", "rb") as f:
    cgram = f.read()

pal = decode_cgram(cgram)

# Sprites in SNES: in ppu_k0.txt, what is OBSEL?
# Let's read ppu_k0.txt to check OBSEL (sprite tile table base)
with open("R:/Documents/Mesen2/LuaScriptData/spc_pistas/ppu_k0.txt", "r") as f:
    print(f.read())

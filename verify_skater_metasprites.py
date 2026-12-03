import sys, struct
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom

ROM = r"R:\win\Smash Tennis (Europe).sfc"
SPC = Path(r"R:\Documents\Mesen2\LuaScriptData\spc_pistas")
JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
ART = Path(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e")
SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida")

rom = SNESRom(ROM)
data = rom.data
vram = np.frombuffer(sorted(SPC.glob("vram_k0*.bin"))[0].read_bytes(), dtype=np.uint8)
cgram = np.frombuffer((SPC / "cgram_k0.bin").read_bytes(), dtype="<u2")

def decode_pal(cg_pal):
    cols = []
    for c in range(16):
        c15 = int(cgram[cg_pal * 16 + c])
        r = min(255, ((c15 & 31) << 3) + ((c15 & 31) << 3) // 31)
        g = min(255, (((c15 >> 5) & 31) << 3) + (((c15 >> 5) & 31) << 3) // 31)
        b = min(255, (((c15 >> 10) & 31) << 3) + (((c15 >> 10) & 31) << 3) // 31)
        cols.append((r, g, b, 255 if c != 0 else 0))
    return cols

pal8 = decode_pal(8)  # CGRAM 8 = OAM pal 0

def decode_8x8(tile_idx, pal_cols):
    # OAM base 0x4000 words -> 0x8000 bytes -> tile 0 = 0x400
    v_idx = 0x400 + tile_idx
    off = v_idx * 32
    arr = np.zeros((8, 8, 4), dtype=np.uint8)
    for y in range(8):
        p0, p1 = vram[off + y * 2], vram[off + y * 2 + 1]
        p2, p3 = vram[off + 16 + y * 2], vram[off + 16 + y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            c = (((p0 >> bit) & 1) | (((p1 >> bit) & 1) << 1)
                 | (((p2 >> bit) & 1) << 2) | (((p3 >> bit) & 1) << 3))
            if c != 0:
                arr[y, x] = pal_cols[c]
    return arr

def decode_oam_sprite(tile_idx, sz, fh, fv, pal_cols):
    if sz == 0:
        img = decode_8x8(tile_idx, pal_cols)
    else:
        # 16x16 = [T, T+1] on top, [T+16, T+17] on bottom (modulo 256 within 16x16 tile grid)
        img = np.zeros((16, 16, 4), dtype=np.uint8)
        row_base = tile_idx & 0xF0
        col_base = tile_idx & 0x0F
        t_tl = row_base | ((col_base + 0) & 0x0F)
        t_tr = row_base | ((col_base + 1) & 0x0F)
        t_bl = ((row_base + 0x10) & 0xFF) | ((col_base + 0) & 0x0F)
        t_br = ((row_base + 0x10) & 0xFF) | ((col_base + 1) & 0x0F)
        img[0:8, 0:8]   = decode_8x8(t_tl, pal_cols)
        img[0:8, 8:16]  = decode_8x8(t_tr, pal_cols)
        img[8:16, 0:8]  = decode_8x8(t_bl, pal_cols)
        img[8:16, 8:16] = decode_8x8(t_br, pal_cols)
    if fh:
        img = np.fliplr(img)
    if fv:
        img = np.flipud(img)
    return img

# Read all descriptors from $81:D3A9 to $81:D594
descs = []
o = rom.to_offset(0x81D3A9)
e = rom.to_offset(0x81D595)
while o < e:
    addr = 0x818000 + (o % 0x8000)
    cnt = struct.unpack_from("<H", data, o)[0]
    items = []
    for k in range(cnt):
        dx, dy, sz, ta = struct.unpack_from("<hhHH", data, o + 2 + k * 8)
        tile = ta & 0xFF
        attr = ta >> 8
        fh = (attr >> 6) & 1
        fv = (attr >> 7) & 1
        items.append((dx, dy, sz, tile, fh, fv, attr))
    descs.append((addr, items))
    o += 2 + cnt * 8

print(f"Decoded {len(descs)} descriptors:")
# Render each descriptor on a unified anchor canvas:
# Anchor (0, 0) in descriptor = foot/ground line!
# Check min/max dx, dy across all descriptors:
# dx spans 0 .. 44+8 = 52; dy spans -32 .. 0
# Let's make each cell 64x40 with anchor at (x=8, y=34) -> spans x=[-8..55], y=[-34..5]
CELL_W, CELL_H = 64, 40
AX, AY = 8, 34

sheet = Image.new("RGBA", (CELL_W * len(descs), CELL_H), (0, 0, 0, 0))
labeled_preview = Image.new("RGBA", (CELL_W * 6, CELL_H * 3), (40, 40, 48, 255))

for idx_d, (addr, items) in enumerate(descs):
    cell = np.zeros((CELL_H, CELL_W, 4), dtype=np.uint8)
    # Draw in reverse OAM order or forward OAM order?
    # Wait: packer writes $C2 = 112, 113, 114... In SNES OAM, LOWER slot index has HIGHER priority (drawn on top)!
    # Check $81D517 etc: spill tile 0x92 is before 0x93 at same (dx, dy)? Wait let's check both!
    for (dx, dy, sz, tile, fh, fv, attr) in reversed(items):
        sp = decode_oam_sprite(tile, sz, fh, fv, pal8)
        px, py = AX + dx, AY + dy
        h, w = sp.shape[:2]
        for yy in range(h):
            for xx in range(w):
                if sp[yy, xx, 3] > 0:
                    if 0 <= py + yy < CELL_H and 0 <= px + xx < CELL_W:
                        cell[py + yy, px + xx] = sp[yy, xx]
    img_c = Image.fromarray(cell)
    sheet.paste(img_c, (idx_d * CELL_W, 0))
    gx, gy = idx_d % 6, idx_d // 6
    labeled_preview.paste(img_c, (gx * CELL_W, gy * CELL_H), img_c)
    # Find bounding box of opaque pixels relative to anchor
    ys, xs = np.where(cell[:, :, 3] > 0)
    bbox = (int(xs.min()-AX), int(ys.min()-AY), int(xs.max()-AX+1), int(ys.max()-AY+1)) if len(xs) else None
    print(f"  [{idx_d:2d}] ${addr:06X}: bbox_rel={bbox}, items={items}")

sheet.save(SAL / "skater_rom_18poses.png")
labeled_preview.resize((CELL_W * 6 * 3, CELL_H * 3 * 3), Image.NEAREST).save(ART / "skater_rom_18poses_3x.png")
print("Saved skater_rom_18poses.png and skater_rom_18poses_3x.png")

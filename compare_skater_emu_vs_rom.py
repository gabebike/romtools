import struct
from pathlib import Path
import numpy as np
from PIL import Image

JUG = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
SAL = Path(r"R:\Documents\Proyecto predeterminado\romtools\salida")
ART = Path(r"C:\Users\gab3\.gemini\antigravity\brain\6e724ae1-b315-4bae-b609-3ede6b69822e")
oam_data = (JUG / "oam.bin").read_bytes()
sheet = np.array(Image.open(SAL / "skater_rom_18poses.png"))  # 18 * 64 x 40

checks = [
    (23560, 0), (23564, 1), (23572, 2), (23628, 4), (23636, 5),
    (17603, 10), (17611, 11), (17627, 13), (17643, 14), (17659, 15), (17675, 16), (17691, 17),
    (23965, 7), (23971, 6), (23975, 8)
]

zoom_strips = []
for fr, pid in checks:
    p = JUG / f"f{fr:05d}.png"
    img = np.array(Image.open(p).convert("RGB"))
    idx = fr - 2150
    off = idx * 548
    emu_f = struct.unpack_from("<I", oam_data, off)[0]
    o = oam_data[off+4 : off+548]
    high = o[512:544]
    s_box = []
    for i in range(112, 117):
        xl, y, t, a = o[i*4 : i*4+4]
        hb = high[i >> 2]
        sh = (i & 3) * 2
        x = xl | (((hb >> sh) & 1) << 8)
        if x >= 256: x -= 512
        sz = (hb >> (sh + 1)) & 1
        if not (224 <= y < 240):
            if y >= 240: y -= 256
            w = 16 if sz else 8
            s_box.append((i, x, y, w))
    if s_box:
        x0 = min(b[1] for b in s_box)
        y0 = max(0, min(b[2] for b in s_box) - 2)
        if x0 < 0: x0 = 0
        # Build 60x40 canvas for emu crop (pad black if at edge)
        crop_emu = np.full((40, 60, 3), 30, dtype=np.uint8)
        x1 = min(256, x0 + 60)
        y1 = min(224, y0 + 40)
        crop_emu[:y1-y0, :x1-x0] = img[y0:y1, x0:x1]

        pose_rgba = sheet[:, pid*64:(pid+1)*64]
        pose_rgb = np.full((40, 60, 3), 48, dtype=np.uint8)
        # Align top of skater (y_rel in pose_rgba)
        # In pose_rgba, anchor is AY=34, top is AY-32=2 for standing poses, AY-16=18 for fallen poses
        sy_pose = 2 if pid <= 9 else 16
        h_copy = min(40, 40 - sy_pose)
        sub = pose_rgba[sy_pose:sy_pose+h_copy, 8:8+56]
        a_mask = sub[:, :, 3] > 0
        pose_rgb[:h_copy, :56][a_mask] = sub[:, :, :3][a_mask]

        comb = np.hstack([crop_emu, pose_rgb])
        zoom_strips.append(comb)

full = np.vstack(zoom_strips)
Image.fromarray(full).resize((full.shape[1]*3, full.shape[0]*3), Image.NEAREST).save(ART / "skater_emu_vs_rom_3x.png")
print("Saved skater_emu_vs_rom_3x.png cleanly!")

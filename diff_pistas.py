from PIL import Image
import numpy as np
from pathlib import Path

def analyze_diffs(court, f1, f2):
    p1 = Path(f"R:/Documents/Mesen2/LuaScriptData/spc_pistas/{court}_02_{f1}.png")
    p2 = Path(f"R:/Documents/Mesen2/LuaScriptData/spc_pistas/{court}_03_{f2}.png")
    if not p1.exists() or not p2.exists():
        # try without leading dir
        cands1 = list(Path("R:/Documents/Mesen2/LuaScriptData/spc_pistas").glob(f"**/{court}_02_{f1}.png"))
        cands2 = list(Path("R:/Documents/Mesen2/LuaScriptData/spc_pistas").glob(f"**/{court}_03_{f2}.png"))
        if not cands1 or not cands2:
            return
        p1, p2 = cands1[0], cands2[0]
    
    im1 = np.array(Image.open(p1))
    im2 = np.array(Image.open(p2))
    diff = (im1 != im2).any(axis=2)
    diff_count = np.sum(diff)
    print(f"=== {court}: {p1.name} vs {p2.name} -> {diff_count} differing pixels ===")
    
    # check differences by region: top (y < 60), middle (60 <= y < 160), bottom (y >= 160)
    top_diff = np.sum(diff[:60, :])
    mid_diff = np.sum(diff[60:160, :])
    bot_diff = np.sum(diff[160:, :])
    print(f"  Top (y<60): {top_diff} px | Mid (60-160): {mid_diff} px | Bot (y>=160): {bot_diff} px")
    
    # find clusters in top
    if top_diff > 0:
        ys, xs = np.where(diff[:60, :])
        print(f"  Top bounding box: y=[{ys.min()}, {ys.max()}], x=[{xs.min()}, {xs.max()}]")

analyze_diffs("k0", "f03649", "f04049")
analyze_diffs("k1", "f03719", "f04119")
analyze_diffs("k3", "f03859", "f04259")

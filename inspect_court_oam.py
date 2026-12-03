import struct
from pathlib import Path

def parse_oam(path):
    with open(path, "rb") as f:
        data = f.read()
    low = data[:512]
    high = data[512:544]
    sprites = []
    for i in range(128):
        base = i * 4
        x_low, y, tile, attr = low[base:base+4]
        high_byte = high[i >> 2]
        shift = (i & 3) * 2
        x_msb = (high_byte >> shift) & 1
        size = (high_byte >> (shift + 1)) & 1
        x = x_low | (x_msb << 8)
        if x >= 256:
            x -= 512
        if y >= 224 and y < 240:
            continue
        pal = (attr >> 1) & 7
        prio = (attr >> 4) & 3
        fh = (attr >> 6) & 1
        fv = (attr >> 7) & 1
        page = attr & 1
        sprites.append({
            "id": i, "x": x, "y": y, "tile": tile, "page": page,
            "pal": pal, "prio": prio, "fh": fh, "fv": fv, "size": size
        })
    return sprites

for k in ["k0", "k1", "k2", "k3", "k4"]:
    p = Path(f"R:/Documents/Mesen2/LuaScriptData/spc_pistas/oam_{k}.bin")
    if not p.exists():
        continue
    sp = parse_oam(p)
    print(f"=== OAM {k} ({len(sp)} visible sprites) ===")
    for s in sp:
        print(f"  id={s['id']:2d}: pos=({s['x']:4d}, {s['y']:3d}) tile={s['tile']:3d} page={s['page']} pal={s['pal']} prio={s['prio']} sz={s['size']} fh={s['fh']}")

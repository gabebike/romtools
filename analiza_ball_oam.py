import json

path = r"R:\Documents\Proyecto predeterminado\romtools\extraidos\sonda_impactos_oam.jsonl"
with open(path, "r") as f:
    lines = [json.loads(line) for line in f if line.strip()]

for i in range(min(5, len(lines))):
    r = lines[i]
    frm = r["frame"]
    ball_wram = r["ball"]
    ball_sprites = [s for s in r["oam"] if s["tile"] in [128, 129, 130, 131]]
    print(f"Frame {frm}: WRAM ball scr=({ball_wram['scr_x']},{ball_wram['scr_y']}), z_px={ball_wram['z_px']}")
    for s in ball_sprites:
        print(f"   Sprite id={s['id']} tile={s['tile']}(0x{s['tile']:02X}) pos=({s['x']},{s['y']}) pal={s['pal']} sz={s['sz']}")

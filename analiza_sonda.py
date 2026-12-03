import json
import sys

path = r"R:\Documents\Proyecto predeterminado\romtools\extraidos\sonda_impactos_oam.jsonl"
with open(path, "r") as f:
    lines = [json.loads(line) for line in f if line.strip()]

print(f"Total records in jsonl: {len(lines)}")
events = {}
for r in lines:
    ev = r.get("event")
    events[ev] = events.get(ev, 0) + 1
print(f"Event counts: {events}")

# Inspect some records
for i, r in enumerate(lines[:10]):
    ball = r["ball"]
    ev = r["event"]
    frm = r["frame"]
    oam = r["oam"]
    ball_sprites = [s for s in oam if s["tile"] in [0x480, 0x481, 0x482, 0x483, 0x489, 0x48A, 0x48B, 0x48C, 0x490, 0x492]]
    # Also find low ID sprites (player 0, player 1)
    print(f"Rec {i}: Frame {frm} [{ev}] Ball: x={ball['x24']>>8}, y={ball['y24']>>8}, z={ball['z_px']}, dy={ball['dy']}, dz={ball['dz']}, scr=({ball['scr_x']},{ball['scr_y']})")
    print(f"   Ball/FX sprites ({len(ball_sprites)}): {ball_sprites}")
    # Print first 4 player sprites
    p_sprites = oam[:4]
    print(f"   First 4 OAM sprites: {p_sprites}")

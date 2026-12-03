import json
from collections import Counter

path = r"R:\Documents\Proyecto predeterminado\romtools\extraidos\sonda_impactos_oam.jsonl"
with open(path, "r") as f:
    lines = [json.loads(line) for line in f if line.strip()]

all_tiles = Counter()
all_pals = Counter()
all_pages = Counter()

for r in lines:
    for s in r["oam"]:
        full_tile = s["tile"] + (256 if s["page"] else 0)
        all_tiles[full_tile] += 1
        all_pals[s["pal"]] += 1
        all_pages[s["page"]] += 1

print(f"Top 30 tiles: {all_tiles.most_common(30)}")
print(f"Palettes: {all_pals}")
print(f"Pages: {all_pages}")

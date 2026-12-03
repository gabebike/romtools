import json
import os
import pygame

pygame.init()
pygame.display.set_mode((1, 1), pygame.NOFRAME)

base_dir = r"R:\Documents\Proyecto predeterminado\smash-tennis-py"
anim_json = os.path.join(base_dir, "assets", "anim", "anim_acciones.json")
anim_png = os.path.join(base_dir, "assets", "anim", "anim_atlas.png")

print("Files exist:", os.path.exists(anim_json), os.path.exists(anim_png))

with open(anim_json, "r", encoding="utf-8") as f:
    data = json.load(f)

atlas_surf = pygame.image.load(anim_png).convert_alpha()
print("Atlas size:", atlas_surf.get_size())
print("Poses count:", len(data.get("poses", {})))
print("Anclaje K:", data.get("anclaje_k"))
for lado in ["cerca", "lejos"]:
    print(f"Lado {lado} clips:", list(data["lados"][lado]["clips"].keys()))

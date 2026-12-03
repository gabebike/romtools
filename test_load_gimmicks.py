import pygame
from pathlib import Path

pygame.init()
screen = pygame.Surface((256, 224))
SPR = Path("R:/Documents/Proyecto predeterminado/smash-tennis-py/assets/sprites")

s_skater = pygame.image.load(SPR / "gimmick_skater.png").convert_alpha()
s_crab = pygame.image.load(SPR / "gimmick_crab.png").convert_alpha()
s_birds = pygame.image.load(SPR / "gimmick_birds.png").convert_alpha()

print(f"Loaded: skater={s_skater.get_size()}, crab={s_crab.get_size()}, birds={s_birds.get_size()}")
pygame.quit()

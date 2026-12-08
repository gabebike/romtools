import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\smash-tennis-py")
from src.render.camera import Camera
c=Camera(256,224)
for z in (0,3,6,10,11.885,12.2):
    print(z, c.px_m_vertical(z), c.k_altura_original(z) if hasattr(c,'k_altura_original') else '')
print("53 px ->", 53/c.px_m_vertical(11.885), "m")
print("63 px ->", 63/c.px_m_vertical(11.885), "m")

import os, sys
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
sys.path.insert(0, r'R:\Documents\Proyecto predeterminado\smash-tennis-py')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
from src.render.camera import Camera
from src.sim.match import Partido
print('  semilla   pan_x min..max    pan_y min..max   frec x   frec y')
for sem in (1, 3, 7, 11, 23):
    p = Partido(n_humanos=0, dobles=False, court_key='hard', semilla=sem)
    cam = Camera(256, 224)
    xs, ys = [], []
    for _ in range(1700):
        p.update(1/60); cam.calc()
        cam.sigue_pelota(p.ball.ball.x, p.ball.ball.z)
        xs.append(cam.pan_x); ys.append(cam.pan_y)
    xs, ys = np.array(xs), np.array(ys)
    print(f'  {sem:>6}  {xs.min():>6.1f}..{xs.max():>6.1f}   '
          f'{ys.min():>7.1f}..{ys.max():>6.1f}    '
          f'{(np.abs(xs)>=5).mean()*100:>5.1f}%  {(np.abs(ys)>=5).mean()*100:>5.1f}%')
print()
print('  limites del clon: x -16..+16   y -26..+2')
print('  medido en el original: x -16..+16   y -26..+2')

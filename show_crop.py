from PIL import Image
import numpy as np

im = np.array(Image.open('R:/Documents/Proyecto predeterminado/romtools/salida/crop_k0_f03649.png'))
print('Dimensions:', im.shape)
for y in range(0, im.shape[0], 2):
    row = ''
    for x in range(0, im.shape[1]):
        c = im[y, x]
        if c.max() > 60:
            row += '#'
        else:
            row += ' '
    print(f'{y:2d}: {row}')

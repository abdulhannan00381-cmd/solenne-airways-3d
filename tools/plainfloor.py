"""the plain floor (doors, galleys) was lit with rows of seat blocks on it. Without seats it is evenly lit: take the aisle light everywhere, a little darker at the walls."""
import numpy as np
from PIL import Image
for k in ('biz', 'eco'):
    for s in 'ab':
        f = f'public/3d/floor_{k}_{s}.webp'; a = np.array(Image.open(f).convert('RGB')).astype('f4'); l = a.sum(2); c = np.median(a[l >= np.percentile(l, 88)], 0); n = a.shape[0]; e = np.abs(np.linspace(-1, 1, n)); d = 1 - .22 * np.clip((e - .8) / .2, 0, 1)
        o = c * (.93 if s == 'a' else 1.0) * np.ones((n, n, 1)) * d[:, None, None]; Image.fromarray(o.clip(0, 255).astype('u1')).save(f, quality=95); print(f, c.round())

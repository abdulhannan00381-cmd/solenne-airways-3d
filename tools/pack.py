"""PNG light maps -> WebP. Empty areas between the patches are filled with the nearest light first, so edges stay clean.
The PNGs are moved to tools/blender/_tmp so public/ stays small."""
import glob, os, shutil
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt, median_filter, gaussian_filter
for f in glob.glob('public/3d/*.png'):
    a = np.array(Image.open(f)); e = a.sum(2) < 3; i = edt(e, return_distances=False, return_indices=True); a = a[i[0], i[1]]
    n = 7 if '/wall_' in f.replace(os.sep, '/') or '/roof_' in f.replace(os.sep, '/') else 5 if '/seat_' in f.replace(os.sep, '/') else 3      # the baked grain goes, the soft shadows stay
    a = median_filter(a, (n, n, 1)); a = gaussian_filter(a.astype('f4'), (n / 6, n / 6, 0)).round().clip(0, 255).astype('u1')
    Image.fromarray(a).save(f[:-4] + '.webp', quality=92, method=4, use_sharp_yuv=True); shutil.move(f, 'tools/blender/_tmp/' + os.path.basename(f))

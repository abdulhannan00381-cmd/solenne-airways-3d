"""Makes public/3d/detail.webp: 7 tiling 512 px surface patterns stacked vertically (order = LAYER in kit.py, 1..7).
R = colour multiplier (0.5 = unchanged), G,B = surface slope in u,v (0.5 = flat)."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
N = 512; rng = np.random.default_rng(5); W = dict(mode='wrap')
def noise(sx, sy): a = gf(rng.standard_normal((N, N)), (sy, sx), **W); return a / a.std()
Y, X = np.mgrid[0:N, 0:N] / N
def norm(a, lo=-2.5, hi=2.5): return np.clip((a - lo) / (hi - lo), 0, 1)
def pack(col, h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; return np.stack([col, .5 + gx, .5 + gy], -1)
out = []
# walnut: grain runs along v (upright), growth rings warped by slow noise, pores
w = noise(40, 160) * .035 + noise(12, 120) * .010; ring = np.sin(2 * np.pi * (X * 7 + w * 7)); fine = noise(.8, 45); band = noise(26, 200); pores = np.clip(noise(.55, 7) - 1.5, 0, 1.5)
c = .50 + .10 * ring + .055 * fine + .085 * band - .13 * pores; out.append(pack(c, -pores * .5 + fine * .06, .28))
# leather: pebbled cells
pts = rng.random((900, 2)); from scipy.spatial import cKDTree
P = np.concatenate([pts + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]); d, _ = cKDTree(P).query(np.stack([X.ravel(), Y.ravel()], 1), k=2); e = np.clip((d[:, 1] - d[:, 0]).reshape(N, N) * 90, 0, 1) ** .6; e = gf(e, 1, **W)
out.append(pack(.47 + .045 * e + .02 * noise(30, 30), e + .08 * noise(1, 1), .20))
# woven fabric
k = 64; warp = np.abs(np.sin(np.pi * X * k)); weft = np.abs(np.sin(np.pi * Y * k)); ch = ((np.floor(X * k) + np.floor(Y * k)) % 2); h = np.where(ch > 0, warp * .9 + weft * .25, weft * .9 + warp * .25); m = noise(1.1, 1.1)
out.append(pack(.34 + .20 * h + .045 * m + .02 * noise(9, 9), gf(h, .7, **W), .30))
# carpet: tufts with a faint diamond pattern
t = noise(1.2, 1.2); dia = np.sin(2 * np.pi * (X * 8 + Y * 8)) * np.sin(2 * np.pi * (X * 8 - Y * 8)); out.append(pack(.47 + .085 * t + .05 * dia, gf(t, .6, **W), .18))
b = noise(60, .6); out.append(pack(.5 + .035 * b, b * .5, .10))               # brushed metal
b = noise(1.4, 1.4); out.append(pack(.5 + .010 * noise(3, 3), b, .030))          # fine moulded plastic
out.append(pack(.5 + .012 * noise(50, 50), noise(25, 25) * .3, .05))               # painted panel
a = np.concatenate([norm(x, 0, 1) for x in out]); Image.fromarray((a * 255 + .5).astype('u1')).save('public/3d/detail.webp', quality=88, method=5); print(a.shape)

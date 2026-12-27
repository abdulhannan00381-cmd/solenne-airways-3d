"""Clean light for rounded parts: reads the baked light picture at every point of the mesh, smooths it over the surface and
stores it in the points (uv1 = seated, roof open; colour alpha = 0 marks it). Large flat parts keep the light picture.
usage: smoothlight.py SRC_DIR name...   reads SRC_DIR/name.bin, writes public/3d/name.bin"""
import sys, json, struct, numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src = sys.argv[1]
def load(p):
    d = bytearray(open(p, 'rb').read()); l = struct.unpack('<I', d[:4])[0]; h = json.loads(d[4:4 + l]); return d, h, 4 + l
def view(d, h, at, k, t): o, n = h['buffers'][k]; return np.frombuffer(d, t, n // np.dtype(t).itemsize, at + o)
for name in sys.argv[2:]:
    base = name.replace('_lo', ''); d, h, at = load(f'{src}/{name}.bin'); mn, mx = np.array(h['min']), np.array(h['max'])
    P = view(d, h, at, 'position', '<u2').reshape(-1, 4)[:, :3] / 65535 * (mx - mn) + mn; N = view(d, h, at, 'normal', 'i1').reshape(-1, 4)[:, :3].astype(float); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    I = view(d, h, at, 'index', '<u4').reshape(-1, 3); UV = view(d, h, at, 'uv1', '<u2').reshape(-1, 2); uv = UV / 65535; C = view(d, h, at, 'color', 'u1').reshape(-1, 4); n = len(P)
    if name == 'suite_w' or name == 'suite_c' or name == 'seat_eco': print(name, 'alpha values', np.unique(C[:, 3])[:6])
    q = np.unique(np.round(P / 0.0015).astype(int), axis=0, return_inverse=True)[1].ravel(); e = np.r_[I[:, :2], I[:, 1:], I[:, [2, 0]]]
    comp = connected_components(coo_matrix((np.ones(len(e)), (q[e[:, 0]], q[e[:, 1]])), (q.max() + 1,) * 2), directed=False)[1][q]; el = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1); ec = comp[e[:, 0]]
    area = np.linalg.norm(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), axis=1) / 2; tl = np.sqrt(area); tc = comp[I[:, 0]]; m = comp.max() + 1
    big = np.zeros(m); np.maximum.at(big, tc, tl); smooth = big < (0.10 if 'seat' in name else 0.075); use = smooth[comp]
    out = []
    for s in 'ab':
        L = np.array(Image.open(f'public/3d/{base}_{s}.webp').convert('RGB')).astype(float) @ [.3, .6, .1] / 255; H, W = L.shape; acc = np.zeros(n); w = np.zeros(n) + 1e-9
        for b in ((.7, .15, .15), (.5, .25, .25), (.34, .33, .33), (.5, .4, .1), (.5, .1, .4)):
            for r in range(3):
                u = uv[I[:, r]] * b[0] + uv[I[:, (r + 1) % 3]] * b[1] + uv[I[:, (r + 2) % 3]] * b[2]; v = L[((1 - u[:, 1]) * H).astype(int).clip(0, H - 1), (u[:, 0] * W).astype(int).clip(0, W - 1)]; np.add.at(acc, I[:, r], v * area); np.add.at(w, I[:, r], area)
        out.append(acc / w)
    # smoothing over the surface: neighbours along edges and copies of the same point count when they face the same way
    order = np.argsort(q, kind='stable'); same = np.c_[order[:-1], order[1:]][q[order[:-1]] == q[order[1:]]]; E = np.r_[e, same, same]; E = E[(N[E[:, 0]] * N[E[:, 1]]).sum(1) > .55]; E = np.r_[E, E[:, ::-1]]; dist = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); A = coo_matrix((np.exp(-(dist / .03) ** 2) + .02, (E[:, 0], E[:, 1])), (n, n)).tocsr(); deg = np.asarray(A.sum(1)).ravel()
    for k in range(2):
        v = out[k]
        for _ in range(14): v = np.where(deg > 0, .35 * v + .65 * (A @ v) / np.maximum(deg, 1e-9), v)
        out[k] = v
    val = (np.c_[out[0], out[1]].clip(0, 1) * 65535).round().astype('<u2')
    o, _ = h['buffers']['uv1']; new = UV.copy(); new[use] = val[use]; d[at + o:at + o + new.nbytes] = new.tobytes(); c = C.copy(); c[:, 3] = 255; c[use, 3] = 0; o, _ = h['buffers']['color']; d[at + o:at + o + c.nbytes] = c.tobytes()
    if name.startswith('suite_w'):   # the small brown stub in front of the window
        ctr = [(i, P[comp == i].min(0), P[comp == i].max(0)) for i in range(m)]
        for i, a, b in ctr:
            if (C[comp == i][0, :3].astype(int) - [189, 165, 132]).__abs__().sum() < 30 and a[1] > .85 and (b - a).max() < .3 and a[0] > .2:
                J = I.copy(); J[comp[I[:, 0]] == i] = 0; I = J; o, _ = h['buffers']['index']; d[at + o:at + o + J.nbytes] = J.astype('<u4').tobytes(); print('  removed old lamp part', i)
    open(f'public/3d/{name}.bin', 'wb').write(d); print(name, n, 'points,', '%.0f%%' % (use.mean() * 100), 'smooth light', smooth.sum(), 'of', m, 'parts')

"""Outside of the aeroplane: ext_hull, ext_roof, ext_wing, ext_engine, ext_tail.
Run:  bash tools/heavy.sh ".../blender.exe" -b -P tools/blender/exterior.py -- [hull roof wing engine tail] [--noao] [--noexport] [--view top,front,...]
Every painted surface is a 2D patch (u,v) cut exactly along paint edges, panel gaps, windows and letters, then wrapped onto
an analytic surface with analytic normals. So paint is never a floating decal and curved skin shades perfectly smooth."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
from mathutils.geometry import delaunay_2d_cdt
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
VIEWS = ARG[ARG.index('--view') + 1].split(',') if '--view' in ARG else []
ALL = ['hull', 'roof', 'wing', 'engine', 'tail']; WANT = [a for a in ALL if a in ARG] or (ALL if not VIEWS else [])
reset(); F = PLANE['fuselage']; R = F['radius']; ZC = F['centreY']; CF, CR = F['cabinFront'], F['cabinRear']; NOSE, TAIL = F['nose'], F['tail']; CUT = PLANE['cut']; rad = math.radians
A = np.asarray
# ---------------------------------------------------------------- paint
GREEN = M('green', '#01411C', 'panel', .30); GREEN2 = M('green2', '#02381A', 'panel', .34); GLINE = M('gline', '#012A12', 'panel', .5); GOLD = M('gold', '#C9A54A', 'panel', .3, .35)
WHITE = M('white', '#EEF0EE', 'panel', .28); WLINE = M('wline', '#C3C8C6', 'panel', .45); GAP = M('gap', '#7C8484', 'panel', .55); FRAME = M('frame', '#C9CDCC', 'panel', .38); REVEAL = M('reveal', '#DDE0DE', 'none', .5)
SHELF = M('shelf', '#D8DAD6', 'none', .6); GLASS = M('glass', '#0A1014', 'none', .07); SEAL = M('seal', '#3B4245', 'none', .5)
W1 = M('w1', '#C2C5C2', 'panel', .36); W2 = M('w2', '#B2B6B4', 'panel', .38); W3 = M('w3', '#CFD1CE', 'panel', .34); WU = M('wu', '#B4B9B9', 'panel', .4); WGAP = M('wgap', '#4B5254', 'none', .6); WSOFT = M('wsoft', '#A7ACAC', 'panel', .45)
METAL = M('metal', '#C9CBCC', 'brushed', .22, 1.); METAL2 = M('metal2', '#8E8F90', 'brushed', .36, 1.); HOT = M('hot', '#75695E', 'brushed', .42, 1.); BLADE = M('blade', '#8A9096', 'brushed', .3, .9); DARK = M('dark', '#15191B', 'none', .7); LINER = M('liner', '#9BA1A3', 'panel', .5)
RED = M('nred', '#FF2A1E', 'none', .2, 0, .8); GRN = M('ngrn', '#19E06A', 'none', .2, 0, .8); LAMP = M('lamp', '#F4F7FF', 'none', .15, 0, .5)

# ---------------------------------------------------------------- patch tool
def inside(poly, pts):
    """even-odd test. poly = list of loops, pts = n x 2"""
    r = np.zeros(len(pts), bool); al = np.concatenate(poly); lo, hi = al.min(0), al.max(0); k = np.where((pts >= lo).all(1) & (pts <= hi).all(1))[0]
    if not len(k): return r
    q = pts[k]; c = np.zeros(len(k), bool)
    for l in poly:
        a = A(l); b = np.roll(a, -1, 0)
        for (x0, y0), (x1, y1) in zip(a, b):
            if y0 != y1: c ^= ((y0 > q[:, 1]) != (y1 > q[:, 1])) & (q[:, 0] < (x1 - x0) * (q[:, 1] - y0) / (y1 - y0) + x0)
    r[k] = c; return r
def patch(us, vs, regions, base, P, out, cols=False, lines=(), name='patch'):
    """us, vs: grid. regions: [(loops, material or None for a hole)], later wins. base(uv)->material index list or one material.
    lines: extra open polylines to cut along. P(u,v)->n x 3. out: n x 3 -> rough outward vectors"""
    V = [(u, v) for v in vs for u in us]; nu = len(us); E = [(j * nu + i, j * nu + i + 1) for j in range(len(vs)) for i in range(nu - 1)]
    if cols: E += [(j * nu + i, (j + 1) * nu + i) for j in range(len(vs) - 1) for i in range(nu)]
    else: E += [(j * nu + i, (j + 1) * nu + i) for j in range(len(vs) - 1) for i in (0, nu - 1)]
    for loops, m in regions:
        for l in loops: k = len(V); n = len(l); V += [tuple(p) for p in l]; E += [(k + i, k + (i + 1) % n) for i in range(n)]
    for l in lines: k = len(V); V += [tuple(p) for p in l]; E += [(k + i, k + i + 1) for i in range(len(l) - 1)]
    r = delaunay_2d_cdt([Vector(p) for p in V], E, [], 0, 2e-5, False); uv = A([tuple(p) for p in r[0]], 'f8'); T = A([t for t in r[2] if len(t) == 3], 'i4')
    c = uv[T].mean(1); e1, e2 = uv[T[:, 1]] - uv[T[:, 0]], uv[T[:, 2]] - uv[T[:, 0]]; ar = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; T = np.where((ar < 0)[:, None], T[:, ::-1], T)
    ok = (np.abs(ar) > 1e-9) & (c[:, 0] > us[0]) & (c[:, 0] < us[-1]) & (c[:, 1] > vs[0]) & (c[:, 1] < vs[-1]); mats = []
    def mi(m):
        if m not in mats: mats.append(m)
        return mats.index(m)
    mid = np.zeros(len(T), 'i4')
    if callable(base):
        for m, k in base(c): mid[k] = mi(m)
    else: mid[:] = mi(base)
    for loops, m in regions:
        k = inside([A(l) for l in loops], c)
        if m is None: ok &= ~k
        else: mid[k] = mi(m)
    T, mid = T[ok], mid[ok]; use, inv = np.unique(T, return_inverse=True); T = inv.reshape(-1, 3); uv = uv[use]; u, v = uv[:, 0], uv[:, 1]; h = 1e-4
    X = P(u, v); du = P(np.minimum(u + h, us[-1]), v) - P(np.maximum(u - h, us[0]), v); dv = P(u, np.minimum(v + h, vs[-1])) - P(u, np.maximum(v - h, vs[0])); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-15)[:, None]
    if (N * out(X)).sum() < 0: N = -N; T = T[:, ::-1]
    me = bpy.data.meshes.new(name); me.from_pydata(X.tolist(), [], T.tolist()); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', mid); me.polygons.foreach_set('use_smooth', [True] * len(T)); me.update()
    me.normals_split_custom_set_from_vertices(N.tolist()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def rrect(x0, x1, y0, y1, r, n=5):
    return A([(cx + r * math.cos(rad(a0 + 90 * i / n)), cy + r * math.sin(rad(a0 + 90 * i / n))) for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)) for i in range(n + 1)])
def rpoly(p, r, n=5):
    """polygon with rounded corners"""
    p = [Vector(q) for q in p]; o = []
    for i, q in enumerate(p):
        a = (p[i - 1] - q).normalized(); b = (p[(i + 1) % len(p)] - q).normalized(); s, e = q + a * r, q + b * r
        for k in range(n + 1): t = k / n; o.append(tuple(s * (1 - t) ** 2 + q * 2 * t * (1 - t) + e * t * t))
    return A(o)
def strip(pts, w):
    """thin band around an open polyline -> closed loop"""
    p = A(pts, 'f8'); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]] * w / 2; return np.r_[p + n, (p - n)[::-1]]
def seg(a, b, n): return np.linspace(a, b, n + 1)
def sst(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def text_loops(s, font, cap, spacing=1.15):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = bpy.data.fonts.load('C:/Windows/Fonts/' + font); c.size = 1; c.space_character = spacing; c.resolution_u = 4; c.dimensions = '2D'; c.fill_mode = 'NONE'; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = o.to_mesh(); V = [tuple(v.co[:2]) for v in me.vertices]; nb = {}
    for e in me.edges: a, b = e.vertices; nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    o.to_mesh_clear(); bpy.data.objects.remove(o); L = []; seen = set()
    for s0 in nb:
        if s0 in seen: continue
        l = [s0]; seen.add(s0)
        while True:
            n = [q for q in nb[l[-1]] if q not in seen]
            if not n: break
            l.append(n[0]); seen.add(n[0])
        q = A([V[i] for i in l]); keep = np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1e-4; L.append(q[keep])
    al = np.concatenate(L); lo, hi = al.min(0), al.max(0); k = cap / (hi[1] - lo[1]); return [(l - (lo + hi) / 2) * k for l in L if len(l) > 2]

# ---------------------------------------------------------------- fuselage shape
def section(x):
    """half width, height above and below the widest line, and that line's Z"""
    x = np.asarray(x, 'f8'); u = np.clip((NOSE - x) / (NOSE - CF), 1e-7, 1); q = 1 - u
    w = R * (1 - q ** 1.42) ** .61; zc = ZC - .95 * q ** 1.8; hu = R * (1 - q ** 1.42) ** .62; hl = R * (1 - q ** 1.75) ** .53
    ez = lambda t, a: np.where(t < a, t * t / (2 * a), t - a / 2) / (1 - a / 2)
    pre = sst((-19 - x) / 24); t = np.clip((CR - x) / (CR - TAIL), 0, 1); e = ez(t, .5); up = np.clip((-19 - x) / (-19 - TAIL), 0, 1)
    top = ZC + R - (ZC + R - 2.42) * e; bot = (ZC - R) + (1.72 - (ZC - R)) * ez(up, .55); wt = R - .02 * pre - (R - .02 - .34) * e; mid = ZC + (2.06 - ZC) * e
    a = x < -19; return np.where(a, wt, w), np.where(a, top - mid, hu), np.where(a, mid - bot, hl), np.where(a, mid, zc)
def fus(x, v):
    w, hu, hl, zc = section(x); f = np.asarray(v) / R; s = np.sin(f); return np.c_[x, -w * np.cos(f), zc + np.where(s > 0, hu, hl) * s]
def fout(X): return np.c_[0 * X[:, 0], X[:, 1], X[:, 2] - section(X[:, 0])[3]]
def el(z): return np.arcsin(np.clip((np.asarray(z) - ZC) / R, -1, 1))          # elevation of height z on the cylinder
def side(th, sd): return R * (2 * math.pi + th if sd < 0 else math.pi - th)     # elevation -> v. sd -1 right wing side, +1 left
def on(loop, sd): l = A(loop); return np.c_[l[:, 0], side(el(l[:, 1]), sd)]     # loop given in (x, Z)
WX = [k * PLANE['windowPitch'] for k in range(-44, 47)]; DOORS = [28.9, 3.9, -9.4, -26.5]; WX = [x for x in WX if min(abs(x - d) for d in DOORS) > .74 and -28.5 <= x <= 29.8]
WIN = A(superellipse(.15, .23, 3.1, 32))
def belly(x):
    """elevation of the green edge along the body"""
    x = np.asarray(x, 'f8'); b = sst((16 - x) / 7) * sst((x + 11.5) / 7); t = np.clip((-9 - x) / 20, 0, 1.2); n = np.clip((x - 20) / 13.4, 0, 1)
    return np.radians(-27 + 16 * b - 62.9 * n ** 1.7 + 117 * t ** 2.4)
BX = np.r_[np.linspace(NOSE - .001, 30, 26), np.linspace(29, -8, 38), np.linspace(-8.5, -29.4, 60)]
def livery():
    reg, lines = [], []
    for sd in (-1, 1):
        l = np.c_[BX, side(belly(BX), sd)]; lines.append(l); d = np.gradient(l, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]] * (1 if sd > 0 else -1); fade = np.clip((33.4 - BX) / 6, 0, 1)[:, None] ** .7; k = BX < 33.35
        n *= -1 if ((n[30] * [0, 1])[1] > 0) == (sd > 0) else 1
        reg.append(([np.r_[(l + n * .075 * fade)[k], (l + n * .165 * fade)[k][::-1]]], GOLD))
    def base(c):
        th = np.where(c[:, 1] > 1.5 * math.pi * R, c[:, 1] / R - 2 * math.pi, math.pi - c[:, 1] / R); g = th < belly(c[:, 0]); return [(WHITE, ~g), (GREEN, g)]
    return reg, lines, base
def ring(x0, x1, z0, z1, r, w, m, sd): return [([on(rrect(x0 - w, x1 + w, z0 - w, z1 + w, r + w), sd), on(rrect(x0, x1, z0, z1, r), sd)], m)]
def doors(m=GAP):
    r = []
    for sd in (-1, 1):
        for x in DOORS:
            r += ring(x - .535, x + .535, -.02, 1.98, .16, .016, m, sd); r.append(([on(rrect(x - .13, x + .13, 1.0, 1.36, .11), sd)], FRAME)); r.append(([on(rrect(x - .095, x + .095, 1.035, 1.325, .085), sd)], GLASS)); r.append(([on(rrect(x + .2, x + .42, .86, .93, .03), sd)], m))
    return r
def joints(xs, els, w=.012):
    """skin joints: hoops at xs, long seams at the elevations"""
    r = [([A([(x - w / 2, .4 * R * math.pi), (x + w / 2, .4 * R * math.pi), (x + w / 2, 2.6 * R * math.pi), (x - w / 2, 2.6 * R * math.pi)])], 'J') for x in xs]
    for e in els:
        for sd in (-1, 1): v = side(rad(e), sd); r.append(([A([(CR + .2, v - w / 2), (CF - .1, v - w / 2), (CF - .1, v + w / 2), (CR + .2, v + w / 2)])], 'J'))
    return r
def jbase(base, js):
    """joints take a tone from the paint below them, so the lines stay quiet"""
    def f(c):
        o = base(c); k = np.zeros(len(c), bool)
        for l, _ in js: k |= inside([A(q) for q in l], c)
        return o + [(GLINE if m is GREEN else WLINE, a & k) for m, a in o]
    return f
ROWS = [R * rad(a) for a in np.arange(90, 450.1, 3.75)]; TC = el(CUT)
FONT = 'constan.ttf'
def title(text, cap, x, z, m, spacing):
    r = []; T = text_loops(text, FONT, cap, spacing)
    for sd in (-1, 1): r.append(([np.c_[x + l[:, 0] * (1 if sd < 0 else -1), side(el(z) + l[:, 1] / R, sd)] for l in T], m))
    return r
# ---- cockpit glass, given as (degrees around a vertical axis, Z) and thrown onto the nose
AX = 31.7
def cockpit(loop, sd):
    l = A(loop); a = np.radians(l[:, 0]); z = l[:, 1]; lo = np.zeros(len(l)); hi = np.full(len(l), 4.4)
    for _ in range(50):
        r = (lo + hi) / 2; x = AX + r * np.cos(a); y = r * np.sin(a); w, hu, hl, zc = section(np.minimum(x, NOSE - 1e-6)); f = (y / w) ** 2 + ((z - zc) / np.where(z > zc, hu, hl)) ** 2; o = (f > 1) | (x >= NOSE); hi = np.where(o, r, hi); lo = np.where(o, lo, r)
    x = AX + lo * np.cos(a); y = lo * np.sin(a); w, hu, hl, zc = section(x); th = np.arctan2((z - zc) / np.where(z > zc, hu, hl), y / w); return np.c_[x, [side(t, sd) for t in th]]
def dens(p, n=6):
    p = A(p, 'f8'); q = np.roll(p, -1, 0); return np.concatenate([a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None] for a, b in zip(p, q)])
PANES = [[(1.3, 1.34), (33, 1.40), (31.5, 2.06), (1.3, 2.12)], [(35.6, 1.41), (61, 1.50), (57, 1.97), (34.2, 2.05)], [(63.6, 1.52), (84, 1.66), (76, 1.86), (59.8, 1.955)]]
def cockpits():
    r = []; k = A([.04, 1])
    for sd in (-1, 1):
        for p in PANES:
            q = A(p) * k; c = q.mean(0); g = rpoly(q, .07, 4); f = rpoly(c + (q - c) + np.sign(q - c) * .026, .09, 4); r += [([cockpit(dens(f, 7) / k, sd)], SEAL), ([cockpit(dens(g, 7) / k, sd)], GLASS)]
    return r

# ---------------------------------------------------------------- hull
def rim():
    """white capped skin edge, then a lower shelf that closes the gap to the cabin wall"""
    o = []; xs = np.linspace(CR, CF, 61); P = [(2.98, 0, WHITE), (2.972, .010, WHITE), (2.945, .010, WHITE), (2.937, 0, WHITE), (2.937, -.03, SHELF), (2.83, -.03, SHELF)]
    for sd in (-1, 1):
        for (r0, d0, m), (r1, d1, _) in zip(P, P[1:]):
            y = lambda r, d: sd * math.sqrt(r * r - (CUT + d - ZC) ** 2); v = [(x, y(r, d), CUT + d) for r, d in ((r0, d0), (r1, d1)) for x in xs]; n = len(xs); f = [(i, i + 1, n + i + 1, n + i) if sd < 0 else (i, n + i, n + i + 1, i + 1) for i in range(n - 1)]; o.append(mesh(v, f, m, False, 'rim'))
    a = np.linspace(TC, math.pi - TC, 49)
    for x, s in ((CF, -1), (CR, 1)):
        for (r0, d0, m), (r1, d1, _) in zip(P, P[1:]):
            v = [(x + s * d, -r * math.cos(t), ZC + r * math.sin(t)) for r, d in ((r0, d0), (r1, d1)) for t in a]; n = len(a); ob = mesh(v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], m, True, 'rimend')
            if (sum(p.normal.x for p in ob.data.polygons) * s < 0) if abs(d0 - d1) < .001 else False: ob.data.flip_normals()
            o.append(ob)
    return o
def reveals():
    """short tunnels through the skin at each window"""
    o = []; V, Fc = [], []; n = len(WIN); D = [(0, 1), (.012, .985), (.05, .97), (.125, .95)]
    for sd in (-1, 1):
        for x in WX:
            k = len(V)
            for d, s in D:
                for a, b in WIN: t = el(1.16 + b); r = R - d; yy = math.cos(t) * r; zz = ZC + math.sin(t) * r; V.append((x + a * s, sd * yy, zz - b * (1 - s)))
            for j in range(len(D) - 1):
                for i in range(n): q = (k + j * n + i, k + j * n + (i + 1) % n, k + (j + 1) * n + (i + 1) % n, k + (j + 1) * n + i); Fc.append(q if sd < 0 else q[::-1])
    o.append(mesh(V, Fc, REVEAL, True, 'reveal')); return o
def blade(x, y, z, h, c, m, up=1, w=.03):
    """little swept antenna"""
    rs = []
    for t in (0, .5, .9, 1.): cc = c * (1 - .55 * t) * (.55 if t == 1 else 1); xx = x - .5 * h * t; rs.append([(xx + cc * (.5 - .5 * math.cos(a)) * -1 + c / 2, y + w * math.sin(a) * (1 - .4 * t) * (.4 if t == 1 else 1), z + up * h * t) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)])
    return loft(rs, m, name='ant')
def hull():
    reg, lines, base = livery(); js = joints([33.2, 27.2, 21.4, 15.3, 9.2, 1.4, -4.7, -12.6, -18.7, -24.8, -30.4, -33.6], [-14, 12, -48], .012); g = []
    for sd in (-1, 1):
        for x in WX: g.append(([on(WIN * [1.13, 1.09] + [x, 1.16], sd)], FRAME))
        for x in WX: g.append(([on(WIN + [x, 1.16], sd)], None))
    cargo = ring(18.2, 20.9, -1.75, -.35, .12, .014, GLINE, -1) + ring(-15.3, -12.7, -1.7, -.3, .12, .014, GLINE, -1) + ring(-19.6, -18.5, -1.5, -.45, .12, .012, GLINE, -1)
    hole = [([A([(CR, R * 0), (CF, R * 0), (CF, R * (math.pi - TC)), (CR, R * (math.pi - TC))])], None), ([A([(CR, R * (2 * math.pi + TC)), (CF, R * (2 * math.pi + TC)), (CF, R * 9), (CR, R * 9)])], None)]
    us = sorted({round(float(x), 5) for x in np.r_[NOSE - .0004, NOSE - (NOSE - CF) * np.linspace(.03, 1, 40) ** 2, np.linspace(CF, CR, 61), np.linspace(CR, TAIL, 26)]})
    vs = sorted(ROWS + [R * (math.pi - TC), R * (2 * math.pi + TC)])
    o = [patch(us, vs, reg + doors() + cargo + title('SOLENNE AIRWAYS', .40, 21.6, .36, GREEN, 1.5) + cockpits() + g + hole, jbase(base, js), fus, fout, True, lines + [l for q, _ in js for l in [A(list(q[0]) + [q[0][0]])]], 'hull')]
    w, hu, hl, zc = [float(k) for k in section(NOSE - .0004)]; o.append(mesh([(NOSE - .0004, -w * math.cos(a), zc + (hu if math.sin(a) > 0 else hl) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], [tuple(range(24))[::-1]], WHITE, False, 'tip'))
    o += rim() + reveals() + fairing()
    for x, sgn in ((CR - .75, 1), (CF + .5, -1)):                             # closed bulkheads set back behind both openings
        w, hu, hl, zc = [float(k) for k in section(x)]; b = mesh([(x, -.985 * w * math.cos(a), zc + .985 * (hu if math.sin(a) > 0 else hl) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)], [tuple(range(64))], SHELF, False, 'bulk'); o.append(b)
        if b.data.polygons[0].normal.x * sgn < 0: b.data.flip_normals()
    # APU exhaust
    w, hu, hl, zc = [float(k) for k in section(TAIL)]
    def rg(x, s, dz=0): return [(x, -w * s * math.cos(a), zc + dz + (hu if math.sin(a) > 0 else hl) * s * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    o += [sharp(loft([rg(TAIL + .02, 1.0), rg(TAIL - .22, .90, .015), rg(TAIL - .25, .86, .015), rg(TAIL - .23, .80, .015), rg(TAIL + .1, .74, .01)][::-1], METAL2, cap=False, name='apu'), 50), loft([rg(TAIL - .02, .80, .012), rg(TAIL - .019, .01, .012)], DARK, cap=False)]
    for q in o[-2:]: fix(q)
    o += [blade(17, 0, -2.42, .32, .42, WHITE, -1), blade(-14.5, 0, -2.42, .30, .4, WHITE, -1), blade(31.6, 0, 3.47, .26, .36, WHITE)]
    o.append(revolve([(.11, 0), (.10, .05), (.07, .10), (.02, .125)], (2, 0, -2.86), RED, 16, rot=(math.pi, 0, 0)))
    for sd in (-1, 1):
        for x, z in ((33.7, -.35), (33.5, -.6)): y = float(np.interp(0, [0, 1], [0, 0])); w_, hu_, hl_, zc_ = [float(k) for k in section(x)]; y = w_ * math.sqrt(max(0, 1 - ((z - zc_) / hl_) ** 2 if z < zc_ else 1 - ((z - zc_) / hu_) ** 2)); o += [box((.16, .10, .03), (x, sd * (y + .04), z), METAL2, .01), tube([(x, sd * (y + .09), z), (x + .22, sd * (y + .09), z)], .012, METAL2, 8)]
    return o
def fairing():
    """wing to body fairing: hugs the belly and swells around the wing root"""
    XA, XB = 15.6, -11.
    def P(x, v):
        q = np.asarray(v) / 10; th = belly(x) - rad(.3); half = math.pi / 2 + th; f = 1.5 * math.pi + q * half; w, hu, hl, zc = section(x); s = np.sin(f)
        B = sst((XA - x) / 5.5) * sst((x - XB) / 7.5); off = -.05 + B * (.05 + .40 * (1 - np.abs(q) ** 7) * (.75 + .25 * np.abs(q))); off = np.where(np.abs(q) > .995, off - .02, off); return np.c_[x, -(w + off) * np.cos(f), zc + np.where(s > 0, hu, hl + off) * s]
    r = []
    for x in (11.2, 7.4, 1.8, -3.6, -7.): r.append(([strip([(x, v) for v in np.linspace(-9.9, 9.9, 40)], .012)], GLINE))
    for v in (0, -3.4, 3.4): r.append(([strip([(x, v) for x in np.linspace(1.8, -3.6, 12)], .03)], GLINE))
    return [patch(np.linspace(XB, XA, 54), np.linspace(-10, 10, 53), r, GREEN, P, fout, True, name='fairing')]
def roof():
    reg, lines, base = livery(); js = joints([27.2, 21.4, 15.3, 9.2, 1.4, -4.7, -12.6, -18.7, -24.8], [38, 68], .012)
    a, b = R * TC, R * (math.pi - TC); vs = [a] + [R * rad(k) for k in np.arange(0, 180, 3.75) if a + .02 < R * rad(k) < b - .02] + [b]
    def wrap(rs): return [([l - [0, 2 * math.pi * R] if A(l)[:, 1].mean() > 1.5 * math.pi * R else l for l in L], m) for L, m in rs]
    def base2(c): d = c.copy(); d[:, 1] = np.where(d[:, 1] < R * math.pi / 2, d[:, 1] + 2 * math.pi * R, d[:, 1]); return jbase(base, js)(d)
    ln = [l - [0, 2 * math.pi * R] if A(l)[:, 1].mean() > 1.5 * math.pi * R else l for l in lines] + [A(list(q[0]) + [q[0][0]]) - [0, d] for q, _ in js for d in (0, 2 * math.pi * R)]
    L = [l for l in ln]; reg = [([l - [0, 2 * math.pi * R] if sd == 0 else l for l in q[0]], q[1]) for sd, q in enumerate(reg)]
    o = [patch(list(np.linspace(CR, CF, 61)), vs, reg + wrap(doors()) + wrap(title('SOLENNE', 1.05, 15.5, 2.42, GREEN, 1.7)), base2, fus, fout, False, L, 'roof')]
    dome = [[(x, w * math.cos(a), ZC + R - .10 + h * math.sin(a)) for a in np.linspace(0, math.pi, 25)] for x, w, h in [(-5 - 3.2 * (1 - math.cos(t)) / 2, .62 * math.sin(t) ** .7 + .001, .40 * math.sin(t) ** .6 + .001) for t in np.linspace(.02, math.pi - .02, 28)]]
    o.append(loft(dome, WHITE, cap=False, close=False, name='satcom')); d = o[-1].data
    if sum(p.normal.z for p in d.polygons) < 0: d.flip_normals()
    o += [blade(24.4, 0, ZC + R - .02, .34, .42, WHITE), blade(10.6, 0, ZC + R - .02, .34, .42, WHITE), blade(-16, 0, ZC + R - .02, .34, .42, WHITE), revolve([(.11, 0), (.10, .05), (.07, .10), (.02, .125)], (4.6, 0, ZC + R - .01), RED, 16)]; return o

# ---------------------------------------------------------------- flying surfaces
class Foil:
    """swept aerofoil surface. y = distance along span, s in 0..1 with chord fraction s*s. sg: +1 upper, -1 lower"""
    def __init__(k, le, ch, tc, z, camber=.0, twist=lambda y: 0 * y, end=None, V=8.): k.le, k.ch, k.tc, k.z, k.camber, k.twist, k.end, k.V = le, ch, tc, z, camber, twist, end, V
    def raw(k, y, s, sg):
        y = np.asarray(y, 'f8'); c = np.asarray(s) ** 2; ch = k.ch(y); t = k.tc(y); e = np.sqrt(np.clip((k.end - y) / .22, 0, 1).clip(1e-6, 1) * (2 - np.clip((k.end - y) / .22, 0, 1)))
        h = 5 * t * (.2969 * np.sqrt(c) - .126 * c - .3516 * c ** 2 + .2843 * c ** 3 - .1015 * c ** 4) * ch * e; m = k.camber * 4 * c * (1 - c) * (.35 + 1.1 * c) * ch; d = c * ch; dz = m + sg * h; tw = k.twist(y); p = .4 * ch
        return k.le(y) - d, k.z(y) + dz + (p - d) * np.sin(tw)          # x, height
    def uv(k, pts):
        """(y, x) plan points -> patch coordinates"""
        p = A(pts, 'f8'); c = (k.le(p[:, 0]) - p[:, 1]) / k.ch(p[:, 0]); return np.c_[p[:, 0], np.sqrt(np.clip(c, 0, 1)) * k.V]
    def cy(k, pts):
        """(y, chord fraction) -> plan points (y, x)"""
        p = A(pts, 'f8'); return np.c_[p[:, 0], k.le(p[:, 0]) - p[:, 1] * k.ch(p[:, 0])]
    def line(k, a, b, w, n=14): return k.uv(strip(k.cy(seg(a, b, n)), w))
    def area(k, y0, y1, c0, c1, n=10): return k.uv(k.cy(np.r_[seg((y0, c0), (y1, c0), n), seg((y1, c1), (y0, c1), n)]))
def foil_mesh(f, ys, sec, regs, base, place, up, name, te=WGAP):
    o = []
    for sg in (1, -1):
        o.append(patch(list(ys), [f.V * k for k in sec], regs[0 if sg > 0 else 1], base[0 if sg > 0 else 1], lambda u, v, sg=sg: place(*f.raw(u, v / f.V, sg), u), lambda X, sg=sg: np.tile(A(up, 'f8') * sg, (len(X), 1)), True, name=name))
    y = A(ys, 'f8'); a = place(*f.raw(y, 1 + 0 * y, 1), y); b = place(*f.raw(y, 1 + 0 * y, -1), y); n = len(y); q = mesh(np.r_[a, b], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], te, False, 'te')
    if sum(p.normal.x for p in q.data.polygons) > 0: q.data.flip_normals()
    return o + [q]
SEC = list(np.sin(np.linspace(0, 1, 23) * math.pi / 2 * .93) / math.sin(math.pi / 2 * .93)); SEC[0] = 0.; SEC[-1] = 1.
W = PLANE['wing']; YK = 10.4; YR = 28.6; ROOT = -1.22
def wle(y): y = np.asarray(y, 'f8'); r = np.clip(y - YR, 0, 9); g = np.clip(6.2 - y, 0, 9); return W['rootLeadX'] - .655 * (y - 3) - .235 * r ** 1.75 + .05 * g ** 2
def wte(y): y = np.asarray(y, 'f8'); t = y - YK; s = .7; k = np.where(t < -s, 0, np.where(t > s, t, (t + s) ** 2 / (4 * s))); r = np.clip(y - YR, 0, 9); return W['rootTrailX'] - .355 * k - .10 * r ** 1.6
def wz(y): y = np.asarray(y, 'f8'); q = np.clip(y - 3, -1, 40); return ROOT + .0945 * q + .00125 * q ** 2 + .075 * np.clip(y - 28, 0, 9) ** 1.9
WING = Foil(wle, lambda y: wle(y) - wte(y), lambda y: np.interp(y, [2, 10.4, 28, 32], [.118, .108, .092, .085]), wz, .013, lambda y: np.radians(np.interp(y, [2, 10, 32], [2.2, 1.0, -1.2])), W['span'])
def wing_regions(f):
    U, L = [], []; g = .034; s = .013
    ln = lambda T, a, b, w, m, n=14: T.append(([f.line(a, b, w, n)], m)); ar = lambda T, y0, y1, c0, c1, m: T.append(([f.area(y0, y1, c0, c1)], m))
    ar(U, 3, 30.2, .14, .60, W2)                                              # wing box a touch darker
    for y in (5.2, 7.6, 12.8, 15.4, 18, 20.6, 23.2, 25.8): ln(U, (y, .14), (y, .60), s, WSOFT); ln(L, (y, .14), (y, .66), s, WSOFT)
    for c in (.27, .43): ln(U, (3, c), (29.6, c), s, WSOFT, 40); ln(L, (3, c), (29.6, c), s, WSOFT, 40)
    FL = [(3.4, 9.9, .80), (10.5, 21.2, .775)]; AI = [(21.6, 24.6, .765), (24.7, 28.2, .765)]
    for y0, y1, c in FL + AI:
        ar(U, y0, y1, c, 1, W3); ln(U, (y0, c), (y1, c), g * 1.25, WGAP, 20); ln(U, (y0, c), (y0, 1), g, WGAP, 4); ln(U, (y1, c), (y1, 1), g, WGAP, 4); c -= .06; ar(L, y0, y1, c, 1, W2); ln(L, (y0, c), (y1, c), g * 1.2, WGAP, 20); ln(L, (y0, c), (y0, 1), g, WGAP, 4); ln(L, (y1, c), (y1, 1), g, WGAP, 4)
    SP = [(4.1, 6.7, .665, .80), (6.75, 9.3, .665, .80)] + [(10.9 + 2.05 * i, 12.9 + 2.05 * i, .635, .775) for i in range(5)]
    for i, (y0, y1, a, b) in enumerate(SP):
        ar(U, y0, y1, a, b, W1 if i % 2 else W3); ln(U, (y0, a), (y1, a), g * .7, WGAP, 6); ln(U, (y0, a), (y0, b), g * .6, WGAP, 4); ln(U, (y1, a), (y1, b), g * .6, WGAP, 4)
    SL = [(4.3, 8.4), (10.9, 14.9), (14.95, 19.2), (19.25, 23.6), (23.65, 28.2)]; sc = lambda y: float(np.interp(y, [3, 10, 28], [.085, .115, .17]))
    for y0, y1 in SL:
        for T in (U, L):
            ys = np.linspace(y0, y1, 9); c = [(y, sc(y) * (1 if T is U else .55)) for y in ys]; T.append(([f.uv(np.r_[f.cy(c), f.cy([(y, 0) for y in ys[::-1]])])], W3)); T.append(([f.uv(strip(f.cy(c), g * .8))], WGAP))
            for y in (y0, y1): ln(T, (y, .0), (y, c[0 if y == y0 else -1][1]), g * .6, WGAP, 6)
    for T in (U, L):                                                          # bare metal leading edge
        ys = np.linspace(2, 30.6, 40); T.append(([f.uv(np.r_[f.cy([(y, .012) for y in ys]), f.cy([(y, 0) for y in ys[::-1]])])], METAL))
    wk = f.cy([(4.4, .60), (4.4, .22), (17.2, .22), (17.2, .60)]); U.append(([f.uv(strip(np.concatenate([seg(a, b, 12)[:-1] for a, b in zip(wk, wk[1:])] + [wk[-1:]]), .045))], WU))
    for y in np.arange(4.5, 27, 1.25):                                        # tank covers underneath
        c = f.cy([(y, .37)])[0]; r = float(np.interp(y, [4, 27], [.24, .15])); lp = lambda k: f.uv(A([(c[0] + k * .7 * r * math.cos(t), c[1] + k * 1.25 * r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)])); L.append(([lp(1.0), lp(.93)], WSOFT))
    for T in (U, L): T.append(([f.area(30.05, 32.2, 0, 1, 12)], GREEN)); T.append(([f.area(29.92, 30.0, 0, 1, 4)], GOLD))
    return U, L
def canoe(y, L, w, h, sd, f, m):
    """flap track fairing under the trailing edge"""
    te = float(wte(y)); x0 = te + L * .70; rs = []
    for t in np.linspace(0, 1, 22):
        x = x0 - L * t; k = (math.sin(math.pi * min(1, max(0, t)) ** .82) ** .62) if 0 < t < 1 else 0; k = max(k, .012); c = min(1, max(0, (float(wle(y)) - x) / float(f.ch(y)))); zz = float(f.raw(y, math.sqrt(c), -1)[1]); 
        if x < te: zz = float(f.raw(y, 1., -1)[1]) + (x - te) * .10
        rs.append([(x, sd * (y + (x0 - x) * .06) + w * k * math.cos(a), zz - h * .42 * k + h * k * math.sin(a) * (.6 if math.sin(a) > 0 else 1)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)])
    return loft(rs, m, name='canoe')
def wing():
    o = []; f = WING; U, L = wing_regions(f); ys = sorted(set(np.round(np.r_[2.0, 2.5, 2.8, 3.0, 3.3, np.linspace(3.8, 28, 34), YK - .7, YK, YK + .7, np.linspace(28.6, 31.6, 14), 31.78, 31.86, 31.92, 31.96, 31.985, 32.], 4)))
    for sd in (-1, 1):
        o += foil_mesh(f, ys, SEC, (U, L), (W1, WU), lambda x, z, y, sd=sd: np.c_[x, sd * y, z], (0, 0, 1), 'wing')
        for y, l, w, h in ((6.6, 4.3, .27, .50), (13.2, 4.0, .24, .44), (17.0, 3.6, .21, .38), (20.8, 3.2, .18, .33), (24.9, 2.0, .12, .2)): o.append(canoe(y, l, w, h, sd, f, W2))
        y = 31.2; xl = float(wle(y)); rs = []
        for t in np.linspace(0, 1, 9): yy = 30.7 + 1.0 * t; k = max(.05, math.sin(math.pi * t) ** .5); x = float(wle(yy)); z = float(f.raw(yy, 0., 1)[1]); rs.append([(x - .06 + .085 * k * math.cos(a), sd * yy, z + .05 * k * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)])
        o.append(loft(rs, GRN if sd < 0 else RED, name='nav')); x, z = [float(k) for k in f.raw(31.0, 1., 1)]; o.append(tube([(x + .1, sd * 31.0, z), (x - .06, sd * 31.0, z)], .03, LAMP, 10))
        for y in (23, 24.5, 26, 27.5, 29): x, z = [float(k) for k in f.raw(y, 1., 1)]; o.append(tube([(x + .02, sd * y, z), (x - .16, sd * y, z + .01)], .005, DARK, 4))   # static wicks
    return o
# ---------------------------------------------------------------- tail
def tail():
    o = []; H = Foil(lambda y: np.minimum(-29.15, -28.75 - .775 * (y - 1)), lambda y: np.interp(y, [0, 1, 10.7], [6.2, 6.2, 2.05]) - .10 * np.clip(y - 9.9, 0, 9) ** 2, lambda y: np.interp(y, [0, 11], [.10, .085]), lambda y: 1.55 + .095 * y, 0, end=10.9)
    def reg(f, e0, e1, c, w=.032):
        r = [([f.area(e0, e1, c, 1)], GREEN2), ([f.line((e0, c), (e1, c), w, 20)], GLINE), ([f.line((e0, c), (e0, 1), w * .8, 4)], GLINE), ([f.line((e1, c), (e1, 1), w * .8, 4)], GLINE), ([f.line((e0, .30), (e1, .30), .012, 20)], GLINE)]; ys = np.linspace(e0 - .6, f.end - .45, 30); r.append(([f.uv(np.r_[f.cy([(y, .016) for y in ys]), f.cy([(y, 0) for y in ys[::-1]])])], METAL)); return r
    ys = sorted(set(np.round(np.r_[.2, np.linspace(.8, 10.3, 20), 10.5, 10.68, 10.76, 10.82, 10.86, 10.885, 10.9], 4))); r = reg(H, 2.3, 9.9, .70)
    for y in (4.2, 6.1, 8.0): r.append(([H.line((y, .02), (y, .70), .012, 8)], GLINE))
    for sd in (-1, 1): o += foil_mesh(H, ys, SEC, (r, r), (GREEN, GREEN), lambda x, z, y, sd=sd: np.c_[x, sd * y, z], (0, 0, 1), 'stab', GLINE)
    # fin: y runs up from Z = 2
    B = 2.0; T = 11.1; V = Foil(lambda y: np.minimum(-29.12, -29.75 - .80 * (y - 1.4) + .34 * np.clip(3.1 - y, 0, 3) ** 2 * np.clip((y + 2) / 3, 0, 1) * .55), lambda y: V.le(y) - (-36.45 - .335 * (y - 1.4)) - .16 * np.clip(y - (T - .9), 0, 9) ** 2, lambda y: np.interp(y, [0, T], [.105, .09]), lambda y: 0 * y, 0, end=T)
    r = reg(V, 1.75, 10.3, .69, .036)
    for y in (3.6, 5.0, 7.7, 9.1): r.append(([V.line((y, .02), (y, .69), .012, 8)], GLINE))
    cy_, cx = 5.85, float(V.le(5.85) - .42 * V.ch(5.85)); circ = lambda q: V.uv(A([(cy_ + q * math.sin(t), cx + q * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)]))
    r += [([circ(1.56), circ(1.45)], GOLD), ([circ(1.37), circ(1.345)], GOLD)]
    sun = [(cy_ + .06 + .74 * math.sin(t), cx + .74 * math.cos(t)) for t in np.linspace(0, math.pi, 40)]; r.append(([V.uv(dens(sun, 2))], GOLD))   # rising sun over three fine lines
    for dy, hw in ((-.10, 1.12), (-.36, .92), (-.62, .66)): r.append(([V.uv(dens([(cy_ + dy - .035, cx - hw), (cy_ + dy + .035, cx - hw), (cy_ + dy + .035, cx + hw), (cy_ + dy - .035, cx + hw)], 6))], GOLD))
    ys = np.linspace(9.55, 9.62, 2); r += [([V.area(9.75, 9.82, 0, 1, 3)], GOLD)]
    ys = sorted(set(np.round(np.r_[.3, .7, 1.1, 1.35, 1.6, np.linspace(1.9, 10.5, 26), 10.7, 10.88, 10.96, 11.02, 11.06, 11.085, T], 4))); o += foil_mesh(V, ys, SEC, (r, r), (GREEN, GREEN), lambda x, z, y: np.c_[x, z, B + y], (0, 1, 0), 'fin', GLINE)
    x, z = [float(k) for k in V.raw(10.4, 1., 1)]; o.append(revolve([(.07, 0), (.065, .04), (.04, .08), (.01, .10)], (float(V.le(10.95)) - 1.0, 0, B + T - .02), LAMP, 12)); return o

# ---------------------------------------------------------------- engine (own origin, nose +X)
E = PLANE['engine']; EZ = -2.42
def spline(p, n):
    p = A(p, 'f8'); q = np.r_[[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]; o = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False): o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return A(o + [p[-1]])
def turn(prof, m, n=96, name='turn', regions=(), ys=None, shape=None, flip=False, smooth=True):
    """revolve (x, r) profile around X as a patch, so rings of paint can be cut in. v = angle*1.6"""
    p = A(prof, 'f8'); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    def P(u, v): a = np.asarray(v) / 1.6; x = np.interp(u, L, p[:, 0]); r = np.interp(u, L, p[:, 1]); X = np.c_[x, r * np.sin(a), r * np.cos(a)]; return shape(X, a, u / L[-1]) if shape else X
    # smooth normals from the spline itself, not from its straight pieces
    vs = list(np.linspace(0, 2 * math.pi * 1.6, n + 1)); V = [(u, v) for v in vs for u in L]; us = L; g = np.gradient(p, L, axis=0) if len(p) > 2 else np.tile(p[1] - p[0], (2, 1)); o = patch(list(us), vs, list(regions), m, P, lambda X: np.c_[0 * X[:, 0], X[:, 1], X[:, 2]] * (-1 if flip else 1), True, name=name)
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); nx = []
    if smooth:
        cen = A([(0, 0, 0)]); uu = np.interp(-co[:, 0], -p[:, 0], L) if (np.diff(p[:, 0]) < 0).all() else None
        if uu is not None:
            tx = np.interp(uu, L, g[:, 0]); tr = np.interp(uu, L, g[:, 1]); a = np.arctan2(co[:, 1], co[:, 2]); s = -1 if flip else 1; nn = np.c_[tr, -tx * np.sin(a), -tx * np.cos(a)] * s; nn /= np.linalg.norm(nn, axis=1)[:, None]
            me.normals_split_custom_set_from_vertices(nn.tolist())
    return o
def engine():
    o = []; band = lambda p, xa, xb: None
    def oval(X, a, t): d = np.cos(a); X = X.copy(); X[:, 2] = np.where(d < 0, X[:, 2] * .965, X[:, 2]); X[:, 2] -= .045 * np.clip((X[:, 0] - .8) / 2.4, 0, 1) ** 2; return X
    outer = spline([(3.2, 1.455), (3.185, 1.505), (3.13, 1.55), (3.0, 1.598), (2.7, 1.655), (2.2, 1.708), (1.5, 1.745), (.7, 1.75), (-.1, 1.715), (-.9, 1.62), (-1.5, 1.505), (-1.95, 1.395)], 4); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(outer, axis=0), axis=1))]; at = lambda x: float(np.interp(-x, -outer[:, 0], L)); full = 2 * math.pi * 1.6
    def hoop(x0, x1, m): return ([A([(at(x0), -1), (at(x0), full + 1), (at(x1), full + 1), (at(x1), -1)])], m)
    def longi(deg, x0, x1, m, w=.014): v = rad(deg) * 1.6; return ([A([(at(x0), v - w), (at(x1), v - w), (at(x1), v + w), (at(x0), v + w)])], m)
    def chev(X, a, t): X = oval(X, a, t); k = np.clip((t - .90) / .10, 0, 1) ** 1.5; tri = .5 + .5 * np.cos(a * 18); X[:, 0] -= k * .12 * (1 - tri); return X
    reg = [hoop(3.21, 2.80, METAL), hoop(2.80, 2.783, GLINE), hoop(2.70, 2.655, GOLD), hoop(1.42, 1.40, GLINE), hoop(-.02, -.045, GLINE), hoop(-1.52, -1.54, GLINE), hoop(-1.80, -2.1, METAL2)] + [longi(d, 1.40, -1.52, GLINE) for d in (180, 26, 334)] + [longi(d, 2.78, 1.42, GLINE, .010) for d in (90, 270)]
    for d in (118, 242): v = rad(d) * 1.6; r = rrect(at(1.1), at(.35), v - .28, v + .28, .06); q = rrect(at(1.1) + .016, at(.35) - .016, v - .264, v + .264, .05); reg.append(([r, q], GLINE))
    o.append(turn(outer, GREEN, 144, 'nacelle', reg, shape=chev))
    inn = spline([(3.2, 1.455), (3.185, 1.41), (3.12, 1.375), (2.95, 1.345), (2.6, 1.335), (2.2, 1.365), (1.75, 1.40), (1.2, 1.40)], 3); Li = np.r_[0, np.cumsum(np.linalg.norm(np.diff(inn, axis=0), axis=1))]; ai = lambda x: float(np.interp(-x, -inn[:, 0], Li))
    ho = lambda a, b, m: ([A([(ai(a), -1), (ai(a), full + 1), (ai(b), full + 1), (ai(b), -1)])], m)
    o.append(turn(inn, LINER, 96, 'inlet', [ho(3.21, 2.9, METAL), ho(2.9, 2.885, SEAL), ho(2.12, 2.10, SEAL), ho(2.02, 1.1, METAL2)], shape=oval, flip=True))
    # fan: wide swept blades
    V, Fc = [], []; NB = 22; nr, nc = 11, 5
    for b in range(NB):
        a0 = 2 * math.pi * b / NB; k = len(V)
        for sg in (1, -1):
            for i in range(nr):
                t = i / (nr - 1); r = .36 + 1.025 * t; ch = .40 + .20 * math.sin(math.pi * min(1, t * .9)) - .06 * t; st = rad(28 + 36 * t); sw = .10 * math.sin(math.pi * t) - .16 * max(0, t - .7) ; lean = .10 * math.sin(math.pi * t * .9)
                for j in range(nc):
                    c = j / (nc - 1) - .5; cam = .055 * (1 - 4 * c * c); th = .018 * (1 - t * .6) * (1 - 4 * c * c) * sg; x = 1.80 + sw - c * ch * math.cos(st) + (cam + th) * math.sin(st); q = c * ch * math.sin(st) + (cam + th) * math.cos(st); a = a0 + q / max(r, .42) + lean; V.append((x, r * math.sin(a), r * math.cos(a)))
        for sg in (0, 1):
            for i in range(nr - 1):
                for j in range(nc - 1): p = k + sg * nr * nc + i * nc + j; q = (p, p + 1, p + nc + 1, p + nc); Fc.append(q if sg else q[::-1])
    fan = mesh(V, Fc, BLADE, True, 'fan'); s = sum(p.normal.x * (1 if (i // ((nr - 1) * (nc - 1))) % 2 == 0 else -1) for i, p in enumerate(fan.data.polygons)); fan.data.flip_normals() if s < 0 else None; o.append(fan)
    o.append(mesh([(1.32, 1.40 * math.sin(a), 1.40 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], [tuple(range(48))[::-1]], DARK, False, 'back')); fx = o[-1].data
    if fx.polygons[0].normal.x < 0: fx.flip_normals()
    sp = spline([(2.62, .004), (2.60, .06), (2.50, .15), (2.32, .26), (2.10, .345), (1.88, .385), (1.55, .39)], 4); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]; t = np.linspace(0, 1, 60); uu = .05 + .42 * t; vv = 1.6 * (.25 + t * 5.6)
    wd = .012 + .05 * np.sin(math.pi * t) ** .7; o.append(turn(sp, SEAL, 64, 'spinner', [([np.r_[np.c_[uu - wd / 1.4, vv], np.c_[uu + wd / 1.4, vv][::-1]]], WHITE)]))
    # rear: bypass duct, core cowl, hot nozzle, plug
    o.append(turn(spline([(-1.93, 1.385), (-1.5, 1.46), (-.8, 1.48), (-.4, 1.48)][::-1], 3), LINER, 72, 'duct', shape=lambda X, a, t: oval(X, a, t), flip=True))
    o.append(turn(spline([(-.4, 1.02), (-1.2, 1.03), (-1.9, .95), (-2.5, .80), (-2.95, .665)], 5), METAL2, 72, 'core', [])); o.append(turn([(-.4, 1.48), (-.42, 1.02)], DARK, 48, 'ductback'))
    if sum(p.normal.x for p in o[-1].data.polygons) > 0: o[-1].data.flip_normals()
    o.append(turn([(-2.55, .64), (-2.95, .655)], DARK, 48, 'hotin', flip=True)); o.append(turn(spline([(-2.5, .52), (-2.9, .47), (-3.2, .33), (-3.45, .16), (-3.55, .02)], 5), HOT, 48, 'plug')); o.append(turn([(-2.56, .64), (-2.58, .5)], DARK, 48, 'hotback'))
    if sum(p.normal.x for p in o[-1].data.polygons) > 0: o[-1].data.flip_normals()
    # pylon: follows the real wing underside
    rs = []; yb = E['z']
    def wingz(x, sg): c = (float(wle(yb)) - x) / float(WING.ch(yb)); return float(WING.raw(yb, math.sqrt(min(1, max(0, c))), sg)[1]) - EZ
    lead = float(wle(yb)) - E['x']
    for x in np.r_[np.linspace(1.05, lead + .05, 16), np.linspace(lead - .15, lead - 4.4, 12)]:
        t = (1.05 - x) / (1.05 - (lead - 4.4)); w = .235 * min(1, (t * 3.2) ** .55 + .02) * (1 - max(0, (t - .55) / .45) ** 1.6 * .93); top0 = 1.70 + (wingz(lead, 1) + .06 - 1.70) * sst((1.05 - x) / (1.05 - lead)); hi = top0 if x > lead else wingz(E['x'] + x, -1) + min(.12, (lead - x) * .4 + .03); lo = 1.2 if x > -1.5 else 1.2 - .45 * sst((-1.5 - x) / 1.4) + (max(0, (-3.2 - x)) / 3.6) ** 1.2 * (hi - .9); lo = min(lo, hi - .02)
        rs.append([(x, w * math.copysign(abs(math.cos(a)) ** .55, math.cos(a)), (hi + lo) / 2 + (hi - lo) / 2 * math.copysign(abs(math.sin(a)) ** .7, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)])
    o.append(loft(rs, GREEN, name='pylon'))
    for sd in (-1, 1):                                                        # chines
        a = rad(48) * sd; d = Vector((0, math.sin(a), math.cos(a))); n = Vector((0, math.cos(a), -math.sin(a))); pts = [(1.55, 1.70), (.9, 1.95), (.35, 1.99), (.3, 1.70)]; v = [tuple(Vector((x, 0, 0)) + d * r + n * k) for k in (.010, -.010) for x, r in pts]; o.append(fix(mesh(v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], GREEN, False, 'chine')))
    return o

# ---------------------------------------------------------------- build, light, export, look
def soften(o):
    """one occlusion value per vertex and normal (less noise, far fewer split vertices)"""
    me = o.data; n = len(me.loops); a = me.color_attributes['ao']; b = np.empty(n * 4, 'f4'); a.data.foreach_get('color', b); b = b.reshape(-1, 4); v = np.empty(n, 'i4'); me.loops.foreach_get('vertex_index', v); s = np.bincount(v, b[:, 0], len(me.vertices)) / np.maximum(np.bincount(v, minlength=len(me.vertices)), 1)
    e = np.empty(len(me.edges) * 2, 'i4'); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); q = np.bincount(e[:, 0], s[e[:, 1]], len(s)) + np.bincount(e[:, 1], s[e[:, 0]], len(s)); d = np.bincount(e.ravel(), minlength=len(s)); s = np.where(d > 0, .6 * s + .4 * q / np.maximum(d, 1), s); lo = .38 if 'engine' in o.name else .12; s = lo + (1 - lo) * np.round(np.clip(s * 1.03, 0, 1) * 64) / 64;   # floor: light still bounces into hidden places
    b[:, :3] = s[v][:, None]; a.data.foreach_set('color', b.ravel()); print('AO', o.name, 'mean', round(float(s.mean()), 3))
PLACE = [[E['x'], EZ, E['z']], [E['x'], EZ, -E['z']]]
t0 = time.time(); OB = {}
import traceback
for n in ALL:
    try: OB[n] = join(globals()[n](), 'ext_' + n)
    except Exception:
        traceback.print_exc(); print('FAILED', n, flush=True); sys.stderr.flush(); WANT = [w for w in WANT if w != n]; [bpy.data.objects.remove(o) for o in list(bpy.context.scene.collection.objects) if not o.name.startswith('ext_')]; OB[n] = mesh([(0, 0, 0), (0, 0, .001), (0, .001, 0)], [(0, 1, 2)], WHITE, name='ext_' + n)
    me = OB[n].data; me.calc_loop_triangles(); print('BUILT', n, len(me.loop_triangles), 'tris', round(time.time() - t0, 1), 's', flush=True)
engs = [OB['engine']]; OB['engine'].location = (E['x'], -E['z'], EZ); e2 = bpy.data.objects.new('eng2', OB['engine'].data); e2.location = (E['x'], E['z'], EZ); bpy.context.scene.collection.objects.link(e2)
OB['roof'].hide_render = True
if '--noao' not in ARG:
    for n in WANT:
        OB['roof'].hide_render = n != 'roof'; vertex_ao(OB[n], 48); soften(OB[n]); print('AO', n, round(time.time() - t0, 1), flush=True)
if '--noexport' not in ARG:
    for n in WANT: export(OB[n], 'ext_' + n, dict(place=PLACE, placeNote='web axes x,y,z of the engine origin, right then left; same mesh, no rotation or mirror') if n == 'engine' else None)
OB['roof'].hide_render = 'roof' not in ARG
if VIEWS:
    s = bpy.context.scene; bg = s.world.node_tree.nodes['Background']; nt = s.world.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0]); c = cr.color_ramp; c.elements[0].color = (.22, .20, .20, 1); c.elements[0].position = .3; c.elements[1].color = (.10, .24, .55, 1); c.elements[1].position = .95; k = c.elements.new(.495); k.color = (.62, .50, .40, 1); k = c.elements.new(.52); k.color = (.75, .80, .88, 1); bg.inputs[1].default_value = 1.0
    l = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); l.data.energy = 3.2; l.data.color = (1, .9, .76); l.data.angle = .02; l.rotation_euler = (rad(48), rad(-14), rad(60)); s.collection.objects.link(l)
    fl = mesh([(CR, -2.75, 0), (CF, -2.75, 0), (CF, 2.75, 0), (CR, 2.75, 0)], [(0, 1, 2, 3)], M('floor', '#5F7388'), False)
    if 'eye' in VIEWS: fl.location.z = 0
    CAM = dict(top=((0, 0, 95), (0, .001, 0), 46), full=((-2, 0, 125), (-2, .001, 0), 46), front=((62, -34, 15), (6, -2, 0), 38), nose=((45, -11, 4.5), (32.5, 0, .9), 50), ntop=((31, -4, 14), (31, 0, 1), 32), engine=((17.5, -15.5, -.4), (9.6, -9.6, -2.2), 40), engrear=((1, -17, -1.2), (8, -9.6, -2.2), 38), eye=((-12.6, -2.42, 1.18), (-9.2, -6.5, 1.12), 24), out=((-13, -3.6, 1.6), (2, -16, .2), 24), wtop=((-2, -17, 24), (-2, -16.9, 0), 30), rear=((-62, -26, 14), (-24, 0, 3.5), 40), tail=((-50, -24, 9), (-33, 0, 6), 38), side=((2, -80, 2), (0, 0, 2.5), 38), win=((-12, -6.5, 1.6), (-13.2, -2.8, 1.1), 30), belly=((26, -26, -14), (2, 0, -1), 32), rimv=((26.5, -1.2, 4.2), (30.6, -2.6, 1.7), 26))
    for v in VIEWS: preview('ext_' + v, *CAM[v][:2], lens=CAM[v][2], samples=12); print('VIEW', v, round(time.time() - t0, 1), flush=True)

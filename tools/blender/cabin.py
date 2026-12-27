import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
A = sys.argv[sys.argv.index('--') + 1:]; WHAT = A[0]; QUICK = 'quick' in A
CY, RI, WP, WZ = PLANE['fuselage']['centreY'], 2.80, PLANE['windowPitch'], PLANE['windowY']
s = reset(); random.seed(3)
BIZ = ('biz' in WHAT) # suites use the warm cabin
BIZ = ('biz' in WHAT) or 'suite' in WHAT
def P(x, a, z): return (x, -a, z)                      # a = distance to the right of the centre line
def W(x, z, d=0.):                                     # point on the side wall, d metres into the wall
    q = math.asin((z - CY) / RI); return P(x, (RI + d) * math.cos(q), CY + (RI + d) * math.sin(q))
# ---------------------------------------------------------------- materials
WALL = M('wall', '#ece2cd' if BIZ else '#e9ebec', 'plastic', .46); BEZEL = M('bezel', '#f1e9d8' if BIZ else '#eff0f1', 'plastic', .32); SEAL = M('seal', '#96989a', 'none', .6); TUN = M('tunnel', '#aeb4ba', 'plastic', .6)
CEIL = M('ceil', '#d9cfbd' if BIZ else '#dfe1e3', 'plastic', .5); BIN = M('bin', '#e2d8c5' if BIZ else '#e8eaeb', 'plastic', .3); GAP = M('gap', '#1d1b1a', 'none', .8)
JNT = M('joint', '#8d8372' if BIZ else '#9a9fa4', 'none', .8)
STRIP = M('strip', '#ffe8c8' if BIZ else '#eef4ff', 'none', .5, 0, 1.); STEEL = M('steel', '#c9ccd0', 'brushed', .3, 1.); KNOB = M('knob', '#f3f1ec', 'plastic', .3); LENS = M('lens', '#fff3dc', 'none', .3, 0, .8)
CARPET = M('carpet', '#62564d' if BIZ else '#6d84a3', 'carpet', .95)
def orient(o, ref):
    """make face 0..n look at the point ref (cabin side)"""
    me = o.data; v = sum((p.normal.dot(Vector(ref) - p.center) * p.area for p in me.polygons)); 
    if v < 0: me.flip_normals()
    return o
def rings_mesh(R, mats, name, closed=True, ref=None):
    k = len(R[0]); v = [p for r in R for p in r]; e = k if closed else k - 1; me = bpy.data.meshes.new(name)
    f = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(R) - 1) for i in range(e)]
    me.from_pydata(v, [], f); u = list(dict.fromkeys(mats)); [me.materials.append(m) for m in u]
    for j in range(len(R) - 1):
        for i in range(e): p = me.polygons[j * e + i]; p.material_index = u.index(mats[j]); p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if ref: orient(o, ref)
    return o
# ---------------------------------------------------------------- side wall bay, one window long
CUT = PLANE['cut']; H = WP / 2 - .002; ZL, ZM, ZT = .62, 1.535, 1.93
def wall_bay():
    keep = []; roof = []; k = 48; IN = (0, 0, WZ)
    def loop(w, h, d, n=3.7): return [W(x, WZ + z, d) for x, z in superellipse(w, h, n, k)]
    rect = []
    for x, z in superellipse(1, 1, 3.7, k):
        t = max(abs(x) / H, abs(z) / ((ZM - ZL) / 2)) ; m = (ZL + ZM) / 2
        q = max(abs(x), abs(z)); xx, zz = x / q * H, z / q * (ZM - ZL) / 2; rect.append((xx, m + zz))
    mid = [(a * .45 + b[0] * .55, (WZ + c) * .45 + b[1] * .55) for (a, c), b in zip(superellipse(.232, .345, 3.7, k), rect)]
    R = [[W(x, z) for x, z in rect], [W(x, z) for x, z in mid], loop(.232, .345, 0), loop(.226, .338, -.006), loop(.215, .326, -.0085), loop(.200, .309, -.007), loop(.192, .300, 0), loop(.188, .295, .012), loop(.176, .276, .060), loop(.169, .266, .082), loop(.167, .264, .086), loop(.160, .256, .088), loop(.158, .254, .094), loop(.156, .250, .100), loop(.156, .250, .175)]
    keep.append(rings_mesh(R, [WALL, WALL, WALL, BEZEL, BEZEL, BEZEL, BEZEL, BEZEL, BEZEL, SEAL, SEAL, BEZEL, SEAL, TUN], 'win', True, IN))
    # blind housing with its finger grip, set in the top of the reveal
    b = box((.30, .05, .034), W(0, WZ + .262, .052), BEZEL, .008, (-.25, 0, 0), 3); g = soft((.15, .022, .017), W(0, WZ + .258, .022), BEZEL, (-.25, 0, 0), .008, 6, 0); keep += [b, g]
    # hood above the window: an arched shallow pocket
    n = 26; aw, z0, z1 = .243, 1.56, 1.885; arch = []; rr = .13
    pts = [(-aw, z0)] + [(-aw, z0 + (z1 - rr - z0) * i / 5) for i in range(1, 6)] + [(-aw + rr - rr * math.cos(t), z1 - rr + rr * math.sin(t)) for t in [math.pi / 2 * i / 7 for i in range(1, 8)]]; pts += [(-x, z) for x, z in pts[::-1]]
    def outer(x, z):
        u = (z - z0) / (z1 - z0); return (math.copysign(H, x), ZM + (ZT - ZM) * u) if abs(x) > aw - rr * .5 and u < .93 else (x / (aw - rr) * H if abs(x) <= aw - rr else math.copysign(H, x), ZT)
    ou = [outer(x, z) for x, z in pts]; dep = lambda z: .024 * min(1, max(0, (z - z0) / .16)); ins = lambda x, z, e: (x * (1 - e / aw), z - e * max(0, (z - z0) / (z1 - z0)))
    Q = [[W(x, z) for x, z in ou], [W(x, z) for x, z in pts], [W(*ins(x, z, .004), dep(z) * .25) for x, z in pts], [W(*ins(x, z, .013), dep(z) * .92) for x, z in pts], [W(*ins(x, z, .02), dep(z)) for x, z in pts]]
    o = rings_mesh(Q, [WALL] * 4, 'hood', False, IN); keep.append(o)
    q = [ins(x, z, .02) for x, z in pts]; m = len(q) // 2; cols = 6; G = [[W(q[i][0] + (q[-1 - i][0] - q[i][0]) * c / cols, q[i][1], dep(q[i][1])) for c in range(cols + 1)] for i in range(m)]; keep.append(rings_mesh(G, [WALL] * (m - 1), 'hoodin', False, IN))
    keep.append(rings_mesh([[W(x, z) for x in (-H, -aw, 0, aw, H)] for z in (ZM, z0)], [WALL], 'lintel', False, IN))
    # lower panel, kick rail with air grille, panel joints
    zs = [.155, .3, .46, ZL]; keep.append(rings_mesh([[W(x, z) for x in (-H, -.16, 0, .16, H)] for z in zs], [WALL] * 3, 'low', False, IN))
    keep.append(rings_mesh([[W(x, z, d) for x in (-WP / 2, WP / 2)] for z, d in ((.155, 0), (.152, -.012), (.13, -.018), (.03, -.018), (.0, -.018))], [STEEL, WALL, WALL, WALL], 'kick', False, IN))
    for i in range(5): keep.append(box((WP * .9, .004, .006), W(0, .05 + i * .016, -.0185), GAP, 0))
    for z0_, z1_ in ((.155, ZL), (ZL, ZM), (ZM, ZT)):
        for sx in (-1, 1): keep.append(rings_mesh([[W(sx * H, z0_ + (z1_ - z0_) * i / 6, .0), W(sx * WP / 2, z0_ + (z1_ - z0_) * i / 6, .003)] for i in range(7)], [JNT] * 6, 'joint', False, IN))
    return keep
def floor_bay(x0=-WP / 2, x1=WP / 2): return [orient(mesh([P(x, a, 0) for x in (x0, x1) for a in (0, .74, 1.0, 1.25, 2.0, 2.78)], [(i, i + 1, i + 7, i + 6) for i in range(5)], CARPET, False), (0, -1, 2))]
# ---------------------------------------------------------------- roof module, two windows long: air panel, bins, light coves, aisle ceiling
def roof_bay():
    L = WP; out = []; IN = (0, -1.2, 1.2)
    def strip(pts, m, x0=-L, x1=L, smooth=True, nx=2):
        o = rings_mesh([[P(x0 + (x1 - x0) * i / nx, a, z) for i in range(nx + 1)] for a, z in pts], [m] * (len(pts) - 1), 'st', False, IN); return sharp(o, 35) if not smooth else o
    def arc(p, q, bulge, n=9):
        o = []; dx, dz = q[0] - p[0], q[1] - p[1]; l = math.hypot(dx, dz)
        for i in range(n + 1): t = i / n; b = bulge * 4 * t * (1 - t); o.append((p[0] + dx * t + dz / l * b, p[1] + dz * t - dx / l * b))
        return o
    wt = W(0, ZT); wa = -wt[1]
    out.append(strip([(wa, ZT), (wa - .012, ZT + .02), (wa - .03, ZT + .02)], JNT))
    # passenger service panel (faces down)
    a0, a1 = wa - .03, 1.80; psu = lambda a: ZT + .012 - .035 * (a0 - a) / (a0 - a1); out.append(strip([(a0, ZT + .02), (a0, psu(a0)), (a0 - .006, psu(a0) - .004), (a1 + .006, psu(a1) - .004), (a1, psu(a1))], BIN))
    for i, x in enumerate((-.42, .22)):
        a = 2.08; z = psu(a) - .005; out.append(box((.30, .15, .006), P(x, a, z), BIN, .003)); 
        for j in range(3): out.append(revolve([(.024, 0), (.024, -.006), (.017, -.012), (.013, -.028), (.006, -.03)], P(x - .09 + .09 * j, a - .03, z - .002), KNOB, 18, name='knob')); out.append(revolve([(.012, 0), (.012, -.004), (.002, -.005)], P(x - .09 + .09 * j, a + .035, z - .002), LENS, 14))
    for x in (-L + .012, L - .012): out.append(box((.004, .44, .002), P(x, 2.04, psu(2.04) - .0045), GAP, 0))
    out.append(strip([(a1, psu(a1)), (a1 - .002, ZT + .05), (a1 - .05, ZT + .05), (a1 - .055, ZT + .004)], STRIP))
    # bin doors: outer row and centre row, split into two doors per module
    def door(lo, hi, bulge, sgn):
        prof = arc(lo, hi, bulge * sgn); e = .004; o = []
        for x0, x1 in ((-L + e, -e), (e, L - e)): o.append(strip(prof, BIN, x0, x1, True, 1))
        o.append(strip([(p[0] + .006 * sgn, p[1] + .004) for p in prof], GAP)); lx, lz = prof[1]
        for x in (-L / 2, L / 2): o.append(box((.11, .018, .032), P(x, lx - .004 * sgn, lz + .006), GAP, .006)); o.append(box((.085, .012, .014), P(x, lx - .012 * sgn, lz), STEEL, .004, (.5 * sgn, 0, 0)))
        return o
    out += door((1.742, ZT + .002), (1.40, 2.33), .085, 1)
    out.append(strip([(1.40, 2.33), (1.402, 2.36), (1.47, 2.375), (1.48, 2.42), (1.44, 2.452)], STRIP)); 
    out.append(strip([(1.44, 2.452)] + arc((1.40, 2.462), (1.02, 2.462), .02, 6) + [(.98, 2.452)], CEIL)); out.append(box((.004, .40, .003), P(L - .004, 1.21, 2.476), GAP, 0))
    out.append(strip([(.98, 2.452), (.92, 2.42), (.93, 2.375), (.985, 2.36), (.985, 2.33)], STRIP))
    out += door((.655, ZT + .0), (.985, 2.33), .085, -1)
    out.append(strip([(.655, ZT), (.645, ZT + .05), (.60, ZT + .05), (.598, ZT)], STRIP)); out.append(strip([(.598, ZT), (.592, ZT - .008), (.0, ZT - .008)], BIN))
    for x in (-.42, .22):
        for j in range(3): out.append(revolve([(.024, 0), (.024, -.006), (.017, -.012), (.013, -.028), (.006, -.03)], P(x - .09 + .09 * j, .3, ZT - .009), KNOB, 18)); out.append(revolve([(.012, 0), (.012, -.004), (.002, -.005)], P(x - .09 + .09 * j, .38, ZT - .009), LENS, 14))
    return out
def shade():  # blind panel, top at 0, height 1: stretched per window on the web
    m = M('shade', '#cfcac0' if BIZ else '#c9cdd1', 'plastic', .7); return [box((.352, .006, 1.), (0, 0, -.5), m, .002)]
# ---------------------------------------------------------------- economy / premium seat row
SCREENS = {}
def seat_unit(w, prem):
    SH = M('shell', '#e9ebec' if not prem else '#e8dfce', 'plastic', .34); SH2 = M('shell2', '#d9dcdf' if not prem else '#d6cab4', 'plastic', .4); FAB = M('fab', '#58718f' if not prem else '#6b5748', 'fabric', .9); FAB2 = M('fab2', '#8ea0b6' if not prem else '#a68e78', 'fabric', .9); HEAD = M('head', '#c9d3de' if not prem else '#d9c6ac', 'leather', .5); GREY = M('grey', '#8b9299' if not prem else '#7d7064', 'fabric', .8); DARK = M('dk', '#15181c', 'none', .35)
    o = []; h = w * .47; rec = math.radians(9); top = 1.19
    # moulded back shell: outline swept through a shallow dish (x = towards the nose is the FRONT of this seat)
    def outline(k, grow=0.):  # half width by height
        pts = []
        for i in range(k + 1):
            t = i / k; z = .60 + (top - .60) * t; u = max(0, (z - (top - .20)) / .20); hw = h * (1 - .06 * max(0, (z - .8) / .4)) * (1 - .34 * u ** 2.6 if u < 1 else .66); pts.append((hw + grow, z))
        return pts
    def back(z): return -(z - .44) * math.tan(rec)
    rh = .20; side = [(h * (1 - .075 * (t * 1.05) ** 1.6), .60 + (top - rh - .60) * t) for t in [i / 7 for i in range(7)]]; hw = h * .92
    pr = side + [(hw * math.cos(u) ** (2 / 2.7), top - rh + rh * math.sin(u) ** (2 / 2.7)) for u in [math.pi / 2 * i / 18 for i in range(18)]]; lp = [(-a, z) for a, z in pr] + [(0, top)] + [(a, z) for a, z in pr[::-1]]
    cz = .92
    def ring(sc, off, dz=0): return [P(back(z) + off, a * sc[0], cz + (z - cz) * sc[1] + dz) for a, z in lp]
    R = [ring((1, 1), .075), ring((1.0, 1.0), .03), ring((.985, .99), .008), ring((.955, .972), -.006), ring((.90, .945), -.012), ring((.80, .88), -.014)]
    o.append(rings_mesh(R, [SH] * 5, 'shell', False, (-2, 0, .95)))
    # flat centre of the back: grid between the last ring's sides
    q = ring((.80, .88), -.014); n = len(q); m = n // 2; G = [[tuple(Vector(q[i]).lerp(Vector(q[-1 - i]), c / 4)) for c in range(5)] for i in range(m)] + [[tuple(q[m])] * 5]; o.append(rings_mesh(G, [SH] * m, 'flat', False, (-2, 0, .95)))
    bx = lambda z, d=0.: back(z) - .0145 - d; tl = (0, rec * -1, 0)
    def plate(c, sz, m, d, r, th=.006, nm='pl'):  # rounded plate lying on the back
        pl = prism([(a, b) for a, b in superellipse(sz[0] / 2, sz[1] / 2, r, 36)], th, m, .0022, 2, 'X', nm); pl.rotation_euler = (0, -rec, 0); pl.location = P(bx(c[1], d), c[0], c[1]); return pl
    zc = .985; sw, sh = (.268, .178) if not prem else (.33, .22)
    o += [plate((0, zc), (sw + .046, sh + .044), SH2, .002, 7, .008), plate((0, zc), (sw + .020, sh + .018), DARK, .006, 9, .004)]
    SCREENS['seat'] = dict(p=[bx(zc, .0125), zc, 0], w=sw, h=sh, yaw=0, tilt=rec)
    o += [plate((h - .046, zc - .055), (.046, .046), SH2, .002, 2, .007), plate((h - .046, zc - .055), (.033, .033), SH, .006, 2, .009)]
    o += [plate((0, .815), (.270, .070), SH2, .002, 3.4, .008), plate((0, .815), (.254, .056), SH, .005, 3.4, .006), plate((-.040, .815), (.155, .044), SH2, .008, 4, .004)]
    # tray table, pocket, cushion sides, headrest, base
    ty = box((.022, w * .80, .215), P(bx(.655) - .002, 0, .655), SH, .010, (0, -rec, 0), 3); o.append(ty); o.append(box((.012, .05, .014), P(bx(.752, .016), .0, .748), STEEL, .004, (0, -rec, 0)))
    o.append(soft((.05, w * .86, .26), P(-.03, 0, .43), GREY, (0, -.12, 0), .02, 8, .05)); o.append(box((.012, w * .84, .012), P(-.058, 0, .545), DARK, .004))
    o.append(soft((.105, w * .905, .68), P(back(.80) + .085, 0, .785), FAB, (0, -rec, 0), .045, 10, .5)); o.append(soft((.07, w * .66, .20), P(back(1.06) + .135, 0, 1.065), HEAD, (0, -rec, 0), .03, 9, .5))
    for sg in (-1, 1): o.append(soft((.06, w * .15, .20), P(back(1.06) + .155, sg * w * .32, 1.06), HEAD, (0, -rec, sg * -.45), .026, 7, .3)); o.append(soft((.09, w * .15, .44), P(back(.74) + .135, sg * w * .355, .74), FAB2, (0, -rec, sg * -.30), .035, 8, .3))
    o.append(soft((.47, w * .90, .135), P(.30, 0, .435), FAB, (0, -.05, 0), .055, 10, .5)); o.append(box((.42, w * .84, .06), P(.27, 0, .35), DARK, .015))
    return o
def armrest(a, prem):
    SH = M('shell', '#e9ebec'); D = M('arm', '#3c444d' if not prem else '#4b3b30', 'leather', .5); return [soft((.36, .046, .032), P(.17, a, .635), D, (0, 0, 0), .014, 7, .2), box((.05, .026, .22), P(.03, a, .53), SH, .008), box((.30, .034, .05), P(.16, a, .60), M('shell2', '#d9dcdf'), .012)]
def row(n, w, prem=False):
    o = []; c0 = -(n - 1) / 2
    for i in range(n): o += move(seat_unit(w, prem), P(0, (c0 + i) * w, 0))
    for i in range(n + 1): o += armrest((c0 - .5 + i) * w * (1 if 0 < i < n else .985), prem)
    for a in (-(n * w) * .32, n * w * .32): o += [tube([P(.02, a, .30), P(.0, a, .02)], .018, STEEL), tube([P(.40, a, .30), P(.48, a, .02)], .018, STEEL), box((.62, .05, .02), P(.24, a, .012), STEEL, .004)]
    o += [tube([P(x, -n * w * .46, .31), P(x, n * w * .46, .31)], .022, STEEL) for x in (.05, .42)]; return o
# ---------------------------------------------------------------- business suite. b = distance from the aisle edge, wd = width; x forward
def suite(wd, centre=False, side=1):
    WAL = M('walnut', '#6b4a35', 'walnut', .28); CRE = M('cream', '#eadfc9', 'plastic', .42); BRS = M('brass', '#bda584', 'brushed', .26, 1.); LEA = M('lea', '#3a2a22', 'leather', .38); TAN = M('tan', '#7b5a3f', 'leather', .42); TAN2 = M('tan2', '#a08f7d', 'leather', .42); DK = M('dk2', '#141210', 'none', .5); NAVY = M('stone', '#d9cfbf', 'plastic', .22)
    o = []; Q = lambda x, b, z: P(x, b, z)
    def spline(pts, n=10):
        out = []; p = [pts[0]] + pts + [pts[-1]]
        for i in range(1, len(p) - 2):
            for j in range(n): t = j / n; out.append(tuple(.5 * (2 * p[i][k] + (p[i + 1][k] - p[i - 1][k]) * t + (2 * p[i - 1][k] - 5 * p[i][k] + 4 * p[i + 1][k] - p[i + 2][k]) * t * t + (3 * p[i][k] - p[i - 1][k] - 3 * p[i + 1][k] + p[i + 2][k]) * t ** 3) for k in range(len(pts[0]))))
        return out + [tuple(pts[-1])]
    # plan line of the outer shell: from the front of the aisle side, round the back, to the window. third value = top height
    path = spline([(.80, .035, .80), (.55, .02, .90), (.30, .01, 1.10), (.05, .02, 1.205), (-.13, .07, 1.22), (-.225, .20, 1.22), (-.235, .40, 1.22), (-.20, .62, 1.22), (-.14, .84, 1.22), (-.07, wd - .02, 1.22)], 6)
    def off(i, d):
        a, b = Vector(path[max(0, i - 1)][:2]), Vector(path[min(len(path) - 1, i + 1)][:2]); t = (b - a).normalized(); return path[i][0] + t.y * d, path[i][1] - t.x * d
    def band(z0, z1, d0, d1, m, top=True, i0=0, i1=None):  # solid wall between two offsets
        I = range(i0, i1 or len(path)); R = []
        for i in I:
            h = path[i][2]; za = z0 if not callable(z0) else z0(h); zb = z1 if not callable(z1) else z1(h); p, q = off(i, d0), off(i, d1); R.append([Q(*p, za), Q(*p, zb), Q(*q, zb), Q(*q, za)])
        return sharp(loft(R, m, True, True), 40)
    N = len(path); nook = [i for i in range(N) if path[i][1] > wd - .60 and path[i][0] < 0]; ni = nook[0]
    out_, in_ = -.0, .040                                     # outer face at 0, inner face at .040
    o += [band(.0, .775, out_, .02, CRE, i1=ni + 1), band(.775, .800, -.006, .022, BRS), band(.80, lambda h: h - .015, out_, .018, WAL), band(.62, .775, out_, .02, CRE, i0=ni)]
    o += [band(.0, lambda h: h - .015, .018, .036, TAN, i1=ni + 6), band(lambda h: h - .015, lambda h: h, -.008, .046, BRS)]
    # thick leather roll on the inside of the aisle wing
    o.append(tube([Q(*off(i, .05), path[i][2] - .035) for i in range(0, N - 14)], .030, TAN, 14)); o.append(soft((.44, .05, .40), Q(.24, .062, .68), TAN, (0, 0, -.02), .022, 9, .2))
    # foot nook for the passenger behind, under the console
    nb0, nb1 = wd - .60, wd - .03; nx = -.17
    o += [box((.52, .012, .60), Q(nx + .27, nb0, .31), CRE, .003), box((.52, .012, .60), Q(nx + .27, nb1, .31), CRE, .003), box((.012, .57, .60), Q(nx + .53, (nb0 + nb1) / 2, .31), DK, 0), box((.55, .60, .014), Q(nx + .27, (nb0 + nb1) / 2, .612), CRE, .004), soft((.40, .50, .15), Q(nx + .27, (nb0 + nb1) / 2, .335), LEA, (0, 0, 0), .05, 9, .4), box((.42, .52, .22), Q(nx + .28, (nb0 + nb1) / 2, .15), DK, .01)]
    # screen housing on the back of the shell, for the passenger behind
    sb = wd - .30; i = min(range(N), key=lambda i: abs(path[i][1] - sb) + (path[i][0] > 0)); sx = path[i][0] - .055; ang = .10
    o += [box((.030, .545, .362), Q(sx, sb, .952), M('frame', '#5a3a26', 'leather', .4), .014, (0, 0, ang), 4), box((.004, .515, .300), Q(sx - .0155, sb, .968), DK, .002, (0, 0, ang)), box((.05, .16, .10), Q(sx + .03, sb, .95), DK, .01, (0, 0, ang)), *[box((.010, .050, .009), Q(sx - .015 + k * .0058, sb + k * .058, .792), BRS, .004, (0, 0, ang), 3) for k in (-1, 0, 1)]]
    SCREENS['suite_c' if centre else 'suite_w'] = dict(p=[sx - .0185, .968, sb], w=.505, h=.290, yaw=ang, tilt=0)
    # own seat: turned a little to the window
    t = -.12; ps = (.33, .43); seat = [soft((.56, .56, .16), Q(.40, .43, .43), LEA, (0, -.05, 0), .06, 12, .5), soft((.15, .56, .66), Q(.085, .43, .79), LEA, (0, -.21, 0), .06, 12, .5), soft((.10, .40, .19), Q(.055, .43, 1.09), TAN2, (0, -.16, 0), .045, 10, .5), box((.55, .52, .30), Q(.36, .43, .20), CRE, .02)]
    for k in (.30, .43, .56): seat.append(tube([Q(.165 - (z - .5) * .20, k, z) for z in (.52, .65, .8, .95)], .0035, TAN))
    o += seat; o += [soft((.52, .085, .06), Q(.42, .115, .63), LEA, (0, 0, 0), .025, 8, .3), box((.50, .06, .30), Q(.42, .115, .46), CRE, .015), box((.50, .066, .012), Q(.42, .115, .595), BRS, .004)]
    # console along the window: dark leather tongue with a bright inlay, side table, storage
    cb = wd - .30; tongue = [(x, b) for x, b in ((1.02 - .10 + .10 * math.cos(u), cb - .10 + .085 * math.sin(u)) for u in [math.pi / 2 - math.pi * j / 10 for j in range(11)])]; tongue = [(.02, cb + .06), (.45, cb + .03)] + tongue + [(.45, cb - .20), (.02, cb - .17)]
    o += [prism([(x, -b) for x, b in tongue], .055, LEA, .018, 4, 'Z')]; o[-1].location = (0, 0, .665); o.append(prism([(x * .995, -(b - .003)) for x, b in tongue], .012, STEEL, .002, 1, 'Z')); o[-1].location = (0, 0, .628); o.append(prism([(x * .97 + .01, -b) for x, b in tongue], .60, DK, .004, 1, 'Z')); o[-1].location = (0, 0, .32)
    o += [box((1.02, .20, .04), Q(.44, wd - .115, .60), NAVY, .012), box((1.0, .19, .58), Q(.44, wd - .115, .29), CRE, .008)]
    # wing beside the head: walnut panel, tan trim, brass reading lamp on a cord, pocket with rails
    wx = .10; o += [box((.30, .035, .56), Q(wx - .02, wd - .20, .90), WAL, .01, (0, 0, .30)), soft((.36, .07, .055), Q(wx - .02, wd - .20, 1.20), TAN2, (0, 0, .30), .024, 8, .2), soft((.075, .10, .46), Q(wx + .125, wd - .262, .95), TAN2, (0, 0, .30), .035, 9, .3), box((.20, .02, .22), Q(wx + .02, wd - .232, .73), DK, .012, (0, 0, .30))]
    lx, lb = wx + .165, wd - .295; o += [revolve([(.0, .0), (.017, .0), (.022, .012), (.030, .085), (.032, .092), (.028, .092), (.024, .07), (.0, .06)], Q(lx - .02, lb + .02, 1.055), BRS, 28, (0, 2.0, -.6), False), revolve([(.022, 0), (.022, .02), (.008, .024), (.008, .06)], Q(lx - .045, lb + .03, 1.03), BRS, 20, (0, 1.1, .3))]
    o.append(tube([Q(lx - .02 + .006 * math.cos(j * 1.3), lb + .012 + .006 * math.sin(j * 1.3), 1.03 - j * .0035) for j in range(44)], .0032, BRS, 8)); o.append(box((.016, .022, .10), Q(lx - .02, lb + .015, .88), BRS, .006))
    for z in (.70, .76): o.append(tube([Q(wx - .07, wd - .275, z), Q(wx + .02, wd - .268, z), Q(wx + .11, wd - .25, z)], .0045, STEEL, 8))
    if centre: o += [prism([(-.19, -.60), (.42, -(wd - .03)), (-.19, -(wd - .03))], .03, M('divider', '#1f2d3d', 'fabric', .8), .006, 2, 'Z')]; o[-1].location = (0, 0, 1.0); o += [box((1.30, .045, .60), Q(.42, wd - .02, .30), CRE, .006), box((.95, .03, .34), Q(.18, wd - .012, .96), M('divider', '#1f2d3d', 'fabric', .8), .012), box((.97, .036, .014), Q(.18, wd - .012, 1.135), BRS, .004)]
    return o
# ---------------------------------------------------------------- scene, light states, baking
def inst(o, loc=(0, 0, 0), mirror=False, name=None):
    n = bpy.data.objects.new(name or o.name + '_i', o.data); bpy.context.scene.collection.objects.link(n); n.location = loc
    if mirror: n.scale = (1, -1, 1)
    return n
def world(kind):
    w = bpy.context.scene.world; t = w.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputWorld'); b = t.nodes.new('ShaderNodeBackground'); t.links.new(b.outputs[0], o.inputs[0]); c = t.nodes.new('ShaderNodeTexCoord'); x = t.nodes.new('ShaderNodeSeparateXYZ'); m = t.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = m.inputs[2].default_value = .5; r = t.nodes.new('ShaderNodeValToRGB')
    t.links.new(c.outputs['Generated'], x.inputs[0]); t.links.new(x.outputs[2], m.inputs[0]); t.links.new(m.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs[0]); e = r.color_ramp.elements; stops = [(0, '#8d8f98'), (.40, '#e2c9a8'), (.50, '#f3ede2'), (.62, '#9cc4ea'), (1, '#4c8ad0')]
    while len(e) < len(stops): e.new(.5)
    for el, (p, h) in zip(e, stops): el.position = p; el.color = srgb(h)
    b.inputs[1].default_value = kind
def sun(d, energy, col, ang):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = energy; l.color = srgb(col)[:3]; l.angle = ang; o = bpy.data.objects.new('sun', l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); return o
SUNS = []
def state(k):
    """a = seated, roof on, cove lights. b = roof open, golden daylight from the upper left"""
    for o in SUNS: bpy.data.objects.remove(o)
    SUNS.clear()
    for o in bpy.data.objects:
        if o.name.startswith('roof'): o.hide_render = k == 'b'
    for m in bpy.data.materials: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
    if k == 'a':
        world(.10); L = 9.
        def area(p, d, w, h, e, col):
            l = bpy.data.lights.new('ar', 'AREA'); l.shape = 'RECTANGLE'; l.size = w; l.size_y = h; l.energy = e; l.color = srgb(col)[:3]; o = bpy.data.objects.new('ar', l); bpy.context.scene.collection.objects.link(o); o.location = p; o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); SUNS.append(o); return o
        col, q = ('#ffe2ba', 1.) if BIZ else ('#eaf1ff', 1.35)
        for sg in (1, -1):
            for a, z, d, e in ((1.43, 2.405, (0, -.55, -.45), 95), (.965, 2.40, (0, .55, -.45), 95), (1.765, 1.925, (0, 1., -.55), 85), (.625, 1.93, (0, .5, -.7), 45)):
                for x in (-3, 3): area(P(x, a * sg, z), (0, -d[1] * sg, d[2]), .035, 6., e * q, col).rotation_euler = (Matrix.Rotation(0, 3, 'X') @ Vector((0, -d[1] * sg, d[2])).to_track_quat('-Z', 'X').to_matrix()).to_euler()
            for i in range(-6, 7): area(P(i * WP, 2.90 * sg, WZ + .02), (0, sg, -.10), .27, .42, 15 if BIZ else 18, '#d5e5ff')
    else: world(1.9); SUNS.append(sun((-.34, .36, .87), 3.4, '#ffdcae', .30))
def build(kind, proxy=False):
    K = {}; bpy.context.view_layer.update()
    K['wall'] = join(wall_bay(), 'wall'); K['floor'] = join(floor_bay(), 'floor'); K['floor'].hide_render = False; K['roof'] = join(roof_bay(), 'roof')
    R = 6 if kind in ('suite_w', 'suite_c', 'biz') else 5
    for i in range(-R, R + 1):
        for m in (0, 1):
            if i or m: inst(K['wall'], (i * WP, 0, 0), m); inst(K['floor'], (i * WP, 0, 0), m)
    for i in range(-3, 4):
        for m in (0, 1):
            if i or m: inst(K['roof'], (i * 2 * WP, 0, 0), m, 'roof_i')
    if proxy:
        for a, w, h in ((1.98, 1.1, .75), (0, 1.5, .75)): inst_ = [box((2 * R * WP, w, h), (0, -a * q, h / 2), M('blk', '#6d5a49' if BIZ else '#8c97a3', 'none', .8), 0) for q in ((1, -1) if a else (1,))]
    for x in (-1, 1): e = box((.05, 5.7, 3.2), (x * (R + .5) * WP, 0, 1.2), WALL, 0); e.name = 'end'
    return K
def place_suites(K):
    K['suite_w'] = join(move(suite(1.27), (0, -1.45, 0)), 'suite_w'); K['suite_c'] = join(suite(.985, True), 'suite_c')   # centre: aisle edge at .985, mirrored
    K['suite_c'].data.transform(Matrix.Translation((0, 0, 0)) @ Matrix.Scale(-1, 4, (0, 1, 0)) @ Matrix.Translation((0, .985, 0))); K['suite_c'].data.flip_normals()
    for r in (-1, 0, 1, 2):
        for n in ('suite_w', 'suite_c'):
            for m in (0, 1):
                if r or m: inst(K[n], (r * 1.65, 0, 0), m)
def place_seats(K, prem=False):
    w, n = (.505, 3) if not prem else (.60, 2); K['seat'] = join(row(n, w, prem), 'seat'); p = .80 if not prem else .98
    if prem: K['seat3'] = join(row(3, w, True), 'seat3')
    for r in range(-2, 4):
        for a in ((-1.965, 0, 1.965) if not prem else (-2.10, 2.10)):
            if r or a: inst(K['seat'], (r * p, a, 0))
        if prem and r: inst(K['seat3'], (r * p, 0, 0))
def lod(o, name, ratio, extra=None):
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); o = c
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; bpy.context.view_layer.objects.active = o; [x.select_set(False) for x in bpy.context.selected_objects]; o.select_set(True); bpy.ops.object.modifier_apply(modifier='d'); export(o, name, extra); bpy.data.objects.remove(o)
def solid(o):
    for m in o.data.materials: pass
    return o
def monuments(warm):
    """cabin dividers and galley/lavatory blocks. Built at x=0, thickness along x, lower part (below the roof cut) and upper part"""
    A_ = M('mwall', '#e9dfcc' if warm else '#e4e7e9', 'plastic', .4); T_ = M('mtrim', '#bda584' if warm else '#b9bec4', 'brushed', .28, 1.); D_ = M('mdark', '#5d4030' if warm else '#33475f', 'walnut' if warm else 'fabric', .4); S_ = M('msteel', '#c4c8cc', 'brushed', .3, 1.); W_ = M('mtop', '#eceae5', 'plastic', .3); K_ = M('mdk', '#22262b', 'none', .5); G_ = M('mexit', '#d9ffe4', 'none', .5, 0, .8)
    def half(a, z): return math.sqrt(max(0, (RI - .01) ** 2 - (z - CY) ** 2))
    def slab(a0, a1, z0, z1, x0, x1, m):   # wall piece whose outer edge follows the fuselage if a1 is None
        zs = [z0 + (z1 - z0) * i / 12 for i in range(13)]; pts = [(a0, z) for z in zs] + [(a1 if a1 is not None else half(0, z), z) for z in zs[::-1]]; o = prism([(-a, z) for a, z in pts], x1 - x0, m, .006, 2, 'X'); o.location.x = (x0 + x1) / 2; return o
    lo, hi = [], []; cut = PLANE['cut']
    for sg in (1, -1):
        q = []; q += [slab(1.45, None, .0, cut, -.03, .03, A_)]; q += [box((.075, .05, cut), P(0, 1.45, cut / 2), T_, .01)]; q += [slab(1.75, 2.45, .35, 1.45, -.036, .036, D_), slab(1.72, 2.48, .32, .34, -.038, .038, T_), slab(1.72, 2.48, 1.46, 1.48, -.038, .038, T_)]
        h = [slab(1.45, None, cut, 2.44, -.03, .03, A_), box((.075, .05, 2.42 - cut), P(0, 1.45, (cut + 2.42) / 2), T_, .01), box((.09, .30, .12), P(-.05, 1.22, 2.30), K_, .012), box((.004, .24, .075), P(-.098, 1.22, 2.30), G_, .002)]
        if sg < 0: [setattr(o, 'scale', (1, -1, 1)) or setattr(o, 'location', (o.location.x, -o.location.y, o.location.z)) for o in q + h]
        lo += q; hi += h
    lo += [slab(-.98, .98, 0, cut, -.03, .03, A_), slab(-.62, .62, .35, 1.45, -.036, .036, D_), slab(-.65, .65, .32, .34, -.038, .038, T_), slab(-.65, .65, 1.46, 1.48, -.038, .038, T_)] + [box((.075, .05, cut), P(0, a, cut / 2), T_, .01) for a in (-.98, .98)]; hi += [slab(-.98, .98, cut, 2.44, -.03, .03, A_), slab(-1.5, 1.5, 2.42, 2.60, -.03, .03, A_)]
    gal = []   # galley: 1.9 m long block between the aisles, counters both sides, carts below, ovens above
    L, Wd = 1.9, 1.9; gal += [box((.9, Wd, .92), P(-.45, 0, .46), W_, .01), box((.94, Wd + .04, .035), P(-.45, 0, .935), S_, .006), box((.45, Wd, cut - .96), P(-.23, 0, (cut + .96) / 2), W_, .01), box((.47, Wd + .02, .03), P(-.23, 0, cut - .01), T_, .004)]
    for i in range(6):
        a = -Wd / 2 + (i + .5) * Wd / 6; gal += [box((.02, Wd / 6 - .02, .80), P(-.905, a, .45), S_, .008), box((.02, .14, .025), P(-.925, a, .74), K_, .006), box((.02, Wd / 6 - .02, .34), P(-.46, a, 1.18), S_, .008), box((.02, .10, .02), P(-.478, a, 1.30), K_, .004), box((.02, Wd / 6 - .02, .28), P(-.46, a, 1.52), W_, .008)]
    gal += [box((.35, .42, .012), P(-.68, .55, .958), K_, .004), revolve([(.012, 0), (.012, .18), (.006, .19)], P(-.56, .55, .95), S_, 14), box((.18, .26, .02), P(-.70, -.45, .965), W_, .006)]
    for k in range(3): gal.append(revolve([(.05, 0), (.055, .03), (.055, .16), (.045, .19), (.02, .2)], P(-.62, -.10 - .15 * k, .955), S_, 20))
    lav = []; a0, a1 = 1.52, None; lav += [slab(1.50, None, 0, cut, -.03, .03, W_), slab(1.50, None, 0, cut, .95, 1.01, W_), box((1.0, .05, cut), P(.49, 1.50, cut / 2), A_, .006), box((.62, .012, cut - .06), P(.49, 1.47, cut / 2 - .02), W_, .004), box((.05, .015, .02), P(.24, 1.46, .98), S_, .004)]
    lav += [box((.92, .50, .80), P(.49, 2.42, .40), W_, .02), box((.92, .56, .035), P(.49, 2.40, .82), D_, .01), revolve([(.15, .0), (.17, .012), (.13, .012), (.10, -.03), (.0, -.05)], P(.68, 2.34, .845), S_, 28, cap=False), revolve([(.16, 0), (.19, .30), (.20, .38), (.20, .41), (.13, .41), (.10, .36), (0, .3)], P(.26, 1.90, .0), W_, 26)]
    fl = [orient(mesh([P(x, a, .003) for x in (0, 1) for a in (-2.75, 2.75)], [(0, 1, 3, 2)], M('mfloor', '#8f8779' if warm else '#7d858d', 'panel', .5), False), (0, 0, 2))]
    return dict(div=lo, divtop=hi, galley=gal, lav=lav, gfloor=fl)
def patch(name, x0, x1):
    """half floor under one seat row, with the seats' own shade"""
    for o in bpy.data.objects:
        if o.name.startswith('floor'): o.hide_render = True
    o = join(floor_bay(x0, x1), 'fl_' + name)
    for m in o.data.vertices: m.co.z = .001
    b = floor_bay(-3, 4); c = floor_bay(-3, 4)[0]; c.scale = (1, -1, 1); [setattr(q, 'location', (0, 0, -.002)) for q in b + [c]]; bake_out(o, name, 192, 40)
def bake_out(o, name, res, smp, states='ab', extra=None, low=0):
    lightmap_uv(o, res // (4 if QUICK else 1))
    for k in states: state(k); save_lm(bake(o, res // (4 if QUICK else 1), smp // (4 if QUICK else 1), 3), name + '_' + k)
    export(o, name, extra)
    if low: lod(o, name + '_lo', low, extra)
if __name__ == '__main__':
    if WHAT.startswith('view'):   # view_biz / view_eco: check pictures from the passenger's eye
        biz = 'biz' in WHAT; K = build('biz' if biz else 'eco'); (place_suites if biz else place_seats)(K); state('b' if 'open' in A else 'a')
        for sl in ('dk',): pass
        eye = P(.28, 1.90, 1.25) if biz else P(.10, 2.47, 1.20)
        if 'open' in A: preview(WHAT + '_top', (1, .01, 9), (1, 0, 0), 30, (960, 540), 20)
        else:
            look = P(2.6, 2.35, 1.12) if biz else P(1.2, 2.40, 1.14); preview(WHAT, eye, look, 21, (960, 540), 20, .2)
            if biz: preview(WHAT + 'L', eye, P(2.5, .3, 1.15), 18, (960, 540), 32, .2)
    else:
        smp = 64
        if WHAT in ('shell_biz', 'shell_eco'):
            K = build(WHAT[6:], True); n = WHAT[6:]
            for a, r_ in (('wall', 640), ('roof', 512), ('floor', 128)): bake_out(K[a], f'{a}_{n}', r_, smp, 'a' if a == 'roof' else 'ab', low=.25 if a == 'wall' else 0)
            export(shade()[0], 'shade_' + n)
        if WHAT.startswith('suite_'):
            K = build('biz'); place_suites(K); bake_out(K[WHAT], WHAT, 1280, 40, extra=dict(screen=SCREENS[WHAT]), low=.15); WHAT == 'suite_w' and patch('row_biz', -.36, 1.29)
        if WHAT == 'seat_eco': K = build('eco'); place_seats(K); bake_out(K['seat'], 'seat_eco', 1024, 72, extra=dict(screen=SCREENS['seat'], width=.505, n=3), low=.10); patch('row_eco', -.30, .50)
        if WHAT in ('seat_prem2', 'seat_prem3'): K = build('eco'); place_seats(K, True); K['seat3' if WHAT[-1] == '2' else 'seat'].hide_render = True; bake_out(K['seat' if WHAT[-1] == '2' else 'seat3'], WHAT, 768, 40, extra=dict(screen=SCREENS['seat'], width=.60, n=int(WHAT[-1])), low=.14); WHAT[-1] == '2' and patch('row_prem', -.30, .68)
        if WHAT.startswith('mono'):
            K = build('biz' if 'biz' in WHAT else 'eco'); n = WHAT[5:]; keep = {k: join(v, k) for k, v in monuments('biz' in WHAT).items()}
            for k in ('galley', 'lav', 'gfloor'): keep[k].hide_render = True
            for k, o in keep.items():
                if k == 'gfloor' and 0: continue
                for q in ('galley', 'lav', 'gfloor'): keep[q].hide_render = q != k
                bake_out(o, f'{k}_{n}', 384, 40, 'a' if k == 'divtop' else 'ab')
    print('FINISHED', WHAT, flush=True)

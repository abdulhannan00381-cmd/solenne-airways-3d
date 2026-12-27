"""Shared Blender kit: modelling helpers, light baking and the compact mesh format the website reads.
Run:  bash tools/heavy.sh "/c/Program Files/Blender Foundation/Blender 4.5/blender.exe" -b -P tools/blender/NAME.py
Blender axes: X = nose, Y = LEFT wing (web z = -Y), Z = up. Metres. Cabin floor Z = 0."""
import bpy, bmesh, math, json, os, sys, time, random
import numpy as np
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + '/../..'); OUT = ROOT + '/public/3d/'; TMP = HERE + '/_tmp/'
os.makedirs(TMP, exist_ok=True)
PLANE = json.load(open(ROOT + '/lib/plane.json'))
LAYER = dict(none=0, walnut=1, leather=2, fabric=3, carpet=4, brushed=5, plastic=6, panel=7)
SPEC = {}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); SPEC.clear()
    s = bpy.context.scene; w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True
    return s
def srgb(h):
    h = h.lstrip('#'); f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)
def M(name, color, layer='none', rough=.5, metal=0., emit=0.):
    """material: colour hex, detail layer, roughness, metalness, emit 0..1 (self-lit on the web)"""
    if name in SPEC: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = srgb(color); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if emit: p.inputs['Emission Color'].default_value = srgb(color); p.inputs['Emission Strength'].default_value = emit * 6
    c = color.lstrip('#'); SPEC[name] = dict(rgb=[int(c[i:i + 2], 16) for i in (0, 2, 4)], layer=LAYER[layer], rough=rough, metal=metal, emit=emit); return m
def mesh(v, f, m, smooth=True, name='m'):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f]); me.update(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); return o
def box(size, loc, m, bev=.006, rot=(0, 0, 0), seg=2, name='box'):
    x, y, z = [k / 2 for k in size]
    o = mesh([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, True, name); o.location = loc; o.rotation_euler = rot
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = min(bev, min(size) * .49); b.segments = seg; b.limit_method = 'NONE'; o.modifiers.new('w', 'WEIGHTED_NORMAL')
    return o
def soft(size, loc, m, rot=(0, 0, 0), r=None, n=10, crown=.10, name='soft'):
    """upholstery cushion: rounded box whose big faces bulge a little"""
    h = [k / 2 for k in size]; r = r or min(h) * .95; v = []; f = []; idx = {}
    def vert(p):
        k = tuple(round(q, 5) for q in p)
        if k not in idx:
            q = [p[i] * h[i] for i in range(3)]; c = [max(-a + r, min(a - r, b)) for a, b in zip(h, q)]; d = Vector([a - b for a, b in zip(q, c)]); w = Vector(c) + (d.normalized() * r if d.length > 1e-6 else d)
            pr = (1 - p[0] ** 2) * (1 - p[1] ** 2) + (1 - p[1] ** 2) * (1 - p[2] ** 2) + (1 - p[0] ** 2) * (1 - p[2] ** 2); cr = crown * min(h)
            w += Vector([p[i] * cr * pr if abs(abs(p[i]) - 1) < 1e-6 else 0 for i in range(3)]); idx[k] = len(v); v.append(w)
        return idx[k]
    g = [-math.cos(math.pi * i / n) for i in range(n + 1)]
    for ax in range(3):
        for sg in (-1, 1):
            for i in range(n):
                for j in range(n):
                    q = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): p = [0, 0, 0]; p[ax] = sg; p[(ax + 1) % 3] = g[a]; p[(ax + 2) % 3] = g[b]; q.append(vert(p))
                    f.append(q if sg > 0 else q[::-1])
    o = mesh(v, f, m, True, name); o.location = loc; o.rotation_euler = rot; return o
def revolve(pts, loc, m, n=32, rot=(0, 0, 0), cap=True, name='rev'):
    """pts = (radius, height) list, turned around local Z"""
    v = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for r, z in pts for i in range(n)]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(pts) - 1) for i in range(n)]
    if cap: f += [tuple(range(n))[::-1], tuple((len(pts) - 1) * n + i for i in range(n))]
    o = fix(mesh(v, f, m, True, name)); o.location = loc; o.rotation_euler = rot; return o
def tube(pts, r, m, n=10, name='tube'):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = max(1, n // 4 - 1); s = c.splines.new('POLY'); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.use_fill_caps = True; c.materials.append(m); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o
def superellipse(a, b, n, k=40):
    return [(a * math.copysign(abs(math.cos(t)) ** (2 / n), math.cos(t)), b * math.copysign(abs(math.sin(t)) ** (2 / n), math.sin(t))) for t in (2 * math.pi * i / k for i in range(k))]
def prism(poly, depth, m, bev=.004, seg=2, axis='Y', name='prism'):
    """2D outline (x,z) or (x,y) or (y,z) extruded symmetrically along the axis"""
    k = len(poly); d = depth / 2; P = {'Y': lambda a, b, s: (a, s, b), 'Z': lambda a, b, s: (a, b, s), 'X': lambda a, b, s: (s, a, b)}[axis]
    v = [P(a, b, -d) for a, b in poly] + [P(a, b, d) for a, b in poly]
    o = mesh(v, [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], m, True, name)
    fix(o)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = .6
    o.modifiers.new('w', 'WEIGHTED_NORMAL'); return o
def loft(rings, m, cap=True, smooth=True, close=True, name='loft'):
    k = len(rings[0]); v = [p for r in rings for p in r]; e = k if close else k - 1
    f = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(rings) - 1) for i in range(e)]
    if cap: f += [tuple(range(k))[::-1], tuple(range((len(rings) - 1) * k, len(rings) * k))]
    o = mesh(v, f, m, smooth, name)
    if cap and close: fix(o)
    return o
def fix(o):
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o
def sharp(o, angle=40):
    o.data.update(); bpy.context.view_layer.objects.active = o; [x.select_set(False) for x in bpy.context.selected_objects]; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle)); return o
def move(objs, loc=(0, 0, 0), rz=0., pivot=(0, 0, 0)):
    T = Matrix.Translation(Vector(loc)) @ Matrix.Translation(Vector(pivot)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Translation(-Vector(pivot)); bpy.context.view_layer.update()
    for o in objs: o.matrix_world = T @ o.matrix_world
    return objs
def join(objs, name):
    """applies modifiers and transforms, returns one mesh object"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); new = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0: me.flip_normals()
        n = bpy.data.objects.new('j', me); bpy.context.scene.collection.objects.link(n); new.append(n)
    for o in objs: bpy.data.objects.remove(o)
    [x.select_set(False) for x in bpy.context.selected_objects]
    for n in new: n.select_set(True)
    bpy.context.view_layer.objects.active = new[0]
    if len(new) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; return o
def lightmap_uv(o, res=1024, gap=3):
    """one light patch per flat-ish area, true to scale, packed on shelves with GAP pixels between patches"""
    me = o.data
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='lm'); [x.select_set(False) for x in bpy.context.selected_objects]; o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=.2, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); me = o.data
    nl = len(me.loops); uv = np.empty(nl * 2, 'f4'); me.uv_layers['lm'].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2); vi = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', vi); st = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_start', st); par = list(range(len(st)))
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    pf = np.searchsorted(st, np.arange(nl), side='right') - 1; seen = {}
    for l in range(nl):
        k = (int(vi[l]), round(float(uv[l, 0]), 5), round(float(uv[l, 1]), 5)); f = int(pf[l])
        if k in seen: a, b = root(seen[k]), root(f); par[a] = b
        else: seen[k] = f
    isl = {}
    for l in range(nl): isl.setdefault(root(int(pf[l])), []).append(l)
    co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); I = []
    for ls in isl.values():
        ls = np.array(ls); q = uv[ls].astype('f8'); d2 = np.linalg.norm(np.diff(co[vi[ls]], axis=0), axis=1).sum(); d1 = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); q *= d2 / max(d1, 1e-9)      # metres
        c = q - q.mean(0); best = None
        for t in np.linspace(0, math.pi / 2, 31)[:-1]:
            R = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]); z = c @ R.T; e = np.ptp(z, axis=0)
            if best is None or e[0] * e[1] < best[0] - 1e-9: best = (e[0] * e[1], z, e)
        z, e = best[1], best[2]
        if e[1] > e[0]: z = z[:, ::-1] * [1, -1]; e = e[::-1]
        I.append((ls, z - z.min(0), e))
    I.sort(key=lambda a: -a[2][1])
    def place(sc):
        x = y = gap; h = 0; P = []
        for ls, z, e in I:
            w, k = math.ceil(e[0] * sc) + 1, math.ceil(e[1] * sc) + 1
            if w > res - 2 * gap: return None
            if x + w + gap > res: x = gap; y += h + gap; h = 0
            if y + k + gap > res: return None
            P.append((x + .5, y + .5)); x += w + gap; h = max(h, k)
        return P
    lo, hi = 1., 6000.
    for _ in range(26): m = (lo + hi) / 2; lo, hi = (m, hi) if place(m) else (lo, m)
    P = place(lo)
    for (ls, z, e), p in zip(I, P): uv[ls] = (z * lo + p) / res
    me.uv_layers['lm'].uv.foreach_set('vector', uv.ravel()); me.update(); print('UV', o.name, len(I), 'patches', round(1000 / lo, 2), 'mm per pixel', flush=True)
def cycles(samples=128, bounces=6):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.samples = samples; c.use_adaptive_sampling = False; c.max_bounces = bounces; c.diffuse_bounces = bounces; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8; return s
def bake(o, res=1024, samples=128, bounces=6):
    """diffuse light (direct + bounced) without the surface colour, on the 'lm' UVs. Returns float HxWx3, bottom row first"""
    s = cycles(samples, bounces); im = bpy.data.images.new('bk', res, res, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; nodes = []
    for sl in o.material_slots:
        t = sl.material.node_tree; n = t.nodes.new('ShaderNodeTexImage'); n.image = im; t.nodes.active = n; nodes.append((t, n))
    [x.select_set(False) for x in bpy.context.selected_objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; t0 = time.time()
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True)
    a = np.empty(res * res * 4, 'float32'); im.pixels.foreach_get(a); a = a.reshape(res, res, 4)[..., :3]
    for t, n in nodes: t.nodes.remove(n)
    print('BAKED', o.name, res, samples, round(time.time() - t0, 1), 's mean', a.mean().round(3), flush=True); bpy.data.images.remove(im); return denoise(fill(a, res, coverage(o, res)), res)
def coverage(o, res):
    me = o.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', T); u = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers['lm'].uv.foreach_get('vector', u); u = u.reshape(-1, 2)[T].reshape(-1, 3, 2) * res; m = np.zeros((res, res), bool)
    for t in u:
        a, b = np.floor(t.min(0)).astype(int), np.ceil(t.max(0)).astype(int); a = np.maximum(a, 0); b = np.minimum(b, res); X, Y = np.meshgrid(np.arange(a[0], b[0]) + .5, np.arange(a[1], b[1]) + .5); d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0])
        if abs(d) < 1e-9 or not X.size: continue
        p = ((X - t[0, 0]) * (t[2, 1] - t[0, 1]) - (Y - t[0, 1]) * (t[2, 0] - t[0, 0])) / d; q = ((t[1, 0] - t[0, 0]) * (Y - t[0, 1]) - (t[1, 1] - t[0, 1]) * (X - t[0, 0])) / d; m[a[1]:b[1], a[0]:b[0]] |= (p >= 0) & (q >= 0) & (p + q <= 1)
    return m
def fill(a, res, cov):
    """empty texels take the smooth average of their neighbours (pull-push), so the denoiser sees no hard edges"""
    w = cov[..., None].astype('float32'); L = [(a * w, w)]
    while L[-1][1].shape[0] > 1 and L[-1][1].shape[0] % 2 == 0: c, m = L[-1]; f = lambda q: q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]; L.append((f(c), f(m)))
    up = L[-1][0] / np.maximum(L[-1][1], 1e-6)
    for c, m in L[-2::-1]: up = np.repeat(np.repeat(up, 2, 0), 2, 1); own = c / np.maximum(m, 1e-6); t = np.minimum(m, 1); up = own * t + up * (1 - t)
    g, m = a * w, w[..., 0].copy()                                   # close to a patch: carry its own edge light outwards
    for _ in range(3):
        p, q = np.pad(g, ((1, 1), (1, 1), (0, 0))), np.pad(m, 1); s = sum(p[1 + i:res + 1 + i, 1 + j:res + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)); n = sum(q[1 + i:res + 1 + i, 1 + j:res + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)); t = (m < .5) & (n > 0); g[t] = s[t] / n[t][:, None]; m[t] = 1
    up = np.where(m[..., None] > .5, g, up)
    return up.astype('float32')
def denoise(a, res):
    s = bpy.context.scene; old = (s.use_nodes, s.render.resolution_x, s.render.resolution_y, s.render.filepath, s.render.image_settings.file_format, s.cycles.samples)
    im = bpy.data.images.new('dn', res, res, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; b = np.ones((res, res, 4), 'float32'); b[..., :3] = a; im.pixels.foreach_set(b.ravel()); im.update(); fp = TMP + 'dn.exr'; im.filepath_raw = TMP + 'in.exr'; im.file_format = 'OPEN_EXR'; im.save()
    s2 = bpy.data.scenes.new('dn'); s2.use_nodes = True; t = s2.node_tree; t.nodes.clear(); i = t.nodes.new('CompositorNodeImage'); i.image = im; d = t.nodes.new('CompositorNodeDenoise'); c = t.nodes.new('CompositorNodeComposite'); t.links.new(i.outputs[0], d.inputs[0]); t.links.new(d.outputs[0], c.inputs[0])
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s2.collection.objects.link(cam); s2.camera = cam; s2.render.resolution_x = s2.render.resolution_y = res; s2.render.image_settings.file_format = 'OPEN_EXR'; s2.render.image_settings.color_depth = '32'; s2.render.filepath = fp; s2.view_settings.view_transform = 'Raw'
    bpy.ops.render.render(write_still=True, scene='dn'); o = bpy.data.images.load(fp); o.colorspace_settings.name = 'Non-Color'; r = np.empty(res * res * o.channels, 'float32'); o.pixels.foreach_get(r); r = r.reshape(res, res, -1)[..., :3].copy()
    bpy.data.images.remove(o); bpy.data.images.remove(im); bpy.data.scenes.remove(s2); return np.maximum(r, 0)
def save_lm(a, name, top=4.):
    """stored as sqrt(light/top) in an 8-bit PNG; tools/pack.py turns PNG into WebP. top must match lib/scene code (4)"""
    v = (np.sqrt(np.clip(a / top, 0, 1))[::-1] * 255 + .5).astype('uint8'); import struct, zlib
    h, w = v.shape[:2]; raw = b''.join(b'\0' + v[y].tobytes() for y in range(h)); ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(OUT + name + '.png', 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b''))
def vertex_ao(o, samples=64, dist=6.):
    """ambient occlusion written to a corner colour layer 'ao' (exported in the colour alpha)"""
    cycles(samples); a = o.data.color_attributes.new('ao', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = a; bpy.context.scene.world.light_settings.distance = dist
    [x.select_set(False) for x in bpy.context.selected_objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
def export(o, name, extra=None):
    """one mesh object -> public/3d/NAME.bin : uint32 header length, JSON header, then the buffers (web axes)"""
    me = o.data; me.calc_loop_triangles(); nl = len(me.loops); T = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', T)
    mi = np.empty(len(me.loop_triangles), 'i4'); me.loop_triangles.foreach_get('material_index', mi); vi = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); no = np.empty(nl * 3, 'f4'); me.corner_normals.foreach_get('vector', no); no = no.reshape(-1, 3)
    fn = np.empty(len(me.loop_triangles) * 3, 'f4'); me.loop_triangles.foreach_get('normal', fn); fn = np.repeat(fn.reshape(-1, 3), 3, 0)
    uv = np.zeros((nl, 2), 'f4')
    if 'lm' in me.uv_layers: b = np.empty(nl * 2, 'f4'); me.uv_layers['lm'].uv.foreach_get('vector', b); uv = b.reshape(-1, 2)
    ao = np.ones(nl, 'f4')
    if 'ao' in me.color_attributes: b = np.empty(nl * 4, 'f4'); me.color_attributes['ao'].data.foreach_get('color', b); ao = b.reshape(-1, 4)[:, 0]
    P = co[vi[T]]; N = no[T]; U1 = uv[T]; A = ao[T]; m = np.repeat(mi, 3); ax = np.abs(fn).argmax(1)
    U0 = np.where((ax == 0)[:, None], P[:, [1, 2]], np.where((ax == 1)[:, None], P[:, [0, 2]], P[:, [0, 1]])).astype('f4')
    sp = [SPEC[sl.material.name] for sl in o.material_slots]; C = np.array([s['rgb'] for s in sp], 'u1')[m]; C = np.c_[C, (np.clip(A, 0, 1) * 255).astype('u1')]
    K = np.array([[s['layer'], round(s['rough'] * 255), round(s['metal'] * 255), round(s['emit'] * 255)] for s in sp], 'u1')[m]
    P = np.c_[P[:, 0], P[:, 2], -P[:, 1]].astype('f4'); N = np.c_[N[:, 0], N[:, 2], -N[:, 1]]; N = np.c_[np.round(np.clip(N, -1, 1) * 127), np.zeros(len(N))].astype('i1'); U1 = np.round(np.clip(U1, 0, 1) * 65535).astype('u2')
    row = np.zeros(len(P), [('p', 'f4', 3), ('n', 'i1', 4), ('u0', 'f4', 2), ('u1', 'u2', 2), ('c', 'u1', 4), ('k', 'u1', 4)]); row['p'] = P.round(5); row['n'] = N; row['u0'] = U0.round(4); row['u1'] = U1; row['c'] = C; row['k'] = K
    u, inv = np.unique(row, return_inverse=True); inv = inv.ravel().astype('u4'); lo, hi = P.min(0), P.max(0)
    q = np.zeros((len(u), 4), 'u2'); q[:, :3] = np.clip(np.round((u['p'] - lo) / np.maximum(hi - lo, 1e-9) * 65535), 0, 65535)
    parts = [('position', q), ('normal', u['n']), ('uv0', u['u0'].astype('f2')), ('uv1', u['u1']), ('color', u['c']), ('mat', u['k']), ('index', inv)]
    # half floats lose detail far from 0, so keep uv0 near it
    off = np.floor(u['u0'].mean(0)); parts[2] = ('uv0', (u['u0'] - off).astype('f2')); head = dict(count=len(u), triangles=len(inv) // 3, min=lo.tolist(), max=hi.tolist(), **(extra or {})); data = b''; head['buffers'] = {}
    for n, a in parts: head['buffers'][n] = [len(data), a.nbytes]; data += a.tobytes(); data += b'\0' * (-len(data) % 4)
    h = json.dumps(head).encode(); h += b' ' * (-len(h) % 4); open(OUT + name + '.bin', 'wb').write(np.uint32(len(h)).tobytes() + h + data)
    print('EXPORT', name, len(u), 'verts', len(inv) // 3, 'tris', (len(data) + len(h)) // 1024, 'KB', flush=True)
def preview(name, loc, look, lens=24, res=(960, 540), samples=24, exposure=0.):
    """quick Cycles check picture in tools/blender/_tmp/NAME.png"""
    s = cycles(samples, 4); s.cycles.use_denoising = True; c = bpy.data.objects.new('pv', bpy.data.cameras.new('pv')); s.collection.objects.link(c); c.location = loc; c.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens; c.data.clip_start = .02; c.data.clip_end = 5000
    s.camera = c; s.render.resolution_x, s.render.resolution_y = res; s.render.image_settings.file_format = 'PNG'; s.render.filepath = TMP + name + '.png'; s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = exposure; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(c)

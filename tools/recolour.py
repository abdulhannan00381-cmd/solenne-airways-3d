"""changes a base colour inside finished meshes without baking again. usage: python tools/recolour.py '#old' '#new' [file part]"""
import sys, glob, json, struct, numpy as np
h = lambda s: [int(s.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]; a, b = h(sys.argv[1]), h(sys.argv[2])
for f in glob.glob('public/3d/*' + (sys.argv[3] if len(sys.argv) > 3 else '') + '*.bin'):
    d = bytearray(open(f, 'rb').read()); l = struct.unpack('<I', d[:4])[0]; o, n = json.loads(d[4:4 + l])['buffers']['color']; c = np.frombuffer(d, 'u1', n, 4 + l + o).reshape(-1, 4); m = (c[:, :3] == a).all(1)
    if m.any(): c[m, :3] = b; open(f, 'wb').write(d); print(f, m.sum())

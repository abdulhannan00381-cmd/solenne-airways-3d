"""repairs vertices whose saved position wrapped from the maximum (65535) to 0: only if all neighbours sit near the maximum. safe to run again"""
import struct, json, glob, numpy as np
for p in glob.glob('public/3d/*.bin'):
    d = bytearray(open(p, 'rb').read()); l = struct.unpack('<I', d[:4])[0]; h = json.loads(d[4:4 + l]); b = h['buffers']; n = h['count']
    if n < 30: continue
    P = np.frombuffer(d, 'u2', b['position'][1] // 2, 4 + l + b['position'][0]).reshape(n, -1); I = np.frombuffer(d, 'u4' if b['index'][1] == h['triangles'] * 12 else 'u2', h['triangles'] * 3, 4 + l + b['index'][0]).reshape(-1, 3); assert I.max() < n; k = 0
    for a in range(3):
        for v in np.where(P[:, a] == 0)[0]:
            q = np.unique(I[(I == v).any(1)]); q = P[q[q != v], a]
            if len(q) and q.min() > 45000: P[v, a] = 65535; k += 1
    if k: open(p, 'wb').write(d); print(p, k)

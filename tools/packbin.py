"""gzip packs the mesh files of a finished build (never the originals in public/). usage: packbin.py out/3d"""
import sys, glob, gzip
a = b = 0
for f in glob.glob(sys.argv[1] + '/*.bin'):
    d = open(f, 'rb').read(); a += len(d)
    if d[:2] != b'\x1f\x8b': d = gzip.compress(d, 9, mtime=0); open(f, 'wb').write(d)
    b += len(d)
print('meshes %.1f MB -> %.1f MB' % (a / 1e6, b / 1e6))

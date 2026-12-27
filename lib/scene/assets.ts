import * as THREE from 'three';
export interface Asset { geometry: THREE.BufferGeometry; min: THREE.Vector3; size: THREE.Vector3; center: THREE.Vector3; radius: number; head: any }
/** where the files live; the artifact build changes this */
export const BASE = process.env.NEXT_PUBLIC_ASSETS ?? '/3d/';
/** changes with every release, so browsers never keep old models */
const VER = process.env.NEXT_PUBLIC_V ? '?v=' + process.env.NEXT_PUBLIC_V : '';
const FIRST = 88; // files needed for the first view, for an honest loading bar
let done = 0, wanted = 0; export const progress = { on: (_: number) => {} };
async function grab(url: string, tries = 3): Promise<Blob> {
  wanted++;
  for (;;) {
    const stop = new AbortController(), again = () => { clearTimeout(clock); clock = setTimeout(() => stop.abort(), 30000); }; let clock: ReturnType<typeof setTimeout> | undefined; again(); // gives up only when nothing arrives for 30 seconds
    try { const r = await fetch(BASE + url + VER, { signal: stop.signal }); if (!r.ok) throw new Error(url + ' ' + r.status); const bits: BlobPart[] = [], read = r.body!.getReader(); for (;;) { const { done: end, value } = await read.read(); if (end) break; again(); bits.push(value as BlobPart); } const b = new Blob(bits, { type: r.headers.get('content-type') ?? '' }); done++; progress.on(0.8 * Math.min(1, done / Math.max(wanted, FIRST))); return b; }
    catch (e) { if (--tries <= 0) throw e; await new Promise(f => setTimeout(f, 500)); } finally { clearTimeout(clock); }
  }
}
/** the build stores the meshes gzip packed, because many hosts do not compress them */
async function unpack(b: Blob) { const h = new Uint8Array(await b.slice(0, 2).arrayBuffer()); if (h[0] !== 31 || h[1] !== 139) return b.arrayBuffer(); if (typeof DecompressionStream === 'undefined') { const { gunzipSync } = await import('three/examples/jsm/libs/fflate.module.js'); return gunzipSync(new Uint8Array(await b.arrayBuffer())).slice().buffer as ArrayBuffer; } return new Response(b.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); }
const halves = (h: Uint16Array) => { const f = new Float32Array(h.length); for (let i = 0; i < h.length; i++) f[i] = THREE.DataUtils.fromHalfFloat(h[i]); return f; };
/** reads the compact mesh format written by tools/blender/kit.py */
export async function loadMesh(name: string): Promise<Asset> {
  const buf = await unpack(await grab(name + '.bin')), n = new Uint32Array(buf, 0, 1)[0], head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), at = 4 + n;
  const part = (k: string): [number, number] => [at + head.buffers[k][0], head.buffers[k][1]], g = new THREE.BufferGeometry();
  const u8 = (k: string) => new Uint8Array(buf, ...part(k)), u16 = (k: string) => { const [o, l] = part(k); return new Uint16Array(buf, o, l / 2); };
  g.setAttribute('position', new THREE.BufferAttribute(u16('position'), 4, true)); { const [o, l] = part('normal'); g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(buf, o, l), 4, true)); }
  g.setAttribute('uv0', new THREE.BufferAttribute(halves(u16('uv0')), 2)); g.setAttribute('uv1', new THREE.BufferAttribute(u16('uv1'), 2, true)); g.setAttribute('color', new THREE.BufferAttribute(u8('color'), 4, true)); g.setAttribute('mat', new THREE.BufferAttribute(u8('mat'), 4));
  { const [o, l] = part('index'); const i = new Uint32Array(buf, o, l / 4); g.setIndex(new THREE.BufferAttribute(head.count < 65536 ? new Uint16Array(i) : i, 1)); }
  const min = new THREE.Vector3(...(head.min as [number, number, number])), size = new THREE.Vector3(...(head.max as [number, number, number])).sub(min), center = size.clone().multiplyScalar(0.5).add(min);
  g.boundingSphere = new THREE.Sphere(center.clone(), size.length() / 2); return { geometry: g, min, size, center, radius: size.length() / 2, head };
}
export async function loadImage(name: string, max = 8192): Promise<ImageBitmap> {
  const b = await grab(name), im = await createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); if (im.width <= max) return im;
  const s = max / im.width, small = await createImageBitmap(im, { resizeWidth: max, resizeHeight: Math.round(im.height * s), resizeQuality: 'high' }); im.close(); return small;
}
export async function loadTexture(name: string, o: { srgb?: boolean; wrap?: boolean; wrapX?: boolean; max?: number; aniso?: number; mips?: boolean } = {}) {
  const t = new THREE.Texture(await loadImage(name, o.max)); t.flipY = false; t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (o.wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping; if (o.wrapX) t.wrapS = THREE.RepeatWrapping;
  t.anisotropy = o.aniso ?? 4; t.generateMipmaps = o.mips !== false; t.minFilter = t.generateMipmaps ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.needsUpdate = true; return t;
}
export async function loadDetail() {
  const im = await loadImage('detail.webp'), w = im.width, n = im.height / w, c = document.createElement('canvas'); c.width = w; c.height = im.height; const x = c.getContext('2d', { willReadFrequently: true })!; x.drawImage(im, 0, 0);
  const t = new THREE.DataArrayTexture(new Uint8Array(x.getImageData(0, 0, w, im.height).data.buffer), w, w, n); t.format = THREE.RGBAFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}

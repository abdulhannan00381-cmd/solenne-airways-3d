import * as THREE from 'three';
import { Asset, loadDetail, loadMesh, loadTexture } from './assets';
import { SEATS } from '../cabins';
import { BLOCKS } from '../cabins';
import { G, lidSurface, screenMaterial, skyMaterial, surface } from './materials';
import { plainFloor, usedFloor, bays, COOL, Crowd, DIV, GAL, LAV, list, roofs, rows, screens, shades, WARM } from './layout';
import { lamps } from './lamp';
import { SeatScreen } from './screens';
const LIDS = 7;
const EXT = ['hull', 'wing', 'tail', 'engine'];
export type Quality = 'high' | 'medium' | 'low';
/** builds the whole aircraft once; every view uses this one scene */
const WALL_CLIP = { value: 9 }; // the side wall curves inwards near the cut, so it is cut a little lower than the rest
const COOL_LIFT = { value: new THREE.Vector3(0.102, 0.107, 0.114) }; // the economy cabin is baked brighter, the video shows it in soft grey light
export class World {
  scene = new THREE.Scene(); private crowds: Crowd[] = []; private roof = new THREE.Group(); private outer: { o: THREE.Object3D; n: string; light: boolean }[] = []; private ends = new THREE.Group(); private caps = new THREE.Group(); private roofCrowds: Crowd[] = []; screen: SeatScreen; private far = new SeatScreen(512); private sky!: THREE.Mesh; private skyMat = skyMaterial(); fans: THREE.Mesh[] = [];
  marks!: THREE.InstancedMesh; glow!: THREE.Mesh; hover!: THREE.Mesh; private f = new THREE.Frustum(); private m = new THREE.Matrix4(); missing: string[] = [];
  constructor(public quality: Quality) { this.screen = new SeatScreen(quality === 'low' ? 512 : 1024); }
  async load() {
    const max = this.quality === 'low' ? 512 : 2048, sky = this.quality === 'low' ? 2048 : 4096, S = this.scene, warn = (n: string) => (e: unknown) => { this.missing.push(n); console.warn('missing', n, e); return null; };
    const lm = (n: string) => loadTexture(n + '.webp', { max, mips: false }), one = new THREE.DataTexture(new Uint8Array([128, 128, 128, 255]), 1, 1); one.needsUpdate = true;
    const part = async (n: string, lights = 'ab', side: THREE.Side = THREE.FrontSide, low = false, far = false) => { try { const [a, la, lb, lo, fa] = await Promise.all([loadMesh(n), lights.includes('a') ? lm(n + '_a') : undefined, lights.includes('b') ? lm(n + '_b') : undefined, low ? loadMesh(n + '_lo').catch(warn(n + '_lo')) : undefined, far ? loadMesh(n + '_far').catch(warn(n + '_far')) : undefined]); const t = { a: la, b: lb }, m = surface(a, t, side), l = lo && surface(lo, t, side), r = fa && surface(fa, t, side, true); if (/eco|prem/.test(n)) for (const x of [m, l, r]) if (x) x.uniforms.uLift = COOL_LIFT; if (/^seat/.test(n)) for (const x of [m, l, r]) x?.uniforms.uFloor.value.set(0.30, 0.05); if (/^(div|gal|lav)/.test(n)) for (const x of [m, l, r]) x?.uniforms.uFloor.value.set(/eco/.test(n) ? 0.55 : 0.35, 0.75); if (n.startsWith('wall')) for (const x of [m, l, r]) if (x) x.uniforms.uClip = WALL_CLIP; return { a, m, lo: lo && { asset: lo, mat: l! }, far: fa && { asset: fa, mat: r! } }; } catch (e) { if (/^(wall|floor|seat|suite)/.test(n)) throw e; warn(n)(e); return null; } };
    type P = Awaited<ReturnType<typeof part>>; const put = (p: P, l: THREE.Matrix4[], from = 3.8, roof = false, farFrom = 13) => { if (!p) return; for (const mir of [false, true]) { const c = new Crowd(p.a, p.m, l, mir, [...(p.lo ? [{ ...p.lo, from }] : []), ...(p.far ? [{ ...p.far, from: farFrom }] : [])]); if (roof) { this.roof.add(c.group); this.roofCrowds.push(c); } else { S.add(c.group); this.crowds.push(c); } } };
    const single = (p: P, l: THREE.Matrix4[]) => { if (!p) return; const c = new Crowd(p.a, p.m, l, false, [...(p.lo ? [{ ...p.lo, from: 2.3 }] : []), ...(p.far ? [{ ...p.far, from: p.lo ? 6.5 : 13, open: 30 }] : [])]); S.add(c.group); this.crowds.push(c); };
    const D = THREE.DoubleSide, q = Math.min(4, this.quality === 'low' ? 2 : 4);
    const [detail, dome, band, top, wisp] = await Promise.all([loadDetail(), loadTexture('sky_dome.webp', { wrapX: true, max: sky }).catch(warn('sky_dome')), loadTexture('sky_band.webp', { wrapX: true, max: this.quality === 'low' ? 4096 : 8192, mips: false }).catch(warn('sky_band')), loadTexture('sky_top.webp', { wrap: true, max: sky, aniso: q }).catch(warn('sky_top')), loadTexture('sky_wisp.webp', { wrap: true, max: 1024 }).catch(warn('sky_wisp'))]); const none = new THREE.DataTexture(new Uint8Array(4), 1, 1); none.needsUpdate = true; G.uWisp.value = wisp ?? none;
    G.uDetail.value = detail; G.uDome.value = dome ?? one; G.uBand.value = band ?? dome ?? one; G.uTop.value = top ?? one;
    this.sky = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.skyMat); this.sky.frustumCulled = false; this.sky.renderOrder = -10; S.add(this.sky);
    await Promise.all([
      part('wall_biz', 'ab', D, true, true).then(p => put(p, bays(WARM), 5, false, 24)), part('wall_eco', 'ab', D, true, true).then(p => put(p, bays(COOL), 5, false, 24)), part('floor_biz', 'ab', D).then(p => put(p, plainFloor([21.0, 30.7], usedFloor))), part('floor_eco', 'ab', D).then(p => put(p, plainFloor([-28.9, 21.0], usedFloor))), ...(['biz', 'prem', 'eco'] as const).map(k => part('row_' + k, 'ab', D).then(p => put(p, list(rows(k))))),
      part('roof_biz', 'a', D, true).then(p => put(p, roofs(WARM), 5, true)), part('roof_eco', 'a', D, true).then(p => put(p, roofs(COOL), 5, true)),
      part('suite_w', 'ab', D, true, true).then(p => { put(p, list(rows('biz')), 7, false, 45); if (p) this.addScreens(screens('suite_w', p.a.head)); }), part('suite_c', 'ab', D, true, true).then(p => { put(p, list(rows('biz')), 6, false, 45); if (p) this.addScreens(screens('suite_c', p.a.head)); }),
      part('seat_eco', 'ab', D, true, true).then(p => { single(p, list(rows('eco'), [-1.965, 0, 1.965])); if (p) this.addScreens(screens('eco', p.a.head)); }), part('seat_prem2', 'ab', D, true, true).then(p => { single(p, list(rows('prem'), [-2.1, 2.1])); if (p) this.addScreens(screens('prem2', p.a.head)); }), part('seat_prem3', 'ab', D, true, true).then(p => { single(p, list(rows('prem'))); if (p) this.addScreens(screens('prem3', p.a.head)); }),
      ...(['biz', 'eco'] as const).flatMap(k => [part('div_' + k, 'ab', D, false, true).then(p => single(p, list(DIV[k]))), part('divtop_' + k, 'a', D).then(p => { if (!p) return; const c = new Crowd(p.a, p.m, list(DIV[k]), false); this.roof.add(c.group); this.roofCrowds.push(c); }), part('galley_' + k, 'ab', D, false, true).then(p => single(p, list(GAL[k]))), part('lav_' + k, 'ab', D, false, true).then(p => put(p, list(LAV[k]))), loadMesh('shade_' + k).then(a => { const t = new THREE.DataTexture(new Uint8Array([176, 173, 168, 255]), 1, 1); t.needsUpdate = true; const t2 = new THREE.DataTexture(new Uint8Array([120, 120, 120, 255]), 1, 1); t2.needsUpdate = true; const c = new Crowd(a, surface(a, { a: t, b: t2 }), shades(k === 'biz' ? WARM : COOL, SEATS.filter(s => s.window && s.z > 0 && ['4K', '52K', '1K', '30A'].includes(s.id)).flatMap(s => [s.eye[0] + 0.3, s.eye[0] + 0.62])), false); S.add(c.group); this.crowds.push(c); }).catch(warn('shade'))]),
      ...EXT.map(n => this.shell(n, true)), loadMesh('ext_roof').then(a => this.cover(a)),
    ]);
    for (const [x, c, s] of [[30.72, '#8a7a63', 1], [-28.95, '#8f969d', -1]] as const) { const o = new THREE.Mesh(new THREE.PlaneGeometry(5.9, 2.7), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); o.position.set(x, 1.3, 0); o.rotation.y = -s * Math.PI / 2; this.ends.add(o); } S.add(this.ends); // closes both ends of the cabin, only while seated
    { const g = new THREE.InstancedMesh(new THREE.BoxGeometry(1.03, 0.03, 1.05), new THREE.MeshBasicMaterial({ color: '#d9d5cc' }), 40); let i = 0; for (const x of [...LAV.biz, ...LAV.eco]) for (const s of [1, -1]) g.setMatrixAt(i++, new THREE.Matrix4().makeTranslation(x + 0.49, 1.708, s * 2.0)); g.count = i; g.frustumCulled = false; this.caps.add(g); S.add(this.caps); } // plain lids on the lavatories while the roof is off
    this.lamp = lamps(); S.add(this.lamp, this.roof); this.marking();
  }
  /** the outer roof in sections. lid 0 = closed, 1 = open: the sections rise one after the other, from the nose to the tail */
  lid = 0; private lamp!: THREE.Object3D; private lids: THREE.Mesh[] = [];
  private cover(a: Asset) { const x0 = a.min.x - 0.01, x1 = a.min.x + a.size.x + 0.01, w = (x1 - x0) / LIDS; for (let i = 0; i < LIDS; i++) { const o = new THREE.Mesh(a.geometry, lidSurface(a, x1 - (i + 1) * w, x1 - i * w)); o.frustumCulled = false; o.renderOrder = 5; this.lids.push(o); this.scene.add(o); } }
  private moveLids() { this.lids.forEach((o, i) => { const t = THREE.MathUtils.clamp(this.lid * (1 + (LIDS - 1) * 0.16) - i * 0.16, 0, 1), e = t * t * (3 - 2 * t), m = o.material as THREE.ShaderMaterial, al = 1 - THREE.MathUtils.smoothstep(t, 0.45, 0.98); o.visible = al > 0.004; o.position.y = e * 10; m.uniforms.uAlpha.value = al; const see = al < 0.999; if (m.transparent !== see) { m.transparent = see; m.depthWrite = !see; } }); }
  /** outside parts: the light ones come first, the detailed ones arrive after the first view */
  private async shell(n: string, light: boolean) {
    try { const a = await loadMesh('ext_' + n + (light ? '_lo' : '')), g = new THREE.Group(), m = surface(a, undefined, THREE.DoubleSide), at = n === 'engine' ? ((a.head.place?.[0] as number[]) ?? [9.2, -2.42, 9.6]) : [0, 0, 0]; for (const k of n === 'engine' ? [1, -1] : [1]) { const o = new THREE.Mesh(a.geometry, m); o.position.set(at[0], at[1], at[2] * k); o.frustumCulled = false; g.add(o); } if (light) { this.scene.add(g); this.outer.push({ o: g, n, light }); } else this.waiting.push({ o: g, n, light }); }
    catch (e) { this.missing.push(n); console.warn('missing', n, e); }
  }
  private waiting: { o: THREE.Object3D; n: string; light: boolean }[] = [];
  async rest() { for (const n of EXT) await this.shell(n, false); }
  /** sends one late part to the graphics chip while nothing is moving, then shows it */
  settle(gl: THREE.WebGLRenderer, cam: THREE.Camera, to: THREE.WebGLRenderTarget) { const x = this.waiting.shift(); if (!x) return; const s = new THREE.Scene(); s.add(x.o); gl.setRenderTarget(to); gl.render(s, cam); gl.setRenderTarget(null); this.scene.add(x.o); this.outer.push(x); }
  private addScreens(l: THREE.Matrix4[]) { const o = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), screenMaterial(this.screen.texture), l.length); l.forEach((m, i) => o.setMatrixAt(i, m)); o.frustumCulled = false; this.scene.add(o); }
  /** small marks above the seats in the view from above: free, taken, chosen */
  private marking() {
    const mat = (alpha: number) => new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: { uA: { value: alpha }, uC: { value: new THREE.Color('#ffd98a') } }, vertexShader: 'varying vec2 vU; void main(){ vU = uv * 2. - 1.; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 vU; uniform float uA; uniform vec3 uC; void main(){ vec2 q = abs(vU); float d = pow(pow(q.x, 5.) + pow(q.y, 5.), .2); float e = fwidth(d); float ring = smoothstep(.98, .98 - e * 1.5, d) * smoothstep(.86 - e, .86, d); float fill = smoothstep(.98, .97 - e, d) * .22; gl_FragColor = vec4(uC * 2.2, (ring + fill) * uA); }' });
    this.hover = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), mat(0)); this.hover.renderOrder = 20; this.scene.add(this.hover); this.glow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), mat(0)); this.glow.renderOrder = 19; this.scene.add(this.glow);
    const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: { uA: { value: 0 } }, vertexShader: 'varying vec2 vU; void main(){ vU = uv * 2. - 1.; gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 vU; uniform float uA; void main(){ vec2 q = abs(vU); float d = pow(pow(q.x, 5.) + pow(q.y, 5.), .2), e = fwidth(d); float a = smoothstep(.98, .97 - e, d) * .60; float x = min(abs(vU.x - vU.y), abs(vU.x + vU.y)); float c = smoothstep(.13 + e, .13, x) * step(d, .55); gl_FragColor = vec4(mix(vec3(.012, .018, .03), vec3(.75), c), max(a, c * .75) * uA); }' }), SEATS.length); m.frustumCulled = false; m.renderOrder = 18; this.taken = m; this.scene.add(m); this.refresh();
  }
  /** another flight or a new booking: other taken seats, other text on the screens */
  refresh() {
    const m = this.taken, t = SEATS.filter(s => s.taken);
    t.forEach((s, i) => { const b = s.cabin === 'biz'; m.setMatrixAt(i, new THREE.Matrix4().makeScale(b ? 1.2 : 0.7, 1, b ? 0.95 : s.cabin === 'prem' ? 0.58 : 0.49).setPosition(s.x + (b ? 0.42 : 0.2), 1.25, s.z)); }); m.count = t.length; m.instanceMatrix.needsUpdate = true; this.far.draw(0); this.screen.draw(0);
  }
  light(o: THREE.Mesh, seatId: string | null) { const s = seatId ? SEATS.find(q => q.id === seatId) : null; (o.material as THREE.ShaderMaterial).uniforms.uA.value = s ? 1 : 0; if (s) { o.position.set(s.x + (s.cabin === 'biz' ? 0.42 : 0.2), 1.25, s.z); o.scale.set(s.cabin === 'biz' ? 1.35 : 0.76, 1, s.cabin === 'biz' ? 1.0 : s.cabin === 'prem' ? 0.62 : 0.53); } }
  /** crosses on the taken seats, only in a cabin seen from above */
  private taken!: THREE.InstancedMesh; private shown = 0; showTaken = false;
  update(cam: THREE.PerspectiveCamera, t: number, seated: boolean) {
    this.shown += ((this.showTaken ? 1 : 0) - this.shown) * 0.14; (this.taken.material as THREE.ShaderMaterial).uniforms.uA.value = this.shown; this.taken.visible = this.shown > 0.01;
    G.uTime.value = t; G.uDrift.value = t; this.screen.tick(t); this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); this.f.setFromProjectionMatrix(this.m);
    this.moveLids(); const eye = cam.position; this.lamp.visible = eye.y < 9 && eye.x > 17; Crowd.open = G.uDay.value > .5; for (const c of this.crowds) c.update(this.f, eye); this.roof.visible = G.uClip.value > 1.75; WALL_CLIP.value = G.uClip.value - 0.12; const inside = G.uDay.value < .5 && eye.y < 2.2; this.ends.visible = inside; this.caps.visible = !this.roof.visible; for (const x of this.outer) { const light = (eye.y > 16 && this.lid >= 1) || (inside && x.n === 'engine'); x.o.visible = (x.light === light || (x.light && !this.outer.some(y => y.n === x.n && !y.light))) && !(inside && (x.n === 'hull' || x.n === 'tail')); } if (this.roof.visible) for (const c of this.roofCrowds) c.update(this.f, eye);
    const u = this.skyMat.uniforms; (u.uInv.value as THREE.Matrix4).copy(this.m).invert(); (u.uCam.value as THREE.Vector3).copy(eye);
  }
}

import * as THREE from 'three';
import { CABINS, CabinId, SEATS, Seat } from '../cabins';
import { G } from './materials';
/** Where the camera is and how it moves. Views: home (whole plane, roof on), plane (roof open), one cabin from above, one seat. */
export type View = { kind: 'home' } | { kind: 'plane' } | { kind: 'cabin'; cabin: CabinId } | { kind: 'seat'; seat: Seat };
interface Pose { p: THREE.Vector3; q: THREE.Quaternion; fov: number }
interface Key extends Pose { t: number }
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, ease = (t: number) => t * t * t * (t * (6 * t - 15) + 10), soft = (t: number) => t * t * (3 - 2 * t);
const facing = (dir: THREE.Vector3, up: THREE.Vector3) => new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(V(0, 0, 0), dir, up));
export const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
export class Rig {
  cam = new THREE.PerspectiveCamera(40, 1, 0.04, 900); view: View = { kind: 'plane' }; aspect = 1.6; busy = false; speed = 0;
  /** seated look: yaw 0 = to the nose, positive = right */ yaw = 0; pitch = 0; zoom = 0; private ty = 0; private tp = 0; private tz = 0;
  /** view from above: tilt from straight down, turn */ tilt = 0; turn = 0; near = 1; private tt = 0; private tu = 0; private tn = 1;
  private keys: Key[] = []; private time = 0; private last = V(0, 0, 0); private roof = { from: 0, to: 0, a: 0, b: 1, close: false }; day = 1; private start: Pose | null = null; reduced = false; onArrive = () => {};
  /** outer roof: 0 closed, 1 open */ lid = 0; private lidFrom = 0; private lidTo = 0;
  get portrait() { return this.aspect < 0.85; }
  private over(v: View): { t: THREE.Vector3; d: number; fov: number } {
    const [a, b] = v.kind === 'cabin' ? CABINS.find(c => c.id === v.cabin)!.view : [-37.6, 36.6], len = (b - a) * (v.kind === 'cabin' ? 1.10 : 1.045), wide = v.kind === 'cabin' ? 6.6 : 66, fov = 34, k = 2 * Math.tan(THREE.MathUtils.degToRad(fov / 2));
    const h = this.portrait ? Math.max(len / k, wide * (v.kind === 'cabin' ? 1 : 0.62) / (k * this.aspect)) : Math.max(len / (k * this.aspect), wide * (v.kind === 'cabin' ? 1.25 : 0.42) / k); const room = v.kind === 'cabin' ? 0.66 : 0.72, d = this.portrait ? h / room : h; const bar = this.portrait || v.kind === 'home' ? 0 : v.kind === 'cabin' ? 0.07 : 0.035, D = d * (1 + bar * 1.6); return { t: V((a + b) / 2 - (this.portrait ? d * k * (1 - room) * 0.42 : 0), 0.5, D * k * bar), d: D, fov }; // a phone held upright keeps the lower part free for the buttons
  }
  private abovePose(v: View, tilt = 0, turn = 0, near = 1): Pose {
    turn += v.kind === 'cabin' && v.cabin === 'biz' && !this.portrait ? -0.14 : 0; const o = this.over(v), up0 = this.portrait ? V(1, 0, 0) : V(0, 0, -1), side = V(0, 1, 0).cross(up0).negate(); // tilt leans the camera towards the bottom of the picture
    const back = V(0, 1, 0).applyAxisAngle(side, tilt).applyAxisAngle(V(0, 1, 0), turn), up = up0.clone().applyAxisAngle(side, tilt).applyAxisAngle(V(0, 1, 0), turn); return { p: o.t.clone().addScaledVector(back, o.d * near), q: facing(back.clone().negate(), up), fov: o.fov };
  }
  private seatPose(s: Seat, yaw: number, pitch: number, zoom: number): Pose {
    const d = V(Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch), Math.sin(yaw) * Math.cos(pitch)), wide = this.portrait ? 76 : s.cabin === 'biz' ? 65 : 58; // the head turns on the neck
    const side = Math.sin(yaw), p = V(...s.eye).add(V(Math.cos(yaw) * 0.07 - 0.07, 0, side * 0.07)); if (zoom > 0 && s.window && side * Math.sign(s.z) > 0) p.addScaledVector(V(d.x, d.y, d.z), (s.cabin === 'biz' ? 0.18 : -0.10) * soft(zoom)).add(V(s.cabin === 'biz' ? 0 : 0.12 * soft(zoom), 0, 0)); return { p, q: facing(d, V(0, 1, 0)), fov: THREE.MathUtils.lerp(wide, s.cabin === 'biz' ? (this.portrait ? 40 : 27) : this.portrait ? 54 : 38, soft(zoom)) };
  }
  static firstLook(s: Seat) { return { yaw: s.cabin === 'biz' ? (s.z > 0 ? 0.80 : -0.73) * (Math.abs(s.z) > 1 ? 1 : -0.6) : s.window ? Math.sign(s.z) * 0.07 : 0, pitch: s.cabin === 'biz' ? -0.13 : -0.17 }; }
  /** look straight out of the nearest window */
  windowLook(s: Seat) { const k = Math.round((s.eye[0] + 0.12) / 0.635) * 0.635; let dz = 0, dx = 0, yaw = Math.sign(s.z) * 1.2; for (let i = 0; i < 4; i++) { const q = this.seatPose(s, yaw, 0, 1).p; dz = Math.sign(s.z) * 2.86 - q.z; dx = k - q.x; yaw = Math.atan2(dz, dx); } return { yaw: Math.atan2(dz, dx) - (s.cabin === 'biz' ? 0 : 0.12 * Math.sign(s.z)), pitch: Math.atan2(1.16 - s.eye[1], Math.hypot(dx, dz)) }; }
  toWindow() { if (this.view.kind !== 'seat' || this.busy) return; const l = this.windowLook(this.view.seat); this.ty = l.yaw; this.tp = l.pitch; this.tz = 1; }
  toSeat() { if (this.view.kind !== 'seat') return; const l = Rig.firstLook(this.view.seat); this.ty = l.yaw; this.tp = l.pitch; this.tz = 0; }
  get zoomed() { return this.tz > 0.5; }
  look(yaw: number, pitch: number) { this.ty = yaw; this.tp = pitch; }
  drag(dx: number, dy: number) {
    if (this.busy) return; if (this.view.kind === 'seat') { const k = this.cam.fov / 56 * 0.0036, side = this.view.seat.window ? Math.sign(this.view.seat.z) : 0; this.ty = clamp(this.ty - dx * k, side > 0 ? -1.9 : side < 0 ? -1.75 : -1.8, side < 0 ? 1.9 : 1.75); this.tp = clamp(this.tp + dy * k, -0.85, 0.7); }
    else { this.tu = clamp(this.tu - dx * 0.004, -1.6, 1.6); this.tt = clamp(this.tt - dy * 0.004, 0, 1.12); }
  }
  wheel(d: number) { if (this.busy) return; if (this.view.kind === 'seat') { this.tz = clamp(this.tz - d * 0.0012, 0, 1); if (d < 0 && this.view.seat.window) { const w = this.windowLook(this.view.seat), k = Math.abs(w.yaw - this.ty) < 1.35 ? 0.35 : 0; this.ty += (w.yaw - this.ty) * k; this.tp += (w.pitch - this.tp) * k; } } else this.tn = clamp(this.tn * Math.exp(d * 0.0009), 0.42, 1.2); }
  private now(): Pose { return { p: this.cam.position.clone(), q: this.cam.quaternion.clone(), fov: this.cam.fov }; }
  jump(v: View) { this.view = v; this.busy = false; this.reset(v); this.lid = this.lidFrom = this.lidTo = v.kind === 'home' ? 0 : 1; this.day = v.kind === 'seat' ? 0 : 1; this.apply(v.kind === 'seat' ? this.seatPose(v.seat, this.yaw, this.pitch, 0) : this.abovePose(v, this.tilt, this.turn, this.near)); this.last.copy(this.cam.position); this.light(); }
  private reset(v: View) { this.tilt = this.tt = this.turn = this.tu = 0; this.near = this.tn = 1; this.zoom = this.tz = 0; if (v.kind === 'home') { this.tilt = this.tt = this.portrait ? 0.50 : 0.96; this.turn = this.tu = this.portrait ? 0.16 : 0.36; this.near = this.tn = this.portrait ? 0.98 : 1.12; } if (v.kind === 'seat') { const l = Rig.firstLook(v.seat); this.yaw = this.ty = l.yaw; this.pitch = this.tp = l.pitch; } }
  go(v: View) {
    if (this.reduced) { this.jump(v); this.onArrive(); return; }
    const a = this.now(), from = this.view; this.lidFrom = this.lid; this.lidTo = v.kind === 'home' ? 0 : 1; const k: Key[] = [{ ...a, t: 0 }]; let t = 0; this.reset(v); const add = (dt: number, p: Pose) => k.push({ ...p, t: t += dt });
    const down = this.abovePose({ kind: 'plane' }).q; this.roof = { from: this.day, to: v.kind === 'seat' ? 0 : 1, a: 0, b: 0.3, close: v.kind === 'seat' };
    if (from.kind === 'seat') { const s = from.seat; add(0.42, { p: V(s.eye[0] - 0.55, 3.0, s.eye[2] * 0.9), q: a.q.clone().slerp(down, 0.34), fov: 56 }); add(0.5, { p: V(s.eye[0] - 0.2, 9.5, s.eye[2] * 0.4), q: down, fov: 46 }); }
    if (v.kind === 'seat') {
      const s = v.seat, x = s.eye[0], z = s.eye[2], from0 = k[k.length - 1].p, gap = Math.abs(from0.x - x), l = Rig.firstLook(s), ahead = (yaw: number, p: number) => this.seatPose(s, yaw, p, 0).q;
      if (from.kind === 'seat') { const h = clamp(9 + gap * 0.42, 9, 30); if (gap > 4) add(0.35 + Math.min(gap / 60, 0.7), { p: V((from0.x + x) / 2, h, 0), q: down, fov: 40 }); }
      add(from.kind === 'plane' ? 1.25 : 0.75, { p: V(x - 1.1, 10, z * 0.4), q: down, fov: 46 }); add(0.62, { p: V(x - 1.75, 2.75, z * 0.93), q: ahead(0, -0.42), fov: 58 }); add(0.62, this.seatPose(s, l.yaw, l.pitch, 0));
    } else add(from.kind === 'home' ? 3.1 : v.kind === 'home' ? 2.3 : from.kind === 'seat' ? 1.15 : 1.35, this.abovePose(v, this.tilt, this.turn, this.near));
    this.keys = k; this.time = 0; this.view = v; this.busy = true; if (v.kind === 'seat') { this.roof.a = t - 0.42; this.roof.b = t - 0.02; if (this.day < 1) this.roof.from = 1; }
  }
  /** smooth path through the keys: speeds are matched at every key, so nothing jumps */
  private sample(t: number): Pose {
    const k = this.keys; let i = 0; while (i < k.length - 2 && t > k[i + 1].t) i++; const a = k[i], b = k[i + 1], h = b.t - a.t, u = clamp((t - a.t) / h, 0, 1), vel = (j: number) => { if (j === 0 || j === k.length - 1) return V(0, 0, 0); const d0 = k[j].p.clone().sub(k[j - 1].p).divideScalar(k[j].t - k[j - 1].t), d1 = k[j + 1].p.clone().sub(k[j].p).divideScalar(k[j + 1].t - k[j].t); const m = (x: number, y: number) => x * y <= 0 ? 0 : 2 * x * y / (x + y); return V(m(d0.x, d1.x), m(d0.y, d1.y), m(d0.z, d1.z)); };
    const m0 = vel(i), m1 = vel(i + 1), u2 = u * u, u3 = u2 * u, p = a.p.clone().multiplyScalar(2 * u3 - 3 * u2 + 1).addScaledVector(m0, (u3 - 2 * u2 + u) * h).addScaledVector(b.p, -2 * u3 + 3 * u2).addScaledVector(m1, (u3 - u2) * h);
    // turn: blend of the slerps on both sides of each key keeps the rotation speed even
    const at = (tt: number) => { let j = 0; while (j < k.length - 2 && tt > k[j + 1].t) j++; const A = k[j], B = k[j + 1]; let f = clamp((tt - A.t) / (B.t - A.t), 0, 1); const e0 = j === 0, e1 = j === k.length - 2; if (e0 && e1) f = soft(f); else if (e0) f = f * f * (2 - f); else if (e1) f = 1 - (1 - f) * (1 - f) * (1 + f); return A.q.clone().slerp(B.q, f); }; const w = 0.17, q = at(t); let n = 1; for (const o of [-1, -0.66, -0.33, 0.33, 0.66, 1]) { n++; q.slerp(at(t + o * Math.min(w, t, k[k.length - 1].t - t)), 1 / n); }
    return { p, q, fov: THREE.MathUtils.lerp(a.fov, b.fov, soft(u)) };
  }
  private apply(o: Pose) { this.cam.position.copy(o.p); this.cam.quaternion.copy(o.q); this.cam.fov = o.fov; this.cam.aspect = this.aspect; this.cam.near = o.p.y > 6 ? 1.5 : 0.04; this.cam.updateProjectionMatrix(); this.cam.updateMatrixWorld(true); }
  private light() { const d = this.day; G.uDay.value = d; G.uClip.value = d > 0.02 ? 1.722 + (1 - clamp(d * 1.6, 0, 1)) * 1.5 : 9; G.uHigh.value = soft(clamp((this.cam.position.y - 2.2) / 7, 0, 1)); }
  update(dt: number) {
    if (this.busy) {
      this.time += dt; const end = this.keys[this.keys.length - 1].t, r = this.roof; const e = clamp((this.time - r.a) / (r.b - r.a), 0, 1); if (r.close) { if (r.from < 1 && this.time < r.a) this.day = 1; else this.day = this.time < r.a ? Math.max(this.day, clamp(this.time / 0.3, 0, 1)) : 1 - soft(e); } else this.day = Math.max(this.day, soft(e));
      const out = this.keys[2]?.t ?? 0, wait = this.lidTo < 1 && this.keys.length > 3 ? out + (end - out) * 0.3 : 0.15; // leaving a seat: the roof waits until the camera is outside
      this.lid = this.lidFrom + (this.lidTo - this.lidFrom) * clamp((this.time - wait) / (end - 0.2 - wait), 0, 1);
      this.apply(this.sample(Math.min(this.time, end))); if (this.time >= end) { this.busy = false; this.day = r.to; this.lid = this.lidTo; this.onArrive(); }
    } else {
      const k = 1 - Math.exp(-dt * 6.5), z = 1 - Math.exp(-dt * 5); this.yaw += (this.ty - this.yaw) * k; this.pitch += (this.tp - this.pitch) * k; this.zoom += (this.tz - this.zoom) * z; this.tilt += (this.tt - this.tilt) * k; this.turn += (this.tu - this.turn) * k; this.near += (this.tn - this.near) * k;
      this.apply(this.view.kind === 'seat' ? this.seatPose(this.view.seat, this.yaw, this.pitch, this.zoom) : this.abovePose(this.view, this.tilt, this.turn, this.near));
    }
    this.speed = this.last.distanceTo(this.cam.position) / Math.max(dt, 1e-3); this.last.copy(this.cam.position); this.light();
  }
  /** seat under the pointer when looking from above */
  pick(nx: number, ny: number): Seat | null { const o = this.cam.position, d = V(nx, ny, 0.5).unproject(this.cam).sub(o).normalize(); if (d.y > -0.1) return null; const p = o.clone().addScaledVector(d, (0.75 - o.y) / d.y); let best: Seat | null = null, m = 0.75; for (const s of SEATS) { const e = Math.hypot((s.x + (s.cabin === 'biz' ? 0.4 : 0.25) - p.x) * 0.7, s.z - p.z); if (e < m) { m = e; best = s; } } return best; }
}

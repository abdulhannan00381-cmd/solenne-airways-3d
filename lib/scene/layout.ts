import * as THREE from 'three';
import { BLOCKS } from '../cabins';
import type { Asset } from './assets';
export const WP = 0.635, CY = 0.55, RI = 2.8, WY = 1.16;
/** a set of copies of one asset; near ones use the full mesh, far ones the light one, hidden ones are skipped */
export interface Level { asset: Asset; mat: THREE.Material; from: number; /** distance to use while the roof is off */ open?: number }
/** many copies of one part; copies further away than `from` metres use a lighter mesh */
export class Crowd {
  static open = false;
  group = new THREE.Group(); private levels: { mesh: THREE.InstancedMesh; from: number; open: number; n: number }[]; private s = new THREE.Sphere(); private at: THREE.Vector3[];
  constructor(public asset: Asset, mat: THREE.Material, private list: THREE.Matrix4[], mirror: boolean, light: Level[] = []) {
    this.levels = [{ asset, mat, from: 0 }, ...light].map(l => { const mesh = new THREE.InstancedMesh(l.asset.geometry, l.mat, list.length); mesh.frustumCulled = false; this.group.add(mesh); return { mesh, from: l.from, open: (l as Level).open ?? l.from, n: 0 }; });
    if (mirror) this.group.scale.z = -1; this.group.updateMatrixWorld(true);
    this.at = list.map(m => asset.center.clone().applyMatrix4(m).applyMatrix4(this.group.matrixWorld));
  }
  update(f: THREE.Frustum, eye: THREE.Vector3) {
    for (const l of this.levels) l.n = 0; this.s.radius = this.asset.radius;
    this.list.forEach((m, i) => { this.s.center.copy(this.at[i]); if (!f.intersectsSphere(this.s)) return; const d = eye.distanceTo(this.at[i]); let k = this.levels.length - 1; while (k > 0 && d <= (Crowd.open ? this.levels[k].open : this.levels[k].from)) k--; const l = this.levels[k]; l.mesh.setMatrixAt(l.n++, m); });
    for (const l of this.levels) { l.mesh.count = l.n; l.mesh.visible = l.n > 0; l.mesh.instanceMatrix.needsUpdate = true; }
  }
}
const T = (x: number, y = 0, z = 0) => new THREE.Matrix4().makeTranslation(x, y, z);
const range = (a: number, b: number, step: number) => { const o: number[] = []; for (let k = Math.ceil(a / step); k * step <= b; k++) o.push(k * step); return o; };
export const DOORS = [28.9, 3.9, -9.4, -26.5];
export const rows = (cabin: string) => BLOCKS.filter(b => b.cabin === cabin).flatMap(b => Array.from({ length: b.n }, (_, i) => b.x - i * b.pitch));
export const WARM: [number, number] = [21.05, 30.7], COOL: [number, number] = [-28.9, 21.0];
export const bays = (r: [number, number]) => range(r[0], r[1], WP).map(x => T(x));
export const roofs = (r: [number, number]) => range(r[0], r[1], WP * 2).map(x => T(x));
export const list = (xs: number[], zs: number[] = [0]) => xs.flatMap(x => zs.map(z => T(x, 0, z)));
/** dividers, galleys, lavatories */
export const DIV = { biz: [28.05, 21.2], eco: [17.85, 11.15, 5.95, 3.05, -9.0, -10.3, -22.6] };
export const GAL = { biz: [30.4], eco: [20.7, 5.4, -23.6, -26.2, -9.05] };
export const LAV = { biz: [29.6], eco: [18.4, 19.5, 4.6, -24.4, -25.5, -27.9] };
export const shutHeight = (x: number, right: boolean) => { if (DOORS.some(d => Math.abs(d - x) < 0.75)) return 0.51; const n = Math.sin(x * 91.7 + (right ? 3 : 8)) * 9283.13, f = n - Math.floor(n); return f < 0.2 ? 0.51 : f < 0.3 ? 0.2 : 0.045; };
/** window blinds, one stretched panel per window */
export function shades(r: [number, number], open: number[]) {
  const out: THREE.Matrix4[] = [], q = Math.asin((WY - CY) / RI);
  for (const x of range(r[0], r[1], WP)) for (const s of [1, -1]) {
    const h = s > 0 && open.some(o => Math.abs(o - x) < 0.33) ? 0.045 : shutHeight(x, s > 0), y = WY + 0.262, a = Math.asin((y - CY) / RI), R = RI + 0.095;
    out.push(new THREE.Matrix4().compose(new THREE.Vector3(x, CY + R * Math.sin(a), s * R * Math.cos(a)), new THREE.Quaternion().setFromEuler(new THREE.Euler(-s * q, 0, 0)), new THREE.Vector3(0.92, h, 1)));
  }
  return out;
}
/** picture planes for the seat screens. p = [x, y, sideways] in the asset's own space */
export function screens(kind: 'suite_w' | 'suite_c' | 'eco' | 'prem2' | 'prem3', head: any): THREE.Matrix4[] {
  const c = head.screen, out: THREE.Matrix4[] = [], add = (x: number, z: number, yaw: number) => { const m = new THREE.Matrix4().makeTranslation(x + c.p[0], c.p[1], z).multiply(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(0, yaw, 0))).multiply(new THREE.Matrix4().makeRotationZ(c.tilt)).multiply(new THREE.Matrix4().makeRotationY(-Math.PI / 2)).multiply(new THREE.Matrix4().makeScale(c.w, c.h, 1)); out.push(m); };
  if (kind === 'suite_w' || kind === 'suite_c') for (const x of rows('biz')) for (const s of [1, -1]) add(x, s * (kind === 'suite_w' ? 1.45 + c.p[2] : 0.985 - c.p[2]), c.yaw * s * (kind === 'suite_w' ? 1 : -1));
  else for (const x of rows(kind === 'eco' ? 'eco' : 'prem')) for (const z of kind === 'eco' ? [-1.965, 0, 1.965] : kind === 'prem2' ? [-2.1, 2.1] : [0]) for (let i = 0; i < head.n; i++) add(x, z + (i - (head.n - 1) / 2) * head.width, 0);
  return out;
}

/** plain floor strips between the seat rows, stretched to fit */
export function plainFloor(r: [number, number], used: [number, number][]) {
  const out: THREE.Matrix4[] = [], cut = used.filter(u => u[1] > r[0] && u[0] < r[1]).sort((a, b) => a[0] - b[0]); let x = r[0]; const add = (a: number, b: number) => { if (b - a > 0.002) out.push(new THREE.Matrix4().makeTranslation((a + b) / 2, 0, 0).multiply(new THREE.Matrix4().makeScale((b - a) / WP, 1, 1))); };
  for (const u of cut) { add(x, u[0]); x = Math.max(x, u[1]); } add(x, r[1]); return out;
}
export const FLOOR = { biz: [-0.36, 1.29], prem: [-0.30, 0.68], eco: [-0.30, 0.50] } as const;
export const usedFloor = (['biz', 'prem', 'eco'] as const).flatMap(k => rows(k).map(x => [x + FLOOR[k][0], x + FLOOR[k][1]] as [number, number]));

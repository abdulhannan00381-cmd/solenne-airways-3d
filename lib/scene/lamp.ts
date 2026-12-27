import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { rows } from './layout';
import { G } from './materials';

/** reading lamp and handset on the wood panel beside every wall suite. local z points out of the panel */
const paint = (g: THREE.BufferGeometry, hex: string, shine: number, x = 0, y = 0, z = 0) => {
  const n = g.index ? g.toNonIndexed() : g, c = new THREE.Color(hex), k = n.attributes.position.count, a = new Float32Array(k * 4);
  for (let i = 0; i < k; i++) a.set([c.r, c.g, c.b, shine], i * 4);
  n.setAttribute('tint', new THREE.BufferAttribute(a, 4)); n.deleteAttribute('uv'); return n.translate(x, y, z);
};
function pieces() {
  const brass = '#c2a277', dark = '#2c2824', round = (r: number, h: number) => new THREE.CylinderGeometry(r, r, h, 32).rotateX(Math.PI / 2);
  const profile = ([[0, 0.046], [0.013, 0.046], [0.0175, 0.042], [0.0195, 0.034], [0.0225, -0.030], [0.0235, -0.036], [0.0215, -0.036], [0.0195, -0.030], [0, -0.028]] as const).map(p => new THREE.Vector2(p[0], p[1]));
  const head = paint(new THREE.LatheGeometry(profile, 36), brass, 1), glow = paint(new THREE.CircleGeometry(0.0185, 28).rotateX(Math.PI / 2), '#fff0cf', 2, 0, -0.0305, 0);
  const lamp = mergeGeometries([head, glow])!.rotateX(-0.45).rotateZ(-0.5).translate(0, 0.004, 0.052);
  const box = (w: number, h: number, d: number, r: number, fine = true) => { const s = new THREE.Shape(), a = w / 2 - r, b = h / 2 - r; s.absarc(a, b, r, 0, Math.PI / 2); s.absarc(-a, b, r, Math.PI / 2, Math.PI); s.absarc(-a, -b, r, Math.PI, Math.PI * 1.5); s.absarc(a, -b, r, Math.PI * 1.5, Math.PI * 2); return new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: fine, bevelSize: 0.002, bevelThickness: 0.002, bevelSegments: 2, curveSegments: fine ? 5 : 2 }); };
  const keys = [0, 1, 2, 3].flatMap(j => [-1, 0, 1].map(i => paint(box(0.0065, 0.0055, 0.0006, 0.0018, false), '#8d8880', 0.3, i * 0.0095, -0.111 - j * 0.0105, 0.0165)));
  return mergeGeometries([paint(round(0.021, 0.008), brass, 1, 0, 0.004, 0.004), paint(round(0.006, 0.04), brass, 1, 0, 0.004, 0.026), lamp, paint(box(0.044, 0.112, 0.004, 0.011), brass, 1, 0, -0.112, 0), paint(box(0.034, 0.098, 0.010, 0.009), dark, 0.5, 0, -0.112, 0.004), paint(box(0.025, 0.020, 0.0006, 0.002), '#2f6ea6', 0.3, 0, -0.084, 0.0165), ...keys])!;
}
export function lamps() {
  const mat = new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { uDay: G.uDay },
    vertexShader: 'attribute vec4 tint; varying vec4 vT; varying vec3 vN, vP; void main(){ vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vP = w.xyz; vN = mat3(instanceMatrix) * normal; vT = tint; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform float uDay; varying vec4 vT; varying vec3 vN, vP;
      void main(){ vec3 N = normalize(vN), V = normalize(cameraPosition - vP); if (dot(N, V) < 0.) N = -N; vec3 R = reflect(-V, N); if (vT.a > 1.5) { gl_FragColor = vec4(vT.rgb * mix(2.2, 1.1, uDay), 1.); return; }
        vec3 room = mix(vec3(.10, .085, .07), vec3(1.0, .94, .84), smoothstep(-.35, .55, R.y)); room += vec3(1.5, 1.35, 1.1) * exp(-pow((R.y - .72) / .10, 2.)); // cabin seen in the metal: dark floor, cream wall, bright light strip
        float up = N.y * .5 + .5, f = pow(1. - max(dot(N, V), 0.), 5.); vec3 soft = vT.rgb * mix(vec3(.24, .21, .17), vec3(.78, .73, .64), up); vec3 metal = room * mix(vT.rgb * .95, vec3(1.), f);
        gl_FragColor = vec4(vT.a > .9 ? mix(soft, metal, .72) : soft + room * (.03 + .25 * f), 1.); }` });
  const xs = rows('biz'), o = new THREE.InstancedMesh(pieces(), mat, xs.length * 2), e = new THREE.Object3D(); let i = 0;
  for (const x of xs) for (const s of [1, -1]) { e.position.set(x + 0.135, 1.095, s * 2.485); e.rotation.set(0, Math.atan2(-0.3, -0.96 * s), 0); e.updateMatrix(); o.setMatrixAt(i++, e.matrix); }
  o.frustumCulled = false; return o;
}

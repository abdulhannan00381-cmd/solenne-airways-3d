import * as THREE from 'three';
import type { Asset } from './assets';
/** values shared by every material */
export const G = {
  uDay: { value: 1 }, uClip: { value: 9 }, uTime: { value: 0 }, uDetail: { value: null as THREE.Texture | null }, uDome: { value: null as THREE.Texture | null }, uBand: { value: null as THREE.Texture | null }, uTop: { value: null as THREE.Texture | null }, uWisp: { value: null as THREE.Texture | null }, uHigh: { value: 1 }, uDrift: { value: 0 },
  uSun: { value: new THREE.Vector3(-0.66, 0.50, -0.56).normalize() }, uSunCol: { value: new THREE.Vector3(1.75, 1.36, 0.94) }, uSkyCol: { value: new THREE.Vector3(0.20, 0.27, 0.40) }, uBounce: { value: new THREE.Vector3(0.34, 0.29, 0.24) }, uLift: { value: new THREE.Vector3(0.245, 0.233, 0.214) },
};
const vertex = /* glsl */`
precision highp float;
attribute vec2 uv0; attribute vec2 uv1; attribute vec4 mat;
#ifndef USE_COLOR
attribute vec4 color;
#endif
uniform vec3 uMin, uSize; varying vec3 vP, vN; varying vec2 vU, vL; varying vec3 vC; varying float vAO; flat varying vec4 vM; flat varying vec3 vAx;
#ifdef LID
varying float vX;
#endif
void main() {
  vec4 p = vec4(uMin + position.xyz * uSize, 1.);
  #ifdef LID
    vX = p.x;
  #endif
  vec3 n = normal;
  #ifdef USE_INSTANCING
    p = instanceMatrix * p; n = mat3(instanceMatrix) * n;
  #endif
  p = modelMatrix * p; vP = p.xyz; vN = mat3(modelMatrix) * n; vU = uv0; vL = vec2(uv1.x, 1. - uv1.y); vC = color.rgb * color.rgb * (color.rgb * .305 + .682) + color.rgb * .0125; vAO = color.a; vM = mat; vAx = normal;
  gl_Position = projectionMatrix * viewMatrix * p;
}`;
const common = /* glsl */`
precision highp float; precision highp sampler2DArray;
varying vec3 vP, vN; varying vec2 vU, vL; varying vec3 vC; varying float vAO; flat varying vec4 vM; flat varying vec3 vAx;
uniform float uDay, uClip, uTime; uniform vec2 uFloor; uniform sampler2DArray uDetail; uniform sampler2D uLA, uLB, uDome; uniform vec3 uSun, uSunCol, uSkyCol, uBounce, uLift;
vec2 equi(vec3 d) { return vec2(atan(d.z, d.x) / 6.2831853 + .5, acos(clamp(d.y, -1., 1.)) / 3.14159265); }
vec3 sky(vec3 d, float lod) { return pow(textureLod(uDome, equi(d), lod).rgb, vec3(2.2)); }
float D(float nh, float a) { float a2 = a * a, k = nh * nh * (a2 - 1.) + 1.; return a2 / (3.14159 * k * k); }`;
const cabinFrag = common + /* glsl */`
float gl(float d, float w) { return exp(-d * d / (w * w)); }
vec3 seated(vec3 p, vec3 r, float ro) {
  vec3 c = mix(vec3(.15, .12, .095), vec3(.62, .52, .40), smoothstep(-.5, .5, r.y)); float w = .035 + ro * .5, k = .035 / w;
  if (r.y > .02) { float t = (2.40 - p.y) / r.y; vec3 q = p + r * t; float z = abs(q.z); c += vec3(3.6, 2.7, 1.75) * k * (gl(z - 1.45, w) + gl(z - .95, w) + .8 * gl(z - 1.78, w) + .5 * gl(z - .62, w)) * exp(-t * .12); }
  if (abs(r.z) > .02) { float t = (sign(r.z) * 2.8 - p.z) / r.z; vec3 q = p + r * t; float u = q.x / .635, fx = abs(fract(u + .5) - .5) * .635; c += vec3(1.5, 1.9, 2.5) * exp(-t * .10) * mix(smoothstep(.16 + w, .16 - w * .6, fx), .45, smoothstep(.15, .6, fwidth(u))) * smoothstep(.24 + w, .24 - w * .6, abs(q.y - 1.16)) * .7 / (1. + ro * 5.); }
  return c * (uLift.b > uLift.r ? vec3(.66, .84, 1.12) : vec3(.8)); // cool light in economy
}
void main() {
  if (vP.y > uClip) discard;
  vec3 N = normalize(vN), V = normalize(cameraPosition - vP); if (!gl_FrontFacing) N = -N;
  float ro = vM.y / 255., me = vM.z / 255., em = vM.w / 255.; vec3 alb = vC;
  vec4 d = vec4(.5, .5, .5, 0.); int L = int(vM.x + .5); vec2 uv = vU * (L == 1 ? 1.3 : L == 2 ? 3.4 : L == 3 ? 5. : L == 4 ? 1.6 : L == 5 ? 3. : 5.);
  if (L == 5 || L == 1) uv = uv; vec2 dx = dFdx(uv), dy = dFdy(uv);
  if (L > 0) d = textureGrad(uDetail, vec3(uv, float(L - 1)), dx, dy);
  float dist = length(cameraPosition - vP), fade = 1. - smoothstep(3., 9., dist);
  alb *= mix(1., d.r * 2., L == 1 ? 1. : L == 6 ? .25 : .9);
  if (L > 0) { vec3 a = abs(vAx), T = a.x > .6 ? vec3(0., 0., 1.) : vec3(1., 0., 0.), B = a.y > .75 ? vec3(0., 0., 1.) : vec3(0., 1., 0.); vec2 s = (d.gb - .5) * (L == 2 ? 1.0 : L == 3 ? 1.3 : L == 4 ? 1.2 : L == 6 ? .18 : .6) * fade; N = normalize(N + T * s.x + B * s.y); }
  
  #ifdef FAR
  vec3 la = vec3(vL.x) * (uLift.b > uLift.r ? vec3(.97, 1., 1.05) : vec3(1.04, 1., .92)), lb = vec3(1. - vL.y); // light kept in the points
  #else
  vec3 la, lb; { vec2 g1 = dFdx(vL), g2 = dFdy(vL); if (vAO < .5) { la = vec3(vL.x) * (uLift.b > uLift.r ? vec3(.97, 1., 1.05) : vec3(1.04, 1., .92)); lb = vec3(1. - vL.y); } else { la = textureGrad(uLA, vL, g1, g2).rgb; lb = textureGrad(uLB, vL, g1, g2).rgb; } } // rounded parts keep their light in the points
  #endif
  la = la * la * 4.; la *= pow(dot(la, vec3(.3, .6, .1)) + .01, .32) * uLift; // a little more contrast between lit and shaded
  lb = lb * lb * 6.2;
  la = mix(vec3(dot(la, vec3(.3, .6, .1))), la, .62); lb = mix(vec3(dot(lb, vec3(.3, .6, .1))), lb, .70); { float up = normalize(vN).y * (gl_FrontFacing ? .5 : -.5) + .5; float fl = uFloor.x * (.55 + .45 * up); la = uFloor.x > .25 && uFloor.x < .32 ? la + fl * exp(-la / fl) * .9 : max(la, vec3(fl)); lb = max(lb, vec3(uFloor.y * mix(.45, 1., up))); } vec3 light = mix(la, lb * vec3(1.02, .97, .90), uDay); float lum = dot(light, vec3(.3, .6, .1));
  float bump = 1. + dot(N - normalize(vN) * (gl_FrontFacing ? 1. : -1.), vec3(.25, .8, .2)) * .55; vec3 c = alb * (1. - me) * light * bump;
  vec3 R = reflect(-V, N); float nv = max(dot(N, V), 0.), f = pow(1. - nv, 5.), occ = clamp(lum * 1.5, .06 + .34 * me, 1.);
  vec3 env = vec3(0.); if (uDay < .99) env += (seated(vP, R, ro) + me * vec3(.75, .68, .56)) * (1. - uDay);
  if (uDay > .01) { vec3 H = normalize(V + uSun); env += uDay * (me * vec3(.85, .76, .62) + sky(vec3(R.x, abs(R.y) * .8 + .15, R.z), 3. + ro * 5.) * 1.1 + uSunCol * min(D(max(dot(N, H), 0.), max(ro * ro, .02)) * .10, 3.) * occ * occ); }
  vec3 F = mix(vec3(.04 + .5 * f * (1. - ro) * (1. - ro)), alb * (1. + .0 * f) , me); c += env * F * occ * (1. - ro * .45);
  c += vC * em * mix(5.2, 1.3, uDay);
  gl_FragColor = vec4(c, 1.);
}`;
const outsideFrag = common + /* glsl */`
#ifdef LID
varying float vX; uniform vec2 uCut; uniform float uAlpha;
#endif
void main() {
  #ifdef LID
    if (vX < uCut.x || vX >= uCut.y) discard;
  #endif
  vec3 N = normalize(vN), V = normalize(cameraPosition - vP); if (!gl_FrontFacing) N = -N; float ro = vM.y / 255., me = vM.z / 255., em = vM.w / 255., ao = vAO * vAO; vec3 alb = vC;
  float nl = max(dot(N, uSun), 0.) * smoothstep(.05, .45, vAO), up = N.y * .5 + .5; vec3 amb = mix(uBounce, uSkyCol, up) * ao;
  vec3 R = reflect(-V, N), H = normalize(V + uSun); float nv = max(dot(N, V), 0.), f = pow(1. - nv, 5.);
  vec3 F = mix(vec3(.04 + .72 * f * (1. - ro)), alb, me), env = sky(R, 1.5 + ro * 7.) * mix(.35, 1., ao);
  vec3 c = alb * (1. - me) * (amb + uSunCol * nl) + F * env + F * uSunCol * min(D(max(dot(N, H), 0.), max(ro * ro, .03)) * .25, 8.) * nl; c += alb * em * 3.;
  gl_FragColor = vec4(c, 1.);
  #ifdef LID
    gl_FragColor.a = uAlpha;
  #endif
}`;
export function surface(a: Asset, lm?: { a?: THREE.Texture; b?: THREE.Texture }, side: THREE.Side = THREE.FrontSide, far = false) {
  return new THREE.ShaderMaterial({ defines: far ? { FAR: 1 } : {}, vertexShader: vertex, fragmentShader: lm ? cabinFrag : outsideFrag, side, uniforms: { ...G, uMin: { value: a.min }, uSize: { value: a.size }, uFloor: { value: new THREE.Vector2(0.10, 0.05) }, uLA: { value: lm?.a ?? lm?.b ?? null }, uLB: { value: lm?.b ?? lm?.a ?? null } } });
}
/** one section of the outer roof, cut out of the whole roof by its place along the plane */
export function lidSurface(a: Asset, from: number, to: number) { const m = surface(a, undefined, THREE.DoubleSide); m.defines = { LID: 1 }; m.uniforms.uCut = { value: new THREE.Vector2(from, to) }; m.uniforms.uAlpha = { value: 1 }; return m; }
/** seat-back screens: self lit picture, brighter in the dim cabin */
export function screenMaterial(map: THREE.Texture) {
  return new THREE.ShaderMaterial({ uniforms: { ...G, uMap: { value: map } }, vertexShader: `varying vec2 vU; varying vec3 vP; varying vec3 vN; void main(){ vU = uv; vec4 p = modelMatrix * instanceMatrix * vec4(position, 1.); vP = p.xyz; vN = mat3(instanceMatrix) * vec3(0.,0.,1.); gl_Position = projectionMatrix * viewMatrix * p; }`,
    fragmentShader: `precision highp float; varying vec2 vU; varying vec3 vP, vN; uniform sampler2D uMap; uniform float uDay; void main(){ vec3 c = pow(texture2D(uMap, vU).rgb, vec3(2.2)); vec3 V = normalize(cameraPosition - vP); float f = pow(1. - max(dot(normalize(vN), V), 0.), 4.); gl_FragColor = vec4(mix(vec3(dot(c, vec3(.3, .6, .1))), c, .82) * vec3(.9, 1.06, .92) * mix(.52, .7, uDay) + mix(.012, .06, uDay) + f * .12, 1.); }` });
}
/** clouds and sky, drawn behind everything. Far away it reads the panorama, from above it reads the cloud floor */
export function skyMaterial() {
  return new THREE.ShaderMaterial({ depthWrite: false, depthTest: false, uniforms: { ...G, uInv: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Vector3() } },
    vertexShader: `varying vec4 vF; uniform mat4 uInv; void main(){ gl_Position = vec4(position.xy, 1., 1.); vF = uInv * vec4(position.xy, 1., 1.); }`,
    fragmentShader: /* glsl */`precision highp float; varying vec4 vF; uniform sampler2D uDome, uBand, uTop, uWisp; uniform vec3 uCam; uniform float uHigh, uDrift;
    vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
    void main() { vec3 d = normalize(vF.xyz / vF.w - uCam); float az = atan(d.z, d.x) / 6.2831853 + .5, el = asin(clamp(d.y, -1., 1.)); vec2 u = vec2(az + uDrift * .00006, .5 - el / 3.14159265);
      vec3 c = lin(textureLod(uDome, u, 0.).rgb); float e = degrees(el); vec2 b = vec2(u.x, (8. - e) / 32.); float k = smoothstep(7.8, 5., e) * smoothstep(-23.5, -19., e); if (k > 0.) c = mix(c, lin(textureLod(uBand, b, 0.).rgb), k);
      { float air = (1. - uHigh) * smoothstep(-34., -4., e) * (1. - smoothstep(4., 16., e)); c = mix(c, vec3(.60, .63, .66), air * .30); } // haze towards the horizon
      if (uHigh > 0. && d.y < -.02) { vec3 p = uCam + d * ((uCam.y + 95.) / -d.y); vec2 q = vec2(p.x + uDrift * 5., p.z) / 420.; vec2 gx = dFdx(q), gy = dFdy(q); vec3 t = lin(textureGrad(uTop, q, gx, gy).rgb); float w = uHigh * smoothstep(.16, .52, -d.y); c = mix(c, t, w); for (int i = 0; i < 2; i++) { float h = i == 0 ? 46. : 22.; vec3 o = uCam + d * ((uCam.y + h) / -d.y); vec2 s = vec2(o.x + uDrift * (i == 0 ? 9. : 15.), o.z + float(i) * 61.) / (i == 0 ? 190. : 130.); vec4 k2 = textureGrad(uWisp, s, dFdx(s), dFdy(s)); c = mix(c, lin(k2.rgb), k2.a * w * (i == 0 ? .42 : .24)); } }
      gl_FragColor = vec4(c, 1.); }` });
}

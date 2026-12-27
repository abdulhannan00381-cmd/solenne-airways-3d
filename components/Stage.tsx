'use client';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { Post } from '@/lib/scene/post';
import { Rig, type View } from '@/lib/scene/rig';
import { Quality, World } from '@/lib/scene/world';
import { seatById } from '@/lib/cabins';
import { G } from '@/lib/scene/materials';
export interface Meter { fps: number; worst: number; calls: number; tris: number; scale: number; quality: Quality }
/** views drawn once behind the loading cover, so nothing is sent to the graphics chip in the middle of a move */
const WARM: View[] = [{ kind: 'home' }, { kind: 'plane' }, { kind: 'cabin', cabin: 'biz' }, { kind: 'cabin', cabin: 'prem' }, { kind: 'cabin', cabin: 'eco' }, ...['4K', '1A', '12K', '52K', '36E'].map(id => ({ kind: 'seat' as const, seat: seatById(id) })), { kind: 'home' }];
interface Props { rig: Rig; world: World; onMeter: (m: Meter) => void; onReady: () => void; onWarm: (part: number) => void; still: boolean }
function Loop({ rig, world, onMeter, onReady, onWarm, still }: Props) {
  const { gl, size } = useThree(), post = useMemo(() => new Post(world.quality === 'low' ? 0 : world.quality === 'medium' ? 2 : 4), [world]), s = useRef({ scale: Math.min(typeof devicePixelRatio === 'number' ? devicePixelRatio : 1, world.quality === 'low' ? 1.25 : 1.75), t: 0, times: [] as number[], slow: 0, good: 0, warm: 0, top: world.quality === 'low' ? 1.25 : 1.75 });
  useEffect(() => () => post.dispose(), [post]);
  useFrame((_, raw) => {
    const o = s.current, dt = Math.min(raw, 0.05); if (o.warm < WARM.length) rig.jump(WARM[o.warm]); else if (!rig.busy) world.settle(gl, rig.cam, post.main); else o.times = []; if (raw < 0.5 && !rig.busy && o.warm >= WARM.length) o.times.push(raw * 1000); o.t += dt;
    // keep it smooth: lower the drawing size when frames are slow, raise it again when there is room
    if (o.times.length >= 40) { const a = [...o.times].sort((x, y) => x - y), mid = a[20]; onMeter({ fps: 1000 / mid, worst: a[38], calls: gl.info.render.calls, tris: gl.info.render.triangles, scale: o.scale, quality: world.quality }); if (!still) { if (mid > 24) { o.slow++; o.good = 0; } else if (mid < 17.5) { o.good++; o.slow = 0; } if (o.slow >= 2 && o.scale > 0.7) { if (o.t > 8) o.top = Math.max(0.7, o.scale * 0.97); o.scale = Math.max(0.7, o.scale * Math.max(0.72, Math.sqrt(19 / mid))); o.slow = 0; } if (o.good > 3 && o.scale < Math.min(devicePixelRatio, o.top)) { o.scale = Math.min(o.scale * 1.08, o.top, devicePixelRatio); o.good = 0; } } o.times = []; }
    rig.aspect = size.width / size.height; rig.update(dt); world.lid = rig.lid; world.update(rig.cam, o.t, rig.view.kind === 'seat'); const k = rig.busy && !still ? o.scale * 0.85 : o.scale, w = Math.round(size.width * k), h = Math.round(size.height * k); // moves are blurred anyway, so they are drawn a little smaller
    if (Math.abs(gl.domElement.width - w) > 1 || Math.abs(gl.domElement.height - h) > 1) gl.setSize(w, h, false); post.size(w, h); gl.info.reset();
    const move = rig.busy ? Math.min(1, 0.6 * (1 / 60) / Math.max(dt, 1 / 120)) : 0, d = G.uDay.value; post.render(gl, world.scene, rig.cam, { blur: move, exposure: THREE.MathUtils.lerp(1.0, 0.92, d), day: d, fade: 1, bloom: true });
    if (o.warm < WARM.length) onWarm((o.warm + 1) / WARM.length); if (o.warm < WARM.length && ++o.warm === WARM.length) { onReady(); world.rest(); }
  }, 1);
  return null;
}
export default function Stage(p: Props & { asleep: boolean }) {
  return <Canvas frameloop={p.asleep ? 'never' : 'always'} dpr={1} gl={{ antialias: false, alpha: false, powerPreference: 'high-performance', stencil: false, depth: false }} onCreated={({ gl }) => { gl.info.autoReset = false; gl.toneMapping = THREE.NoToneMapping; }} style={{ width: '100%', height: '100%' }}><Loop {...p} /></Canvas>;
}

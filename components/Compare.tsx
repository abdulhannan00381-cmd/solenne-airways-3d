'use client';
import { BASE } from '@/lib/scene/assets';
import { SHOTS, SHORT } from '@/lib/compare';
export default function Compare({ close }: { close: () => void }) {
  return <div className="cmp" role="dialog" aria-modal="true" aria-label="Compare with the video"><header><h2>Next to your video</h2><button className="main" autoFocus onClick={close}>Back to the plane</button></header>
    {SHOTS.map(s => <section key={s.n}><h3>{s.title}</h3><div className="pair"><figure><img src={`${BASE}cmp/ref_${s.n}.webp`} alt={`Video, ${s.title}`} /><figcaption>Your video, {s.at} s</figcaption></figure><figure><img src={`${BASE}cmp/our_${s.n}.webp`} alt={`Our live 3D, ${s.title}`} /><figcaption>Our live 3D</figcaption></figure></div><p>{s.gap}</p></section>)}
    <section><h3>What still falls short</h3>{SHORT.map(t => <p key={t}>{t}</p>)}</section></div>;
}

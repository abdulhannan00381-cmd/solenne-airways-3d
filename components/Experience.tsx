'use client';
import dynamic from 'next/dynamic';
import { PointerEvent, useCallback, useEffect, useRef, useState } from 'react';
import { CABINS, CabinId, FLIGHT, freeSeats, fromPrice, money, Seat, SEATS, seatById } from '@/lib/cabins';
import { Booking, dayFromNow, flightOf, keepStore, loadFlight, newCode, niceDate, openStore, Store, sum, Trip } from '@/lib/booking';
import { DetailsSheet, DoneSheet, ManageSheet, PaySheet, StaffSheet, TripSheet, Who } from './Sheets';
import { progress } from '@/lib/scene/assets';
import type { Rig as RigT, View } from '@/lib/scene/rig';
import type { World as WorldT } from '@/lib/scene/world';
import type { Meter } from './Stage';
const Stage = dynamic(() => import('./Stage'), { ssr: false });
type Panel = '' | 'trip' | 'details' | 'pay' | 'done' | 'manage' | 'staff';
/** one step of the visit. Every step is an entry in the browser history, so its back button works too. run: a finished booking cannot be stepped back into */
interface Step { view: View; panel: Panel; pax: number; run: number }
const HOME: View = { kind: 'home' }, NOBODY: Who = { names: [], email: '', phone: '', bags: 0 };
const same = (a: View, b: View) => a.kind === b.kind && (a.kind !== 'cabin' || a.cabin === (b as any).cabin) && (a.kind !== 'seat' || a.seat.id === (b as any).seat.id);
const NAMES = { biz: 'Business', prem: 'Premium Economy', eco: 'Economy' };
export default function Experience() {
  const [k, setK] = useState<{ rig: RigT; world: WorldT } | null>(null), [ready, setReady] = useState(false), [pct, setPct] = useState(0), [fail, setFail] = useState(''), [view, setView] = useState<View>({ kind: 'home' }), [moving, setMoving] = useState(false), [zoomed, setZoomed] = useState(false), [tip, setTip] = useState<Seat | null>(null), [panel, setPanel] = useState<Panel>(''), [pax, setPax] = useState(0), [trip, setTrip] = useState<Trip>(() => ({ from: 'LHR', to: 'SIN', date: dayFromNow(14), people: 1 })), [store, setStore] = useState<Store | null>(null), [picks, setPicks] = useState<string[]>([]), [who, setWho] = useState<Who>(NOBODY), [done, setDoneCode] = useState(''), [meter, setMeter] = useState<Meter | null>(null), [show, setShow] = useState(false), [still, setStill] = useState(false), [lost, setLost] = useState(false), [touch, setTouch] = useState(false);
  const tipEl = useRef<HTMLDivElement>(null), stage = useRef<HTMLDivElement>(null), ptr = useRef({ down: false, moved: 0, x: 0, y: 0, ids: new Map<number, [number, number]>(), pinch: 0 }), started = useRef(false), title = useRef<HTMLHeadingElement>(null), steps = useRef<Step[]>([{ view: HOME, panel: '', pax: 0, run: 0 }]), at = useRef(0), run = useRef(0), wait = useRef<Step | null>(null), step = useRef<Step>(steps.current[0]);
  useEffect(() => {
    if (started.current) return; started.current = true;
    (async () => {
      const probe = document.createElement('canvas').getContext('webgl2'); if (!probe) { setFail('This browser cannot show live 3D (WebGL 2 is off or missing). Please try a current version of Chrome, Edge, Safari or Firefox.'); return; } const info = probe.getExtension('WEBGL_debug_renderer_info'), chip = info ? String(probe.getParameter(info.UNMASKED_RENDERER_WEBGL)) : '', small = /intel|swiftshader|basic/i.test(chip); probe.getExtension('WEBGL_lose_context')?.loseContext();
      let rig: RigT, world: WorldT; try { const q = new URLSearchParams(location.search), [{ Rig }, { World }] = await Promise.all([import('@/lib/scene/rig'), import('@/lib/scene/world')]), phone = matchMedia('(pointer: coarse)').matches; const quality = (q.get('quality') as any) || (phone ? 'low' : !small && (navigator.hardwareConcurrency || 4) >= 8 ? 'high' : 'medium');
      rig = new Rig(); world = new World(quality); rig.reduced = matchMedia('(prefers-reduced-motion: reduce)').matches; rig.aspect = innerWidth / innerHeight; let top = 0; progress.on = n => { top = Math.max(top, n); setPct(top); };
      await import('./Stage'); await document.fonts?.ready; const st = openStore(); loadFlight(st, flightOf('LHR', 'SIN', dayFromNow(14))); await world.load(); setStore(st); setTouch(phone); setShow(q.has('fps')); setStill(q.has('still')); } catch (e) { console.error(e); setFail('The aircraft could not be loaded. Please check the connection and try again.'); return; }
      try { history.replaceState({ i: 0 }, ''); } catch {} rig.jump({ kind: 'home' }); setK({ rig, world }); (window as any).__app = { rig, world, seatById, setView };
    })();
  }, []);
  const show_ = useCallback((n: Step) => {
    if (!k) return; const from = step.current; step.current = n; setPanel(n.panel); setPax(n.pax); setTip(null); k.world.light(k.world.hover, null); k.world.light(k.world.glow, null);
    if (same(from.view, n.view)) return; setMoving(true); setZoomed(false); setView(n.view); k.world.showTaken = n.view.kind === 'cabin'; k.rig.go(n.view);
  }, [k]);
  useEffect(() => { if (!k) return; k.rig.onArrive = () => { const w = wait.current; wait.current = null; if (w && w !== step.current && !same(w.view, step.current.view)) { setTimeout(() => show_(w), 0); return; } if (w) show_(w); setMoving(false); setZoomed(false); if (!step.current.panel) title.current?.focus({ preventScroll: true }); };
    const pop = (e: PopStateEvent) => { const i = e.state?.i ?? 0, s = steps.current[i], n = s && s.run === run.current ? s : { view: HOME, panel: '' as Panel, pax: 0, run: run.current }; at.current = i; if (k.rig.busy) wait.current = n; else show_(n); };
    addEventListener('popstate', pop); return () => removeEventListener('popstate', pop); }, [k, show_]);
  const push = useCallback((n: Partial<Step>) => { if (!k || k.rig.busy) return; const s = { ...step.current, panel: '' as Panel, ...n, run: run.current }; steps.current = [...steps.current.slice(0, at.current + 1), s]; at.current++; try { history.pushState({ i: at.current }, ''); } catch {} show_(s); }, [k, show_]);
  const go = useCallback((v: View) => push({ view: v }), [push]);
  const sit = useCallback((id: string) => go({ kind: 'seat', seat: seatById(id) }), [go]);
  const back = useCallback(() => { const s = step.current; if (k?.rig.busy || (s.view.kind === 'home' && !s.panel)) return; if (at.current > 0) history.back(); }, [k]);
  const flight = flightOf(trip.from, trip.to, trip.date), mine = useCallback((id: string) => { const i = picks.indexOf(id); return i >= 0 && i !== pax ? i : -1; }, [picks, pax]);
  const refit = (s: Store, t: Trip) => { loadFlight(s, flightOf(t.from, t.to, t.date)); k?.world.refresh(); };
  const save = (s: Store) => { setStore(s); keepStore(s); refit(s, trip); setPicks(p => p.some(id => seatById(id).taken) ? [] : p); };
  const retrip = (t: Trip) => { setTrip(t); setPicks([]); refit(store!, t); back(); };
  const book = (id: string) => { const p = [...picks.slice(0, trip.people)]; p[pax] = id; setPicks(p); if (pax + 1 < trip.people) push({ view: { kind: 'cabin', cabin: seatById(id).cabin }, pax: pax + 1 }); else push({ panel: 'details' }); };
  const pay = () => { if (picks.length !== trip.people || picks.some(id => !id || seatById(id).taken)) { push({ view: { kind: 'plane' }, pax: 0 }); return; } const b: Booking = { code: newCode(store!), flight, names: picks.map((_, i) => who.names[i].trim().replace(/\s+/g, ' ')), seats: picks, bags: who.bags, total: sum(picks, who.bags), status: 'Confirmed' }; const s = { ...store!, bookings: [...store!.bookings, b] }; setDoneCode(b.code); run.current++; setStore(s); keepStore(s); refit(s, trip); setPicks([]); setWho(NOBODY); push({ view: HOME, panel: 'done', pax: 0 }); };
  const toggle = useCallback(() => { if (!k || k.rig.busy) return; if (k.rig.zoomed) { k.rig.toSeat(); setZoomed(false); } else { k.rig.toWindow(); setZoomed(true); } }, [k]);
  const move = (e: PointerEvent) => {
    if (!k) return; const p = ptr.current; if (p.ids.has(e.pointerId)) { const old = p.ids.get(e.pointerId)!; p.ids.set(e.pointerId, [e.clientX, e.clientY]);
      if (p.ids.size === 2) { const [a, b] = [...p.ids.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (p.pinch) { k.rig.wheel((p.pinch - d) * 4); setZoomed(k.rig.zoomed); } p.pinch = d; p.moved = 99; return; }
      const dx = e.clientX - old[0], dy = e.clientY - old[1]; p.moved += Math.abs(dx) + Math.abs(dy); if (p.moved > 6) { k.rig.drag(dx, dy); setTip(null); } return; }
    if (panel || k.rig.busy || view.kind === 'seat' || view.kind === 'home' || e.pointerType === 'touch') return; const s = k.rig.pick((e.clientX / innerWidth) * 2 - 1, 1 - (e.clientY / innerHeight) * 2), z = view.kind === 'cabin' ? s : null; if (z?.id !== tip?.id) { setTip(z); k.world.light(k.world.hover, z && !z.taken && mine(z.id) < 0 ? z.id : null); } if (tipEl.current) { const x = Math.min(e.clientX + 16, innerWidth - 190); tipEl.current.style.transform = `translate(${x}px, ${Math.max(8, e.clientY - 74)}px)`; }
  };
  const up = (e: PointerEvent) => { const p = ptr.current; if (!p.ids.delete(e.pointerId)) return; p.pinch = 0; if (!k || p.moved > 6 || k.rig.busy) return; if (view.kind === 'seat') return; if (view.kind === 'home') { go({ kind: 'plane' }); return; } const s = k.rig.pick((e.clientX / innerWidth) * 2 - 1, 1 - (e.clientY / innerHeight) * 2); if (!s) { setTip(null); return; } if (view.kind === 'plane') go({ kind: 'cabin', cabin: s.cabin }); else if (e.pointerType === 'touch' && (s.taken || mine(s.id) >= 0 || tip?.id !== s.id)) { setTip(s); k.world.light(k.world.hover, s.taken || mine(s.id) >= 0 ? null : s.id); if (tipEl.current) tipEl.current.style.transform = `translate(${Math.min(Math.max(8, e.clientX - 80), innerWidth - 268)}px, ${Math.max(8, e.clientY - 110)}px)`; } else if (!s.taken && mine(s.id) < 0) sit(s.id); };
  useEffect(() => { const el = stage.current; if (!el || !k) return; const w = (e: WheelEvent) => { e.preventDefault(); k.rig.wheel(e.deltaY); setZoomed(k.rig.zoomed); }; const off = () => setLost(true), on = () => setLost(false); el.addEventListener('webglcontextlost', off, true); el.addEventListener('webglcontextrestored', on, true); el.addEventListener('wheel', w, { passive: false });
    const key = (e: KeyboardEvent) => { if (panel) { if (e.key === 'Escape') back(); return; } if (e.target instanceof HTMLSelectElement && e.key !== 'Escape') return; const m: Record<string, [number, number]> = { ArrowLeft: [60, 0], ArrowRight: [-60, 0], ArrowUp: [0, 60], ArrowDown: [0, -60] }; if (m[e.key]) { k.rig.drag(...m[e.key]); e.preventDefault(); } else if (e.key === '+' || e.key === '=' || e.key === '-') { k.rig.wheel(e.key === '-' ? 200 : -200); setZoomed(k.rig.zoomed); } else if (e.key === 'Escape') back(); };
    addEventListener('keydown', key); return () => { el.removeEventListener('webglcontextlost', off, true); el.removeEventListener('webglcontextrestored', on, true); el.removeEventListener('wheel', w); removeEventListener('keydown', key); }; }, [k, back, panel]);
  const home = view.kind === 'home', seat = view.kind === 'seat' ? view.seat : null, cabin = view.kind === 'cabin' ? CABINS.find(c => c.id === view.cabin)! : null, other = seat?.id === '4K' ? '52K' : '4K', tour = !seatById(other).taken && mine(other) < 0, more = trip.people > 1 ? `Passenger ${pax + 1} of ${trip.people}. ` : '', fin = store?.bookings.find(b => b.code === done);
  return <>
    <div ref={stage} inert={!!panel} tabIndex={0} role="application" aria-label="Live 3D aircraft. Drag to look around, scroll to zoom, arrow keys also work." className={'stage' + (tip && !tip.taken && mine(tip.id) < 0 ? ' point' : '')} onPointerDown={e => { if (e.button) return; const p = ptr.current; p.ids.set(e.pointerId, [e.clientX, e.clientY]); if (p.ids.size === 1) p.moved = 0; try { e.currentTarget.setPointerCapture(e.pointerId); } catch {} }} onPointerMove={move} onPointerUp={up} onPointerCancel={e => { ptr.current.ids.delete(e.pointerId); ptr.current.pinch = 0; }} onPointerLeave={e => { if (e.pointerType !== 'touch') { setTip(null); k?.world.light(k.world.hover, null); } }}>
      {k && <Stage rig={k.rig} world={k.world} onMeter={m => { (window as any).__meter = m; if (show) setMeter(m); }} still={still} asleep={panel === 'staff'} onWarm={n => setPct(0.8 + 0.2 * n)} onReady={() => setTimeout(() => setReady(true), 150)} />}
    </div>
    <div className={'veil ' + view.kind} />{lost && <div className="lost" role="alert">The 3D view stopped. Bringing it back. <button className="link" onClick={() => location.reload()}>Reload</button></div>}
    {k && <div className="ui" inert={!!panel}>
      <div className="row top" style={{ opacity: seat && !moving ? 0 : 1, transition: 'opacity .5s' }}><div className="brand">SOLENNE<small>AIRWAYS</small></div>{home ? <nav><button onClick={() => { setDoneCode(''); push({ panel: 'manage' }); }}>Manage booking</button><button onClick={() => push({ panel: 'staff' })}>Staff</button></nav> : <div className="flight" style={{ visibility: view.kind === 'plane' ? 'visible' : 'hidden' }}><b>{FLIGHT.no}</b><br />{FLIGHT.from} to {FLIGHT.to}<br />{niceDate(trip.date)}</div>}</div>
      {cabin && <div className="key" style={{ opacity: moving ? 0 : 1 }}><i />Taken</div>}
      <div className={'row low' + (home ? '' : ' bar2')} style={{ opacity: moving ? 0 : 1, visibility: moving ? 'hidden' : 'visible', transition: 'opacity .35s' }} aria-live="polite">
        <div><h1 ref={title} tabIndex={-1} className="title">{seat ? `Seat ${seat.id}` : cabin ? cabin.name : home ? `${FLIGHT.from} to ${FLIGHT.to}` : 'Choose your cabin'}</h1><p className="sub">{seat ? `${NAMES[seat.cabin]}, ${seat.kind.toLowerCase()}, ${money(seat.price)}` : cabin ? `${more}${freeSeats(cabin.id)} seats free. ${touch ? 'Tap a seat, then tap again to sit.' : 'Pick a seat to sit in it.'}` : home ? <>{niceDate(trip.date)}, {trip.people === 1 ? '1 passenger' : `${trip.people} passengers`} <button className="link in" onClick={() => push({ panel: 'trip' })}>Change trip</button></> : more + 'Prices are per person, one way.'}</p></div>
        {seat ? <div className="acts"><button className="link" onClick={back}>Back</button>{seat.window && <button className="link" onClick={toggle}>{zoomed ? 'Sit back' : 'Look out of the window'}</button>}{tour && trip.people === 1 && <button className="link" onClick={() => sit(other)}>Fly to seat {other}</button>}<button className="main" onClick={() => book(seat.id)}>Book seat {seat.id}</button></div>
          : cabin ? <div className="acts"><button className="link" onClick={back}>Back</button><label className="seats"><span>Free seat</span><select value="" onChange={e => sit(e.target.value)}><option value="" disabled>Choose</option>{SEATS.filter(s => s.cabin === cabin.id && !s.taken && mine(s.id) < 0).map(s => <option key={s.id} value={s.id}>{s.id}, {s.kind.toLowerCase()}, {money(s.price)}</option>)}</select></label></div>
          : home ? <button className="main big" onClick={() => go({ kind: 'plane' })}>Choose your seat</button>
          : <div className="acts"><button className="link" onClick={back}>Back</button><div className="cabins">{CABINS.map(c => <button key={c.id} className="cab" onClick={() => go({ kind: 'cabin', cabin: c.id as CabinId })}><b>{c.name}</b><span>{freeSeats(c.id)} free, from {money(fromPrice(c.id))}</span></button>)}</div></div>}
      </div>
    </div>}
    <div ref={tipEl} className="tip" style={{ visibility: tip ? 'visible' : 'hidden' }}>{tip && <><b>{tip.id}</b>{tip.taken ? 'Taken' : mine(tip.id) >= 0 ? `Passenger ${mine(tip.id) + 1} sits here` : `${tip.kind} seat, ${money(tip.price)}${touch ? '. Tap again to sit' : ''}`}</>}</div>
    {show && meter && <div className="meter">{`${meter.fps.toFixed(0)} fps (slow frames ${meter.worst.toFixed(0)} ms)\n${meter.calls} draws, ${(meter.tris / 1000).toFixed(0)}k triangles\nsize x${meter.scale.toFixed(2)}, ${meter.quality}`}</div>}
    {store && panel === 'trip' && <TripSheet trip={trip} save={retrip} back={back} />}
    {panel === 'details' && <DetailsSheet who={who} set={setWho} seats={picks} next={() => push({ panel: 'pay' })} back={back} />}
    {panel === 'pay' && <PaySheet flight={flight} seats={picks} who={who} total={sum(picks, who.bags)} pay={pay} back={back} />}
    {panel === 'done' && !moving && fin && <DoneSheet b={fin} back={back} manage={() => push({ panel: 'manage' })} again={() => push({ view: HOME })} />}
    {store && panel === 'manage' && <ManageSheet store={store} code={done} back={back} change={(c, status) => save({ ...store, bookings: store.bookings.map(b => b.code === c ? { ...b, status } : b) })} />}
    {store && panel === 'staff' && <StaffSheet store={store} save={save} back={back} />}
    <div className={'load' + (ready && !fail ? ' done' : '')} aria-hidden={ready && !fail}><div className="brand">SOLENNE<small>AIRWAYS</small></div>{fail ? <><p role="alert">{fail}</p>{fail.includes('try again') && <button className="main" onClick={() => location.reload()}>Try again</button>}</> : <><div className="bar"><i style={{ transform: `scaleX(${pct})` }} /></div><p>Preparing the aircraft</p></>}</div>
  </>;
}

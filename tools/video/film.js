// the film: every action is a real click on the site. b = beats from the drop of the song (95 BPM)
(() => { const P = 60 / 95, r = __app.rig, W = __app.world, $ = s => typeof s === 'function' ? s() : document.querySelector(s), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ez = x => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); };
  const css = document.createElement('style'); css.textContent = `#cur{position:fixed;left:0;top:0;z-index:50;width:30px;height:30px;pointer-events:none;opacity:0;filter:drop-shadow(0 2px 5px #0009)}#rip{position:fixed;z-index:49;width:56px;height:56px;margin:-28px;border-radius:50%;border:3px solid #e3c583;opacity:0;pointer-events:none}#cap{position:fixed;z-index:20;top:26px;left:50%;opacity:0;font:500 35px/1.1 var(--serif);color:#f6f1e6;background:#0a1524ea;padding:11px 26px 14px;border-radius:4px;white-space:nowrap;pointer-events:none}#endc{position:fixed;inset:0;z-index:30;display:grid;place-content:center;text-align:center;opacity:0;background:radial-gradient(#07101cd9,#07101c8c 60%,#07101c66);pointer-events:none}#endc .brand{font-size:64px;letter-spacing:.24em;margin-right:-.24em}#endc h3{font:500 40px/1.2 var(--serif);margin-top:26px}#endc p{font-size:21px;color:#f6f1e6d9;margin-top:16px}#blk{position:fixed;inset:0;z-index:60;background:#050b13;pointer-events:none}#fl{position:fixed;inset:0;z-index:4;background:#fff3da;opacity:0;pointer-events:none}.stage,.stage *{cursor:none!important;outline:none!important}`; document.head.append(css);
  const add = (id, h = '') => { const e = document.createElement('div'); e.id = id; e.innerHTML = h; document.body.append(e); return e; };
  const cur = add('cur', '<svg viewBox="0 0 24 24" width="30" height="30"><path d="M4 2l15.5 11.2-6.9 1 4 7.3-3 1.6-4-7.4L4.6 21z" fill="#fff" stroke="#10202c" stroke-width="1.3"/></svg>'), rip = add('rip'), cap = add('cap'), end = add('endc', '<div class="brand">SOLENNE</div><h3>Sit in your seat before you book it</h3><p>Real 3D, live in the browser. Next.js, React and Three.js.</p><p>aero-ticket.abdulhannan.site &nbsp; Demo project</p>'), fl = add('fl'), blk = add('blk');
  // camera helpers
  const ap = r.apply.bind(r); let punch = 0; r.apply = o => ap({ ...o, fov: o.fov * (1 - punch) }); const go = r.go.bind(r); let want = 0; r.go = v => { go(v); if (want) { const k = r.keys, f = want * P / k[k.length - 1].t; k.forEach(x => x.t *= f); r.roof.a *= f; r.roof.b *= f; want = 0; } };
  const seatAt = id => { const s = __app.seatById(id), v = r.cam.position.clone().set(s.x + (s.cabin === 'biz' ? .4 : .25), .75, s.z).project(r.cam); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; };
  const btn = (txt, root = '') => () => [...document.querySelectorAll(root + ' button')].find(e => e.textContent.trim().startsWith(txt)), mid = e => { const b = e.getBoundingClientRect(); return [b.left + b.width * .5, b.top + b.height * .55]; };
  const ptr = (n, x, y) => document.querySelector('.stage').dispatchEvent(new PointerEvent(n, { bubbles: true, pointerId: 1, pointerType: 'mouse', clientX: x, clientY: y, button: 0 }));
  let c = [980, 560], from = c, to = null, m0 = 0, m1 = 1, vis = 0, visT = 0, ripT = -9, pressT = -9, follow = null, capT = -9, capOff = 1e9, now = -12, looks = null; const ev = [], at = (b, f) => ev.push([b, f]);
  const move = (b, d, target) => at(b, () => { from = [...c]; follow = target; m0 = b; m1 = b + d; visT = 1; }), pos = () => /^\d/.test(follow) ? seatAt(follow) : follow && $(follow) ? mid($(follow)) : c;
  const press = b => at(b, () => { ripT = pressT = b; }), hit = (b, target, dur = 0) => { press(b); at(b, () => { const e = $(target); if (!e) { (window.__miss ??= []).push(b); return; } want = dur; e.click(); want = dur && r.busy ? 0 : want; }); };
  const tap = (b, d, target, dur = 0) => { move(b - d, d * .8, target); hit(b, target, dur); }, hide = b => at(b, () => { visT = 0; follow = null; });
  const say = (b, e, t, left = 0) => at(b, () => { cap.textContent = t; cap.style.left = left ? '31.6%' : '50%'; capT = b; capOff = e; });
  const look = (b, d, y, p) => at(b, () => { looks = { b, d, y0: r.ty, p0: r.tp, y, p }; });
  const type = (b, d, sel, text) => { for (let i = 1; i <= text.length; i++) at(b + d * i / text.length, () => { const e = $(sel); if (!e) return (window.__miss ??= []).push(b); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(e, text.slice(0, i)); e.dispatchEvent(new Event('input', { bubbles: true })); }); };
  // 1. build-up: the closed plane, then the trip
  say(-10.6, -6.4, 'Sit in your seat before you book it');
  tap(-6, 1.3, btn('Change trip')); say(-5.6, -2.7, 'Choose your trip', 1);
  move(-5.3, .8, () => document.querySelectorAll('.sheet select')[1]); press(-4.3); at(-4.2, () => { const e = document.querySelectorAll('.sheet select')[1]; Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set.call(e, 'JFK'); e.dispatchEvent(new Event('change', { bubbles: true })); });
  tap(-3, 1, btn('Use this flight')); move(-2.4, 1.5, '.main.big'); press(-.42);
  // 2. the drop: the roof lifts off
  at(0, () => { want = 4; $('.main.big').click(); }); hide(.05); say(.5, 3.7, 'Open the whole plane');
  say(4.2, 5.9, 'Pick a cabin'); tap(6, 1.7, '.cab:nth-child(3)', 2); say(7.7, 9.1, 'Choose a free seat');
  move(6.9, 1.4, '4K'); at(8.4, () => { const p = seatAt('4K'); ptr('pointermove', ...p); }); press(9); at(9, () => { const p = seatAt('4K'); want = 3; ptr('pointerdown', ...p); ptr('pointerup', ...p); }); hide(9.1);
  // 3. seat 4K
  say(12, 15.7, 'Look around from your seat'); look(12.2, 1.7, .28, -.06); look(14.1, 1.7, 1.05, -.08);
  tap(16, 1.2, btn('Look out')); say(16.2, 19.6, 'See your real window view'); hide(16.4);
  at(20, () => { r.toSeat(); }); look(20.05, 1.5, -.35, -.03); tap(21.5, 1.3, btn('Fly to seat'), 6.5); hide(21.6); say(22, 27.6, 'Fly to any other seat');
  // 4. seat 52K
  say(28.2, 31.6, 'Economy, seen as it really is'); look(28.3, 1.6, -.42, -.08); look(30.1, 1.6, .5, -.08); tap(32, 1.2, btn('Look out')); say(32.3, 35.6, 'Every seat has its own view'); hide(32.4);
  // 5. booking
  at(35.7, () => r.toSeat()); tap(37, 1.2, btn('Book seat')); say(37.3, 41.8, 'Add your details', 1);
  move(37.4, .4, '#n0'); press(37.9); type(38, 1, '#n0', 'Alex Carter'); move(39.05, .3, '#em'); type(39.4, .9, '#em', 'alex@example.com'); move(40.35, .3, '#ph'); type(40.6, .7, '#ph', '+44 7700 900123'); tap(42, .6, btn('Continue')); say(42.2, 44.8, 'Check the price', 1); tap(45, 1.3, btn('Confirm demo'), 3); hide(45.2);
  say(48.1, 51.3, 'Get your boarding pass', 1); tap(51.6, 1.2, btn('Manage booking', '.sheet')); say(51.9, 55.3, 'Check in or cancel', 1); tap(53.6, 1.1, btn('Check in', '.sheet')); at(53.05, () => { const e = btn('Check in', '.sheet')(); e?.scrollIntoView({ block: 'end' }); }); at(53.75, () => { document.querySelector('.sheet .body').scrollTop = 150; });
  tap(55.4, .9, '.sheet .back'); at(55.7, () => $('.sheet .back')?.click()); tap(56.4, .6, btn('Staff')); tap(57.3, .6, btn('Seats', '.tabs'));
  const free = n => () => [...document.querySelectorAll('.map button')].filter(e => !e.classList.contains('taken'))[n]; tap(58, .5, free(0)); tap(58.5, .4, free(2)); tap(59, .4, free(3)); tap(59.6, .4, '.sheet .back'); hide(59.7);
  window.__film = { P, start: -12, end: 67, tick(b, dt) {
    now = b; while (ev.length && ev[0][0] <= b) ev.shift()[1]();
    // opening and closing camera on the closed plane
    if (b < 0) { const k = ez((b + 12) / 9.4); r.tt = r.tilt = 1.0 + (.96 - 1.0) * k; r.tu = r.turn = .8 + (.36 - .8) * k; r.tn = r.near = .56 + (1.12 - .56) * k; }
    if (b > 48.2 && !r.busy && r.view.kind === 'home') { const k = b - 48.2; r.tu = .36 + .012 * k + (b > 60 ? .5 * ez((b - 60) / 7) : 0); r.tn = 1.12 - .006 * k + (b > 60 ? .06 * ez((b - 60) / 5) : 0); }
    if (looks) { const k = ez((b - looks.b) / looks.d); r.ty = looks.y0 + (looks.y - looks.y0) * k; r.tp = looks.p0 + (looks.p - looks.p0) * k; if (k >= 1) looks = null; }
    // small push on every kick while the song is at full power
    const kick = b >= 0 && b < 32 ? Math.exp(-(b % 1) * 5.5) * (b % 4 < 1 ? .03 : .015) : 0; punch = kick > .0012 ? kick : 0; fl.style.opacity = b >= 0 && b < 1.5 ? .42 * Math.exp(-b * 4) : 0;
    if (follow) { const k = ez((b - m0) / (m1 - m0)), p = pos(); c = [from[0] + (p[0] - from[0]) * k, from[1] + (p[1] - from[1]) * k]; } vis += (visT - vis) * (1 - Math.exp(-dt * 14)); const pr = b - pressT, s = pr >= 0 && pr < .4 ? 1 - .2 * Math.sin(pr / .4 * Math.PI) : 1; cur.style.opacity = vis; cur.style.transform = `translate(${c[0] - 5}px,${c[1] - 3}px) scale(${s})`;
    const q = (b - ripT) / .8; rip.style.opacity = q >= 0 && q < 1 ? (1 - q) * vis : 0; if (q >= 0 && q < 1) { rip.style.left = c[0] + 'px'; rip.style.top = c[1] + 'px'; rip.style.transform = `scale(${.3 + q})`; }
    const i = clamp((b - capT) / .45), o = clamp((capOff - b) / .3); cap.style.opacity = Math.min(1 - (1 - i) ** 3, o); cap.style.transform = `translate(-50%,${(1 - i) ** 3 * -22}px)`;
    const ui = document.querySelector('.ui'); ui.style.transition = 'none'; ui.style.opacity = b < -7.6 ? 0 : b < -6.6 ? b + 7.6 : b > 60 ? clamp(1 - (b - 60) * 2) : 1; end.style.opacity = ez((b - 60.3) / 1); blk.style.opacity = b < -10.8 ? 1 - ez((b + 12) / 1.2) : b > 65.6 ? ez((b - 65.6) / 1.2) : 0;
  } }; ev.sort((a, b) => a[0] - b[0]);
})();

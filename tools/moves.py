"""Records the big camera move frame by frame (fixed 1/30 s steps, so a slow machine still gives the true motion) and checks that nothing jumps.
usage: python tools/moves.py OUTDIR FROM TO [step]   FROM/TO = plane, biz, eco or a seat such as 4K"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); from shoot import serve, browser
from playwright.sync_api import sync_playwright
out, A, B = sys.argv[1:4]; step = int(sys.argv[4]) if len(sys.argv) > 4 else 6; os.makedirs(out, exist_ok=True); serve()
V = "v => v === 'plane' ? {kind:'plane'} : v.length > 2 && !/\\d/.test(v) ? {kind:'cabin',cabin:v} : {kind:'seat',seat:__app.seatById(v)}"
with sync_playwright() as p:
    b = browser(p); g = b.new_page(viewport=dict(width=960, height=540)); g.goto('http://127.0.0.1:4390/?quality=high&still'); g.wait_for_function('window.__app', timeout=60000); g.wait_for_selector('.load.done',state='attached',timeout=60000); g.wait_for_timeout(1500); g.add_style_tag(content='.row.low{visibility:hidden}')
    n = g.evaluate("([a,b]) => { const r = __app.rig, V = " + V + "; r.jump(V(a)); const u = r.update.bind(r); window.__step = 0; r.update = () => u(window.__step); r.go(V(b)); window.__u = u; const e = r.keys[r.keys.length-1].t; return Math.ceil(e * 30) + 2; }", [A, B]); info = []
    for i in range(n):
        info.append(g.evaluate("() => { __u(1/30); const c = __app.rig.cam, d = c.getWorldDirection(c.position.clone()); return [...c.position.toArray(), ...d.toArray(), c.fov, __app.rig.day]; }"))
        if i % step == 0: g.wait_for_timeout(160); g.screenshot(path=f'{out}/{i:03d}.png')
    b.close()
import numpy as np
q = np.array(info); v = np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1) * 30; t = np.degrees(np.arccos(np.clip((q[1:, 3:6] * q[:-1, 3:6]).sum(1), -1, 1))) * 30
print(n, 'frames; speed m/s max', v.max().round(1), 'turn deg/s max', t.max().round()); print('speed', v[::4].round(1).tolist()); print('turn ', t[::4].round().tolist()); print('height', q[::4, 1].round(1).tolist())
print('inside checks: seats/walls passed below 1.72 m:', [(i, q[i, :3].round(2).tolist()) for i in range(n) if q[i, 1] < 1.72][::6])
from PIL import Image
f = sorted(x for x in os.listdir(out) if x[0].isdigit() and x.endswith('.png'))[:24]; s = Image.new('RGB', (4 * 480, ((len(f) + 3) // 4) * 270))
for i, x in enumerate(f): s.paste(Image.open(f'{out}/{x}').convert('RGB').resize((480, 270)), (i % 4 * 480, i // 4 * 270))
s.save(f'{out}/sheet.jpg', quality=85)

"""Takes pictures of the live 3D page (built files in out/, assets from public/3d).
usage: python tools/shoot.py OUTDIR [--size 1280x720] name ...   names: see SHOTS, or all"""
import sys, os, threading, http.server, functools, time, json
from playwright.sync_api import sync_playwright
SHOTS = {  # name: javascript that sets the view
 'home': "r.jump({kind:'home'})", 'back': "r.jump({kind:'home'});r.drag(-260,0)", 'low': "r.jump({kind:'home'});r.drag(0,-90)", 'lid': "r.jump({kind:'home'});r.go({kind:'plane'});for(let i=0;i<48;i++)r.update(1/30);r.update=()=>{}", 'plane': "r.jump({kind:'plane'})", 'biz_top': "r.jump({kind:'cabin',cabin:'biz'})", 'eco_top': "r.jump({kind:'cabin',cabin:'eco'})", 'prem_top': "r.jump({kind:'cabin',cabin:'prem'})",
 'tilt': "r.jump({kind:'plane'});r.drag(90,-200);r.wheel(-250)", 'k4': "r.jump({kind:'seat',seat:s('4K')})", 'k4win': "r.jump({kind:'seat',seat:s('4K')});r.toWindow();for(let i=0;i<150;i++)r.update(1/30)", 'k4left': "r.jump({kind:'seat',seat:s('4K')});r.look(-.55,.02)", 'k4right': "r.jump({kind:'seat',seat:s('4K')});r.look(1.0,.0)",
 'k52': "r.jump({kind:'seat',seat:s('52K')})", 'k52win': "r.jump({kind:'seat',seat:s('52K')});r.toWindow();for(let i=0;i<150;i++)r.update(1/30)", 'k52left': "r.jump({kind:'seat',seat:s('52K')});r.look(-.5,.0)", 'e33': "r.jump({kind:'seat',seat:s('33E')})", 'k12': "r.jump({kind:'seat',seat:s('12K')})", 'g2': "r.jump({kind:'seat',seat:s('2G')})",
}
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p):
        p = p.split('?')[0]; return os.path.abspath(('public' if p.startswith('/3d/') else 'out') + (p if p != '/' else '/index.html'))
def serve(port=4390):
    s = http.server.ThreadingHTTPServer(('127.0.0.1', port), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return s
import glob
def browser(p): return p.chromium.launch(executable_path=sorted(glob.glob(os.path.expandvars(r'%LOCALAPPDATA%\ms-playwright\chromium_headless_shell-*\*\chrome-headless-shell.exe')))[-1], headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'])
if __name__ == '__main__':
    a = sys.argv[1:]; out = a.pop(0); size = (1280, 720)
    if a and a[0] == '--size': size = tuple(map(int, a[1].split('x'))); a = a[2:]
    names = list(SHOTS) if a == ['all'] else a; os.makedirs(out, exist_ok=True); serve()
    with sync_playwright() as p:
        b = browser(p); g = b.new_page(viewport=dict(width=size[0], height=size[1])); log = []; g.on('console', lambda m: log.append(m.type + ': ' + m.text.split(chr(10))[0][:400]) if m.type in ('error', 'warning') else None); g.on('pageerror', lambda e: log.append('PAGE ' + str(e)[:600]))
        t = time.time(); g.goto('http://127.0.0.1:4390/?quality=high&still&fps' if 0 else 'http://127.0.0.1:4390/?quality=high&still'); g.wait_for_selector('.load.done, [role=alert]', state='attached', timeout=60000); g.wait_for_timeout(2500); g.wait_for_timeout(1500); print('ready', round(time.time() - t, 1), 's')
        for n in names:
            g.evaluate("([c,n]) => { const r = __app.rig, s = __app.seatById; eval(c); if (r.view.kind) __app.setView({...r.view}); }", [SHOTS[n], n]); g.wait_for_timeout(1700); g.screenshot(path=f'{out}/{n}.png'); print(n, json.dumps(g.evaluate('window.__meter||null')))
        print('\n'.join(dict.fromkeys(log))[:3500]); b.close()

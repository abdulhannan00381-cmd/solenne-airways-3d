"""Films the live page frame by frame. usage: record.py OUT.mp4 | --preview DIR EVERY [FROM TO in beats]"""
import sys, os, time, base64, subprocess; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..')); os.chdir(os.path.join(H,'..','..')); import shoot
from playwright.sync_api import sync_playwright
a=sys.argv[1:]; prev=a[0]=='--preview'; every=int(a[2]) if prev else 1; lo,hi=(float(a[3]),float(a[4])) if len(a)>4 else (-99,99); FPS=60; P=60/95
shoot.serve(4392 if prev else 4393); url=f'http://127.0.0.1:{4392 if prev else 4393}/?quality=high&still'
with sync_playwright() as p:
    b=shoot.browser(p); g=b.new_context(viewport={'width':1280,'height':720},device_scale_factor=1 if prev else 1.5).new_page(); err=[]; g.on('pageerror',lambda e:err.append(str(e))); g.add_init_script(path=H+'/init.js'); g.goto(url); g.wait_for_selector('.load.done',state='attached',timeout=90000); g.wait_for_timeout(2500); g.evaluate('__manual()'); g.add_script_tag(path=H+'/film.js'); c=g.context.new_cdp_session(g)
    n=round((67+12)*P*FPS); t0=time.time(); ff=None
    if prev: os.makedirs(a[1],exist_ok=True)
    else: ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','11','-pix_fmt','yuv420p',a[0]],stdin=subprocess.PIPE)
    STEP="([b,dt])=>new Promise(d=>__rafReal(()=>{try{__film.tick(b,dt);__step(dt*1000);setTimeout(()=>__rafReal(()=>{__hold();d()}),0)}catch(e){d(String(e.stack))}}))"
    for i in range(n):
        bt=-12+i/FPS/P; x=g.evaluate(STEP,[bt,1/FPS])
        if x: print(round(bt,2),x[:300]); break
        if bt>hi: break
        if i%every or bt<lo: continue
        s=base64.b64decode(c.send('Page.captureScreenshot',{'format':'jpeg','quality':80 if prev else 96,'optimizeForSpeed':True,**({} if prev else {'clip':{'x':0,'y':0,'width':1280,'height':720,'scale':1.5}})})['data'])
        if ff: ff.stdin.write(s)
        else: open(f'{a[1]}/{round((bt+12)*100):05d}.jpg','wb').write(s)
        if i%300==0: print(i,n,f'{time.time()-t0:.0f}s',flush=True)
    if ff: ff.stdin.close(); ff.wait()
    print('done',f'{time.time()-t0:.0f}s','missed',g.evaluate('window.__miss||[]'),'errors',err); b.close()

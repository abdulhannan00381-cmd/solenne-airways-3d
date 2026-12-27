"""Offline cloud renderer. usage: python tools/sky/render.py top|dome|band|wisp [--w 4096] [--spp 4] [--crop x,y,w,h] [--budget 150] [--out dir]
Tiles (linear HDR float16 .npy) are kept in --out and skipped when already there, so a run can be repeated until it prints DONE."""
import argparse, base64, json, math, os, sys, time
import numpy as np
from playwright.sync_api import sync_playwright
H=os.path.dirname(os.path.abspath(__file__))
a=argparse.ArgumentParser(); a.add_argument('kind'); a.add_argument('--w',type=int,default=0); a.add_argument('--spp',type=int,default=4)
a.add_argument('--crop',default=''); a.add_argument('--budget',type=float,default=150); a.add_argument('--out',default=''); a.add_argument('--tile',type=int,default=256)
a.add_argument('--cov',type=float,default=-8.0); a.add_argument('--cam',type=float,default=165.0)
A=a.parse_args(); K=A.kind
W={'top':4096,'dome':4096,'band':8192,'wisp':1024}[K] if not A.w else A.w
HH={'top':W,'dome':W//2,'band':W//8,'wisp':W}[K]
EL={'dome':(90,-90),'band':(8,-24)}.get(K,(0,0))
SUN=np.array([-0.68,0.42,-0.60]); SUN/=np.linalg.norm(SUN)
out=A.out or os.path.join(H,'tiles',f'{K}_{W}'); os.makedirs(out,exist_ok=True)
json.dump({'w':W,'h':HH,'tile':A.tile,'crop':A.crop},open(os.path.join(out,'meta.json'),'w'))
cx,cy,cw,ch=map(int,A.crop.split(',')) if A.crop else (0,0,W,HH)
todo=[(x,y) for y in range(cy,cy+ch,A.tile) for x in range(cx,cx+cw,A.tile) if not os.path.exists(f'{out}/{x}_{y}.npy')]
if not todo: print('DONE'); sys.exit()
JS=r'''
([vs,ns,fs,R])=>{const c=document.createElement('canvas');c.width=c.height=4;const g=c.getContext('webgl2',{powerPreference:'high-performance'});window.g=g;
if(!g.getExtension('EXT_color_buffer_float'))throw 'nofloat';g.getExtension('EXT_float_blend');g.getExtension('OES_texture_float_linear');
const mk=f=>{const p=g.createProgram();for(const [t,s] of [[g.VERTEX_SHADER,vs],[g.FRAGMENT_SHADER,f]]){const h=g.createShader(t);g.shaderSource(h,s);g.compileShader(h);if(!g.getShaderParameter(h,g.COMPILE_STATUS))throw g.getShaderInfoLog(h);g.attachShader(p,h)}g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw g.getProgramInfoLog(p);return p};
g.bindVertexArray(g.createVertexArray());
const t=g.createTexture();g.bindTexture(g.TEXTURE_3D,t);g.texStorage3D(g.TEXTURE_3D,1,g.RGBA16F,R,R,R);
g.texParameteri(g.TEXTURE_3D,g.TEXTURE_MIN_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_3D,g.TEXTURE_MAG_FILTER,g.LINEAR);
for(const w of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T,g.TEXTURE_WRAP_R])g.texParameteri(g.TEXTURE_3D,w,g.REPEAT);
const f=g.createFramebuffer();g.bindFramebuffer(g.FRAMEBUFFER,f);const n=mk(ns);g.useProgram(n);g.viewport(0,0,R,R);
for(let z=0;z<R;z++){g.framebufferTextureLayer(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,t,0,z);g.uniform1f(g.getUniformLocation(n,'Z'),(z+.5)/R);g.uniform1f(g.getUniformLocation(n,'R'),R);g.drawArrays(g.TRIANGLES,0,3);if(z%16==0)g.finish()}
window.P=mk(fs);window.F=g.createFramebuffer();const e=g.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}
'''
TILE=r'''
([x,y,S,spp,U])=>{const u=n=>g.getUniformLocation(P,n);if(!window.tx||window.tS!=S){window.tS=S;window.tx=g.createTexture();g.bindTexture(g.TEXTURE_2D,tx);g.texStorage2D(g.TEXTURE_2D,1,g.RGBA32F,S,S)}
g.bindFramebuffer(g.FRAMEBUFFER,F);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,tx,0);g.viewport(0,0,S,S);g.clearColor(0,0,0,0);g.clear(g.COLOR_BUFFER_BIT);
g.useProgram(P);g.uniform2f(u('full'),U.w,U.h);g.uniform2f(u('org'),x,y);g.uniform1f(u('tileH'),S);g.uniform1i(u('MODE'),U.mode);g.uniform2f(u('elev'),U.el[0],U.el[1]);g.uniform3f(u('SUN'),...U.sun);g.uniform1f(u('CAM'),U.cam);g.uniform1f(u('COV'),U.cov);
g.enable(g.BLEND);g.blendFunc(g.ONE,g.ONE);const px=new Float32Array(4);
for(let i=0;i<spp;i++){const a=(i+.5)/spp-.5,b=((i*0.618034+.25)%1)-.5;g.uniform4f(u('J'),a,b,(i*0.754878)%1,i);
 for(let r=0;r<S;r+=64){g.enable(g.SCISSOR_TEST);g.scissor(0,r,S,64);g.drawArrays(g.TRIANGLES,0,3);g.readPixels(0,0,1,1,g.RGBA,g.FLOAT,px)}g.disable(g.SCISSOR_TEST)}
g.disable(g.BLEND);const d=new Float32Array(S*S*4);g.readPixels(0,0,S,S,g.RGBA,g.FLOAT,d);if(g.isContextLost()||g.getError())throw 'gl lost';
const b=new Uint8Array(d.buffer);let s='';for(let i=0;i<b.length;i+=32768)s+=String.fromCharCode.apply(null,b.subarray(i,i+32768));return btoa(s)}
'''
rd=lambda n:open(os.path.join(H,n)).read()
VS='#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}'
t0=time.time()
with sync_playwright() as pw:
    # newest headless shell already on disk (no download); d3d11 ANGLE gives the real GPU
    import glob
    for exe in sorted(glob.glob(os.path.expandvars(r'%LOCALAPPDATA%\ms-playwright\chromium_headless_shell-*\*\chrome-headless-shell.exe')),reverse=True):
        try: b=pw.chromium.launch(executable_path=exe,headless=True,args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']); break
        except Exception as x: print('skip',exe,str(x)[:80])
    pg=b.new_page(); pg.goto('about:blank')
    print(pg.evaluate(JS,[VS,rd('noise.frag'),rd('wisp.frag' if K=='wisp' else 'clouds.frag'),128]),f'{time.time()-t0:.1f}s init',flush=True)
    U=dict(w=W,h=HH,mode=0 if K=='top' else 1,el=[math.radians(e) for e in EL],sun=SUN.tolist(),cam=A.cam,cov=A.cov)
    n=0
    for x,y in todo:
        if time.time()-t0>A.budget: break
        d=np.frombuffer(base64.b64decode(pg.evaluate(TILE,[x,y,A.tile,A.spp,U])),np.float32).reshape(A.tile,A.tile,4)[::-1]/A.spp
        np.save(f'{out}/{x}_{y}.npy',d[...,:4 if K=='wisp' else 3].astype(np.float16)); n+=1
    b.close()
print('DONE' if n==len(todo) else f'{len(todo)-n} tiles left',f'{n} tiles in {time.time()-t0:.0f}s')

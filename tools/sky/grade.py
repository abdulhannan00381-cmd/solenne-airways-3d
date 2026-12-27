"""Assemble tiles -> tone map -> webp/png.  python tools/sky/grade.py <tiles dir> <out file> [quality] [exposure] [finish]"""
import sys, os, json, glob
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS=None
SAT=1.22; CON=1
def tone(c,exp=1.0):
    c=np.maximum(c,0)*exp
    # soft filmic shoulder, keeps hue of the peach highlights
    m=c.max(-1,keepdims=True)+1e-6
    f=lambda x:(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14)
    hue=c/m*f(m); per=f(c)
    c=np.clip(.45*hue+.55*per,0,1)
    l=(c*[.25,.65,.10]).sum(-1,keepdims=True); c=np.clip(l+(c-l)*SAT,0,1)
    s=np.where(c<=.0031308,c*12.92,1.055*np.power(c,1/2.4)-.055)
    return s+(1-s)*np.array([10,27,42])/255*(1-s)**3 # blue floor so the gaps never go black
def finish(im,wrapv):
    """local contrast + S-curve + golden highlights, in place by strips; edges wrap so tiling is kept"""
    h,w=im.shape[:2]; P=96
    L=(im[...,0]*.3+im[...,1]*.59+im[...,2]*.11).astype(np.uint8)
    L=np.pad(L,((P,P),(0,0)),'wrap' if wrapv else 'edge'); L=np.pad(L,((0,0),(P,P)),'wrap')
    I=Image.fromarray(L); b1=np.asarray(I.filter(ImageFilter.GaussianBlur(1.3)))[P:-P,P:-P]; b2=np.asarray(I.filter(ImageFilter.GaussianBlur(28)))[P:-P,P:-P]
    L=L[P:-P,P:-P]; rng=np.random.default_rng(2)
    for y in range(0,h,256):
        z=slice(y,y+256); c=im[z].astype(np.float32); l=L[z].astype(np.float32)
        d=.55*(l-b1[z])+.30*CON*(l-b2[z]); c=np.clip(c+d[...,None],0,255)/255
        if CON>=1:
            m=c.mean(-1,keepdims=True); m2=m+(m*m*(3-2*m)-m)*.12; c=c*(m2/np.maximum(m,1e-3)) # S-curve on brightness, hue kept
            lo,g,b=(-.10,.09,.09) if wrapv else (.03,.0,.0)           # panorama: leave sky and haze neutral
            t=np.clip((c[...,0]-c[...,2]-lo)/.24,0,1)[...,None]      # 1 in sunlit warm areas, 0 in blue shade
            c=c*(1+t*np.array([.03,-.005,-.09])+(1-t)*np.array([.0,g,b]))
        im[z]=np.clip(c*255+rng.random(c.shape[:2]+(1,)),0,255)
    return im
def load(d):
    M=json.load(open(d+'/meta.json')); fs=glob.glob(d+'/*.npy'); S=M['tile']
    xy=[tuple(map(int,os.path.basename(f)[:-4].split('_'))) for f in fs]
    x0=min(x for x,_ in xy); y0=min(y for _,y in xy); w=max(x for x,_ in xy)+S-x0; h=max(y for _,y in xy)+S-y0
    return fs,xy,x0,y0,min(w,M['w']-x0),min(h,M['h']-y0),S
if __name__=='__main__':
    d,out=sys.argv[1:3]; q=int(sys.argv[3]) if len(sys.argv)>3 else 90
    CON=float(sys.argv[5]) if len(sys.argv)>5 else 0  # 0 off, .5 sharpen only, 1 full
    EXP=float(sys.argv[4]) if len(sys.argv)>4 else .55
    fs,xy,x0,y0,w,h,S=load(d); wisp='wisp' in d; rng=np.random.default_rng(1)
    im=np.zeros((h,w,4 if wisp else 3),np.uint8)
    for f,(x,y) in zip(fs,xy):
        t=np.load(f).astype(np.float32)[:h-(y-y0),:w-(x-x0)]
        c=t if wisp else tone(t,EXP)
        im[y-y0:y-y0+S,x-x0:x-x0+S]=np.clip(c*255+rng.random(c.shape[:2]+(1,)),0,255)
    if wisp: # soft haze: wrap-safe blur, premultiplied, opacity capped
        f=im.astype(np.float32)/255; f[...,:3]*=f[...,3:]
        k=lambda n:np.fft.fftfreq(n)**2
        F=np.fft.fft2(f,axes=(0,1)); r2=(k(h)[:,None]+k(w)[None])[...,None]
        b=lambda r:np.fft.ifft2(F*np.exp(-2*np.pi**2*r*r*r2),axes=(0,1)).real # periodic gaussian
        f=np.maximum(.55*b(2.2)+.45*b(7.),0); a=f[...,3:]; f=np.concatenate([f[...,:3]/np.maximum(a,1e-3),a*.8],-1)
        f[...,:3]=np.where(a>.004,f[...,:3],[.93,.93,.96]); im=np.clip(f*255+.5,0,255).astype(np.uint8)
    elif CON: im=finish(im,'top' in d)
    I=Image.fromarray(im); I.save(out,**({'quality':q,'method':6} if out.endswith('webp') else {}))
    print(out,I.size,os.path.getsize(out)//1024,'KB mean sRGB',im.reshape(-1,im.shape[-1]).mean(0).astype(int))

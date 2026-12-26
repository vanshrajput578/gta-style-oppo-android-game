"""Texture work for the cast: skin, eyes, fabric and hair maps. All inputs are CC0 (MakeHuman system assets, MakeHuman community packs skins02) or generated here."""
import os,glob,math,numpy as np
from PIL import Image
MH='/home/user/tools/dl/mh/sys/'; CP=os.environ.get('MH_PACKS','/home/user/tools/dl/mh/packs/')
def load(p,size=None,mode='RGBA'):
    im=Image.open(p).convert(mode)
    if size and im.size!=(size,size): im=im.resize((size,size),Image.LANCZOS if size<im.size[0] else Image.BICUBIC)
    return np.asarray(im,np.float32)/255
def rs(a,w,h=None,how=Image.BICUBIC):
    h=h or w
    if a.ndim==2: return np.array(Image.fromarray(a.astype(np.float32),'F').resize((w,h),how),np.float32)
    return np.stack([rs(a[...,i],w,h,how) for i in range(a.shape[2])],-1)
def box(a,r,ax):
    if r<1: return a
    n=a.shape[ax]; p=[(0,0)]*a.ndim; p[ax]=(r+1,r); c=np.cumsum(np.pad(a,p,mode='edge'),ax,dtype=np.float64); hi=np.take(c,np.arange(2*r+1,2*r+1+n),ax); lo=np.take(c,np.arange(0,n),ax); return ((hi-lo)/(2*r+1)).astype(np.float32)
def blur(a,s):
    if s>10 and min(a.shape[:2])>256: # large radii on a reduced copy
        k=int(min(8,s//4)); h,w=a.shape[:2]; return rs(blur(rs(a,w//k,h//k,Image.BOX),s/k),w,h,Image.BILINEAR)
    r=max(1,int(round(math.sqrt(s*s*12/3+1)/2-.5)))
    for _ in range(3): a=box(box(a,r,0),r,1)
    return a
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lum(c): return c[...,0]*.3+c[...,1]*.55+c[...,2]*.15
def noise(n,s,seed): g=np.random.default_rng(seed).normal(0,1,(n,n)).astype(np.float32); g=wrapblur(g,s); return g/g.std()
def wrapblur(a,s): # tileable gaussian
    n,m=a.shape; fy=np.fft.fftfreq(n)[:,None]; fx=np.fft.rfftfreq(m)[None]; return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*(math.pi*s)**2*(fx*fx+fy*fy)),s=(n,m)).astype(np.float32)
def h2n(h,k,wrap=False): # height -> tangent normal xy, OpenGL convention, image rows go down
    if wrap: gx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5
    else: gx=np.gradient(h,axis=1); gy=np.gradient(h,axis=0)
    x,y=-gx*k,gy*k; z=1/np.sqrt(1+x*x+y*y); return np.stack([x*z,y*z],-1).astype(np.float32)
def raster(uv,at,n,fill=0.0): # uv (T,3,2) with v up, at (T,3,K) -> image (n,n,K+1), last channel = coverage
    K=at.shape[2]; out=np.full((n,n,K+1),fill,np.float32); out[...,K]=0; P=np.stack([uv[...,0]*n-.5,(1-uv[...,1])*n-.5],-1)
    for t in range(len(P)):
        a,b,c=P[t]; x0,y0=np.floor(P[t].min(0)).astype(int); x1,y1=np.ceil(P[t].max(0)).astype(int); x0,y0=max(0,x0),max(0,y0); x1,y1=min(n-1,x1),min(n-1,y1); d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if x1<x0 or y1<y0 or abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); u=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/d; v=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/d; e=.02+1.0/max(1,min(x1-x0+1,y1-y0+1)); m=(u>=-e)&(v>=-e)&(u+v<=1+e)
        if m.any(): q=(1-u-v)[...,None]*at[t,0]+u[...,None]*at[t,1]+v[...,None]*at[t,2]; s=out[y0:y1+1,x0:x1+1]; s[m]=np.concatenate([q[m],np.ones((m.sum(),1))],1)
    return out
def spread(img,it=24): # grow covered texels outwards
    a=img[...,:-1]; w=img[...,-1:]
    for _ in range(it):
        if w.min()>0: break
        aa=np.zeros_like(a); ww=np.zeros_like(w)
        for ax,s in((0,1),(0,-1),(1,1),(1,-1)): aa+=np.roll(a*w,s,ax); ww+=np.roll(w,s,ax)
        k=(w==0)&(ww>0); a=np.where(k,aa/np.maximum(ww,1e-6),a); w=np.where(k,1.0,w)
    return a
SK=lambda d:[p for p in sorted(glob.glob(MH+'skins/'+d+'/*.png')) if not any(k in p for k in('normal','spec','thumb'))][0]
def skin(c,uv,pos,lm,size):
    """c: cast entry; uv (T,3,2), pos (T,3,3) of the body in its canonical stance; lm: landmarks. Returns albedo, normal xy, roughness, scalp mask (all in the MakeHuman body UV)."""
    n=2048; src=c['skin']; A=load(SK(src[0]),n)[...,:3]; Bt=load(SK(src[1]),n)[...,:3]; f=c['g']==0
    base=A*(1-src[2])+Bt*src[2]; ref=load(SK('young_african_male'),n)[...,:3]; P=raster(uv,pos,1024); cov=P[...,3]; P=rs(spread(P,40),n,how=Image.BILINEAR); cov=rs(cov,n)
    x,y,z=P[...,0],P[...,1],P[...,2]; ax=np.abs(x); e=lm['eye']; nt=lm['nose']; mz=lm['mouth']; hd=lm['head']; G=lambda cx,cy,cz,sx,sy,sz:np.exp(-(((ax-cx)/sx)**2+((y-cy)/sy)**2+((z-cz)/sz)**2))
    # natural hairline from the stock scalp painting, face kept clear
    er=lm['ear']; wob=noise(n,7,55)*.0016+noise(n,2.2,56)*.0012; hl=c['hl']; k_=np.interp(ax,[0,.022,.040,.052,.062,.075],[hl,hl+.001,hl+.004,hl-.004,hl-.024,hl-.05]); front=sst(-.004,.006,z-(e[2]+k_)+wob*2)
    bur=np.interp(z,[e[2]-.040,e[2]-.010,e[2]+.012,e[2]+.04],[er[1]-.016,er[1]-.022,er[1]-.034,er[1]-.052]); side=sst(-.005,.004,y-bur+wob*2.5)*sst(.050,.058,ax)*sst(e[2]-.032 if not f else e[2]-.012,e[2]-.018 if not f else e[2]+.0,z+wob); nape=sst(er[1]+.010,er[1]+.022,y)*sst(hd[2]-.052,hd[2]-.030,z+wob*2+np.minimum(ax,.05)*.15); scalp=np.maximum(np.maximum(front,side),nape); q=np.exp(-(((y-er[1]-.002)/.017)**2+((z-er[2])/.031)**2)**2)*sst(er[0]-.016,er[0]-.009,ax); scalp*=1-q; scalp=blur(scalp,1.2)
    # even out stock paint, then set the person's own tone
    skinw=(1-scalp)*np.clip(cov,0,1); big=blur(base*skinw[...,None],90)/np.maximum(blur(skinw,90),.02)[...,None]; base=np.where(cov[...,None]>.4,base,big); det=base/np.maximum(big,.03); det=np.clip(det,.25,1.8); headw=sst(hd[2]-.09,hd[2]-.03,z)
    tone=np.array(c['tone'],np.float32); red=np.array([1.05,.93,.90],np.float32); a=det**.92*tone
    lips=None
    # regional colour: warmer cheeks, nose and ears, cooler beard zone, darker eyelids and knuckles
    w=G(.040,e[1]+.010,e[2]-.030,.022,.03,.02)*.5+G(0,nt[1],nt[2],.016,.02,.014)*.55+sst(lm['earx']-.004,lm['earx']+.006,ax)*sst(e[2]+.03,e[2]+.01,z)*sst(e[2]-.09,e[2]-.06,z)*.5; a*=1+(red-1)*w[...,None]*.7
    lid=G(abs(e[0]),e[1]-.004,e[2]+.002,.022,.02,.013); a*=1-lid[...,None]*np.array([.10,.13,.12])
    # mottling at three scales
    N=np.stack([noise(n,s,31+i) for i,s in enumerate((3.0,9.0,30.0))],-1); a*=1+(N[...,0]*.016+N[...,1]*.018+N[...,2]*.014)[...,None]*np.array([.75,1.0,1.1]); r_=np.random.default_rng(hash(c['id'])%9999 if False else sum(map(ord,c['id']))); fk=np.zeros((n,n),np.float32); q=np.argwhere((headw>.6)&(scalp<.05)); q=q[r_.integers(0,len(q),16 if not f else 9)]; fk[q[:,0],q[:,1]]=1; fk=np.clip(blur(fk,1.7)*22,0,1); a*=1-fk[...,None]*np.array([.22,.32,.36])
    # lips
    lr=(ref*0+load(SK('young_caucasian_female' if f else 'young_caucasian_male'),n)[...,:3]); sat=(lr[...,0]-lr[...,1]); lipm=sst(.27,.40,blur(sat,1.5))*G(0,nt[1]+.015,mz,.034,.05,.020)**.25*(ax<.036)*(np.abs(z-mz)<.024); lipm=blur(lipm,1.5); lc=tone*np.array([.88,.70,.70]) if not f else tone*np.array([.98,.62,.64]); lipn=1+.06*N[...,0:1]; a=a*(1-lipm[...,None]*.78)+lc*lipn*np.clip(det,.6,1.2)*lipm[...,None]*.78
    # beard: density from a painted CC0 beard, individual hairs drawn as short dark strokes
    bd=load(CP+'skins02/skins/jartur69_old_slavic_male_with_genitals_and_beard/Jartur_old_Slavic_Male_with_Genitals_and_beard_lsdif.png',n)[...,:3]; bl=lum(bd); bm=sst(.60,.42,blur(bl,5))*(z<e[2]-.012)*(z>mz-.075)*(y<lm['ear'][1]+.004)*headw*(1-lipm); 
    # split lips, cavity
    h=noise(n,.8,5); hh=box(box(h,2,1),0,0); hairs=sst(.6,1.5,hh/hh.std()); 
    if not f and c['beard']>0:
        k=c['beard']; m=np.clip(blur(bm,3)*1.25,0,1); a*=1-(m*min(k,1)*.27)[...,None]*np.array([1.0,.88,.78]); sk_beard=m*min(k,1)
    # scalp under the hair
    hc=np.array(c['hc'],np.float32); sc=scalp*c['scalp']; g=.75+.5*hairs; a=a*(1-sc[...,None]*.90)+hc*g[...,None]*sc[...,None]*.90
    # normal map: relief recovered from fine painted detail plus pores and lip lines
    hgt=lum(base); hgt=(hgt-blur(hgt,7))/np.maximum(blur(hgt,14),.08); por=noise(n,1.0,77); por=-sst(.7,2.2,por); age=np.clip((c['age']-.45)*2,0,1); fine=hgt*(1-scalp)*(1-lid*.6); hg=fine*(1.4+3.2*age)+por*.10*headw*(1-lipm)+noise(n,1.8,78)*.014+hairs*bm*.12*(0 if f else min(1,c['beard']))
    ll=noise(n,1.0,79); ll=box(ll,5,1); hg=hg+ll/ll.std()*lipm*.10; nr=h2n(hg,1.0)
    # roughness: oily forehead, nose, chin and lids, dry cheeks and hands, moist lips
    r=.58-.13*G(0,e[1]-.01,e[2]+.045,.035,.04,.022)-.17*G(0,nt[1]+.008,nt[2]+.012,.014,.03,.03)-.07*G(.03,e[1],e[2]-.028,.018,.03,.014)-.08*G(0,nt[1]+.012,mz-.030,.015,.03,.012)-.12*lid-.24*lipm+.10*bm*(0 if f else min(1,c['beard']))+.22*scalp+.025*N[...,0]+.03*N[...,1]+por*-.03; r=np.clip(r,.20,.9)
    wet=lm.get('lidline'); 
    a=np.clip(a,0,1)
    if size!=n: a=rs(a,size); nr=rs(nr,size); r=rs(r,size); d=noise(size,.9,91); a*=1+(d*.012)[...,None]
    if not f and c['beard']>0: # single hairs, about 0.2 mm wide, slanting down the face
        k=size/2048; hh=noise(size,.50*max(1,k*.7),6); hh=box(hh,1,1); hh/=hh.std(); st=sst(1.0,1.9,hh+(rs(sk_beard,size)-.75)*.9)*rs(sk_beard,size); a=a*(1-st[...,None]*.62)+(np.array(c['hc'],np.float32)*.9+.02)*st[...,None]*.62
    return dict(alb=np.concatenate([np.clip(a,0,1),np.ones(a.shape[:2]+(1,),np.float32)],-1),nrm=nr,rgh=r),scalp,P,cov
def eyes(col=(.20,.105,.05),n=1024):
    t=load(MH+'eyes/materials/brown_eye.png',n)[...,:3]; yy,xx=np.mgrid[0:n,0:n]/n; o=t.copy(); r_=np.full((n,n),.12,np.float32)
    for cx,cy in((.708,.297),(.291,.709)):
        d=np.hypot(xx-cx,yy-cy); th=np.arctan2(yy-cy,xx-cx); iris=sst(.1165,.1125,d); g=lum(t); g=g/np.maximum(blur(g,16),.02); fib=np.clip(g,.4,2.2)*(1+.25*np.sin(th*61+np.sin(th*17)*2)*.4); rad=d/.115; c=np.array(col,np.float32)*(.55+1.25*sst(.95,.35,rad))[...,None]*fib[...,None]*1.25; c*=(1-.82*sst(.76,1.0,rad))[...,None]; c=np.where((d<.040)[...,None],.004,c); c=c*sst(.036,.042,d)[...,None]+.004
        scl=np.array([.80,.745,.70],np.float32)*(.55+.45*np.clip(t/np.array([.68,.67,.65]),.5,1.15)); scl=scl*(1-.35*sst(.13,.28,d))[...,None]*(1-np.array([.0,.05,.07])*sst(.14,.27,d)[...,None]); k=d<.30; m=iris[...,None]; o=np.where(k[...,None],c*m+scl*(1-m),o)
    return dict(alb=np.concatenate([np.clip(o,0,1),np.ones((n,n,1),np.float32)],-1),nrm=np.zeros((n,n,2),np.float32),rgh=np.full((n,n),.09,np.float32))
def nologo(t):
    """remove the stock print from the t-shirt: strong orange/white marks on blue cloth are filled from the surrounding fabric"""
    rgb=t[...,:3]; blue=(rgb[...,2]>rgb[...,0]*1.35)&(rgb[...,2]>.25); w=blur(blue.astype(np.float32),40); region=w>.45; bad=blur((region&~blue).astype(np.float32),4)>.02; k=(~bad)&blue; low=blur(rgb*k[...,None],24)/np.maximum(blur(k.astype(np.float32),24),.02)[...,None]; g=noise(t.shape[0],.7,1)*.012; m=blur(bad.astype(np.float32),2)[...,None]; out=t.copy(); out[...,:3]=rgb*(1-m)+np.clip(low+g[...,None],0,1)*m; return out
def rdn(p,size): a=load(p,size,'RGB')[...,:2]*2-1; bad=(a>.93).all(-1); a[bad]=0; return a
# ---- tiling fabric details: normal xy, albedo variation, roughness variation
DET=['skin','denim','canvas','jersey','wool','leather','poplin','rubber']
def details(out,n=512):
    yy,xx=np.mgrid[0:n,0:n]; L=[]
    for k in DET:
        slub=noise(n,18,3)*.5+wrapblur(noise(n,.6,4),1); alb=np.zeros((n,n),np.float32); T=2*math.pi/n
        if k=='skin':
            g=np.random.default_rng(8).random((900,2))*n; d=np.full((n,n),1e9,np.float32); d2=d.copy() # cellular pattern of skin
            for a,b in g:
                dx=np.abs(xx-a); dx=np.minimum(dx,n-dx); dy=np.abs(yy-b); dy=np.minimum(dy,n-dy); q=dx*dx+dy*dy; m=q<d; d2=np.where(m,d,np.minimum(d2,q)); d=np.where(m,q,d)
            e=np.sqrt(d2)-np.sqrt(d); h=sst(0,5,e)*.8-np.exp(-d/5.0)*.9; h=wrapblur(h,.8)+noise(n,5,9)*.15; kk=1.1; alb=(h-h.mean())*.05; rg=-(h-h.mean())*.10
        elif k=='denim': # 3/1 twill, warp faced
            f=64; u=(xx*f/n)%1; ph=(xx*f//n); w=((yy*f/n)+ph/3.0)%1; wn=(yy*f/n+ph/3.0)//1; pick=sst(.08,.22,w)*sst(1.0,.86,w); h=pick*np.sin(math.pi*u)**.6; h+=noise(n,1.2,11)*.05; kk=1.5; alb=np.where(pick<.45,.16,0)+noise(n,1.5,12)*.035+slub*.03; col=np.random.default_rng(13).normal(0,.05,f); alb+=col[(ph.astype(int))%f]; rg=(1-pick)*.05
        elif k in('canvas','poplin'):
            f=48 if k=='canvas' else 80; u=xx*f/n; v=yy*f/n; ch=((u//1)+(v//1))%2; hu=np.sin(math.pi*(u%1))**.7; hv=np.sin(math.pi*(v%1))**.7; h=np.where(ch>0,hu*(.55+.45*np.sin(math.pi*(v%1))),hv*(.55+.45*np.sin(math.pi*(u%1)))); r1=np.random.default_rng(21); a1=r1.normal(0,.045,f); a2=r1.normal(0,.045,f); alb=.6*np.where(ch>0,a1[(u//1).astype(int)%f],a2[(v//1).astype(int)%f])+slub*.035+(h-.5)*.10; h=h+noise(n,2,22)*.06; kk=.95 if k=='canvas' else .6; rg=(.5-h)*.08
        elif k=='jersey': # knit loops
            f=56; u=(xx*f/n)%1; v=(yy*f/n)%1; s=np.abs(u-.5)*2; w=(v+s*.55)%1; h=np.sin(math.pi*w)**.8*(1-.55*(s>.86))*sst(0,.25,1-np.abs(s-.45)); h+=noise(n,1.2,31)*.08; kk=1.0; alb=(h-h.mean())*.10+slub*.035+noise(n,2.2,32)*.02; rg=(.5-h)*.06
        elif k=='wool':
            f=64; u=xx*f/n; v=yy*f/n; b=((xx*8//n)%2)*2-1; w=(v+b*(u//1)/3)%1; h=np.sin(math.pi*(u%1))**.7*sst(.05,.3,w)*sst(1,.7,w); fz=noise(n,1.0,41); h=h*.7+fz*.16; kk=1.0; alb=(h-h.mean())*.12+noise(n,1.3,42)*.05+slub*.02; rg=fz*.02
        elif k=='leather':
            g=np.random.default_rng(58).random((520,2))*n; d=np.full((n,n),1e9,np.float32); d2=d.copy()
            for a,b in g:
                dx=np.abs(xx-a); dx=np.minimum(dx,n-dx); dy=np.abs(yy-b); dy=np.minimum(dy,n-dy); q=dx*dx+dy*dy; m=q<d; d2=np.where(m,d,np.minimum(d2,q)); d=np.where(m,q,d)
            h=sst(0,7,np.sqrt(d2)-np.sqrt(d)); h=wrapblur(h,1.0)+noise(n,24,52)*.3; kk=1.4; alb=(h-h.mean())*.08; rg=(1-h)*.10
        else: h=noise(n,1.0,61)*.3+noise(n,4,62)*.3; kk=.5; alb=noise(n,10,63)*.03; rg=noise(n,6,64)*.03
        nn=h2n(h.astype(np.float32),kk,True); L.append(np.stack([nn[...,0]*.5+.5,nn[...,1]*.5+.5,np.clip(.5+alb-alb.mean(),0,1),np.clip(.5+rg-np.mean(rg),0,1)],-1))
    Image.fromarray((np.clip(np.concatenate(L,1),0,1)*255+.5).astype(np.uint8),'RGBA').save(out)
def strands(n=1024,cols=8,seed=3):
    """hair card strips: r=shade, g=strand id, a=coverage; roots at the top. Strips differ in density, last two are wispy."""
    r=np.random.default_rng(seed); S=np.zeros((n,n,4),np.float32); w=n//cols; depth=np.zeros((n,n),np.float32)
    for c in range(cols):
        N=[78,70,62,56,48,40,22,12][c]
        for i in range(N):
            x0=r.uniform(.10,.90); d=r.normal(0,.10); b=r.normal(0,.09); tip=r.uniform(.62,1.0) if c<6 else r.uniform(.5,1); th=(r.uniform(.9,1.7) if c<6 else r.uniform(.8,1.3))*n/1024; sh=r.uniform(.45,1.0); z=r.random(); pinch=r.uniform(.25,.7); ph=r.uniform(0,6.28); t=np.linspace(0,1,n); x=x0+d*t*t+b*np.sin(t*3.0+ph)*t; x=x*(1-pinch*t*t*.5)+.5*pinch*t*t*.5; x=np.clip(x,.03,.97)*w; hw=th*np.clip((tip-t)/.30,0,1)**.7
            for o in range(-3,4):
                xi=np.floor(x).astype(int)+o; a=np.clip(hw-np.abs(xi+.5-x)+.5,0,1); ok=(xi>=0)&(xi<w)&(a>0); yy=np.nonzero(ok)[0]; xx=xi[ok]+c*w; av=a[ok]; dd=depth[yy,xx]; m=(z>=dd); shd=sh*(.80+.20*(1-np.abs(xi[ok]+.5-x[ok])/(hw[ok]+.6)))
                S[yy[m],xx[m],0]=shd[m]*av[m]+S[yy[m],xx[m],0]*(1-av[m]); S[yy[m],xx[m],1]=z; S[yy,xx,3]=np.maximum(S[yy,xx,3],av); depth[yy[m],xx[m]]=np.where(av[m]>.5,z,dd[m])
    m=S[...,3:]>.02; f=blur(S[...,:1]*m,3)/np.maximum(blur(m.astype(np.float32),3),.01); S[...,:1]=np.where(m,S[...,:1]/np.maximum(np.where(S[...,3:]<.999,1,1),.01),f); S[...,0]=np.where(S[...,3]>.02,S[...,0],.6); return S

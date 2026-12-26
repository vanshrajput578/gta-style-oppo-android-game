"""Tileable PBR surface set, generated from periodic noise. Run: blender -b -P textures.py"""
import numpy as np, bpy, os, sys
N=1024; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game','assets','tex'); os.makedirs(OUT,exist_ok=True)
fx=np.fft.fftfreq(N)*N; FR=np.hypot(*np.meshgrid(fx,fx)); FR[0,0]=1
yy,xx=np.mgrid[0:N,0:N]/N
def norm(a): a=a-a.min(); return a/(a.max()+1e-9)
def spec(seed,beta=1.8,lo=1,hi=N,ax=1,ay=1):
    r=np.random.default_rng(seed); f=np.fft.fft2(r.standard_normal((N,N)))
    X,Y=np.meshgrid(fx*ax,fx*ay); R=np.hypot(X,Y); R[0,0]=1
    m=R**(-beta/1.0)*(R>=lo)*(R<=hi); m[0,0]=0
    a=np.fft.ifft2(f*m).real; a/=a.std()+1e-9; return np.clip(a*0.18+0.5,0,1)
def blur(a,s):
    return np.fft.ifft2(np.fft.fft2(a)*np.exp(-2*(np.pi*FR*s/N)**2)).real
def worley(seed,n,k=2,jx=1.0,grid=True):
    r=np.random.default_rng(seed); P=[];ID=[]
    c=(np.stack(np.meshgrid(np.arange(n),np.arange(n)),-1).reshape(-1,2)+0.5+(r.random((n*n,2))-0.5)*jx)/n
    d1=np.full((N,N),9.);d2=np.full((N,N),9.);idm=np.zeros((N,N),int); w=2.2/n
    for i,(px,py) in enumerate(c):
        for ox in(-1,0,1):
            for oy in(-1,0,1):
                x,y=px+ox,py+oy
                x0,x1=int(max(0,(x-w)*N)),int(min(N,(x+w)*N)); y0,y1=int(max(0,(y-w)*N)),int(min(N,(y+w)*N))
                if x0>=x1 or y0>=y1: continue
                d=np.hypot(xx[y0:y1,x0:x1]-x,yy[y0:y1,x0:x1]-y)*n
                a,b=d1[y0:y1,x0:x1],d2[y0:y1,x0:x1]
                m=d<a; b[:]=np.where(m,a,np.minimum(b,d)); idm[y0:y1,x0:x1][m]=i; a[:]=np.minimum(a,d)
    return d1,d2,idm
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def mix(a,b,t): return a*(1-t[...,None])+b*t[...,None]
def col(*c): return np.ones((N,N,3))*np.array(c)
def warp(a,dx,dy):
    X=((xx*N+dx).astype(int))%N; Y=((yy*N+dy).astype(int))%N; return a[Y,X]
fine=spec(1,0.35,60); mid=spec(2,1.2,6,200); big=spec(3,1.9,1,40); stain=spec(4,2.0,2,120); streak=spec(5,1.5,2,300,ax=1,ay=9)
S=[]
def asphalt():
    d1,d2,i=worley(11,110,jx=1); r=np.random.default_rng(3).random(110*110)
    peb=ss(.75,.15,d1)*(.5+.5*r[i]); c=col(.115,.115,.12)*(0.72+.75*peb[...,None]*r[i][...,None]+.35*(fine[...,None]-.5))
    c=c*(.8+.45*big[...,None]); dA,dB,_=worley(12,5); cr=ss(.014,.0,(dB-dA)+.05*(mid-.5))*ss(.60,.74,spec(13,2,1,12)); 
    c=mix(c,col(.055,.055,.056),cr*.6); h=.55*peb+.25*mid-.4*cr+.5*big; return c,h,.86-.12*peb+.1*(mid-.5),5
def paving():
    n=5; u=(xx*n)%1; v=(yy*n)%1; ix=(xx*n).astype(int); iy=(yy*n).astype(int); e=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
    g=ss(.012,.035,e+.006*(mid-.5)); r=np.random.default_rng(8).random((n,n))[iy,ix]; c=col(.42,.40,.37)*(.82+.3*r[...,None])*(.8+.4*stain[...,None])*(.9+.25*fine[...,None])
    c=mix(col(.13,.125,.11),c,g); return c,.9*g+.12*mid+.08*r+.05*fine,.78-.1*r+.12*(1-g),6
def plaster():
    c=col(.80,.79,.77)*(.88+.2*big[...,None])*(.95+.1*fine[...,None]); s=ss(.55,.85,streak)*.5; c=mix(c,col(.42,.40,.36),s)
    dA,dB,_=worley(21,4); cr=ss(.02,0,(dB-dA)+.06*(mid-.5))*ss(.55,.7,big); c=mix(c,col(.3,.28,.25),cr*.7); return c,.35*mid+.25*fine+.2*big-.6*cr,.88+.05*(mid-.5),3
def brick():
    ny,nx=16,8; v=yy*ny; row=v.astype(int); u=(xx*nx+.5*(row%2)); ix=u.astype(int)%nx; fu,fv=u%1,v%1
    e=np.minimum(np.minimum(fu,1-fu)*2.2,np.minimum(fv,1-fv)); g=ss(.05,.13,e+.05*(mid-.5)); r=np.random.default_rng(9).random((ny,nx))[row%ny,ix]
    c=mix(col(.46,.19,.12),col(.60,.31,.19),r)*(.75+.5*mid[...,None]); c=mix(col(.55,.52,.47)*(.8+.3*fine[...,None]),c,g); c=mix(c,col(.2,.17,.15),.45*ss(.55,.8,stain)); return c,g*(.8+.2*r)+.18*mid+.1*fine,.88-.06*r,7
def concrete():
    n=4; v=(yy*n)%1; e=np.minimum(v,1-v); g=ss(.0,.02,e); c=col(.50,.49,.47)*(.75+.5*big[...,None])*(.9+.2*fine[...,None]); c=mix(c,col(.24,.235,.22),.75*ss(.52,.85,streak)); d1,_,_=worley(31,26); hole=ss(.16,.08,d1)*ss(.5,.6,mid); return mix(c,c*.6,1-g),.4*mid+.2*fine+.5*g-.7*hole,.82+.1*(mid-.5),4
def roof():
    d1,_,i=worley(41,70); r=np.random.default_rng(4).random(4900)[i]; c=mix(col(.30,.29,.28),col(.47,.45,.42),r)*(.6+.6*ss(.9,.2,d1)[...,None])*(.75+.5*big[...,None]); return c,ss(.9,.1,d1)*(.4+.6*r),.93-.05*r,5
def corr():
    w=.5+.5*np.sin(xx*2*np.pi*20); rust=ss(.52,.72,.6*stain+.4*streak); c=mix(col(.56,.60,.62)*(.8+.3*big[...,None]),mix(col(.30,.13,.06),col(.48,.24,.10),mid),rust); e=((yy*2)%1); lap=ss(.015,0,np.minimum(e,1-e)); return mix(c,c*.4,lap),w*1.4+.1*mid*rust-.3*lap,.42+.42*rust,9
def sand():
    ph=yy*2*np.pi*11+3.0*np.sin(xx*2*np.pi*2+2)+5*(big-.5)*2; rp=.5+.5*np.sin(ph); c=col(.76,.62,.43)*(.84+.18*rp[...,None])*(.9+.2*fine[...,None])*(.9+.2*big[...,None]); return c,.55*rp**1.5+.3*mid+.16*fine,.95-.03*rp,4
def grass():
    b=spec(51,.6,30,400,ax=2.6,ay=.8); b2=spec(52,.6,30,400,ax=.9,ay=2.2); t=norm(np.maximum(b,b2)); c=mix(col(.05,.085,.022),col(.20,.27,.085),ss(.25,.85,t)); c=mix(c,col(.34,.33,.13),.45*ss(.55,.8,stain)); return c,t+.4*mid,.92-.1*t,6
def rock():
    q=warp(spec(61,1.7,2,256,ax=.45,ay=2.2),60*(big-.5),90*(mid-.5)); d1,d2,_=worley(62,4); cr=ss(.07,0,warp(d2-d1,120*(mid-.5),160*(stain-.5)))*ss(.42,.6,big); st=.5+.5*np.sin((yy*7+.35*np.sin(xx*2*np.pi)+.9*(big-.5))*2*np.pi)
    c=mix(col(.30,.22,.17),col(.56,.42,.32),ss(.2,.85,.6*q+.4*st)); c=mix(c,col(.10,.08,.07),cr*.85); c=mix(c,col(.17,.22,.08),.5*ss(.6,.8,stain)); return c*(.85+.3*fine[...,None]),1.0*q+.45*st+.3*mid-1.1*cr,.88+.05*q-.05,11
def dirt():
    d1,_,i=worley(71,24); r=np.random.default_rng(5).random(576)[i]; st=ss(.02,-.06,d1-.12-.26*r+.25*(mid-.5))*(r>.55); c=col(.33,.235,.155)*(.7+.6*mid[...,None])*(.85+.3*fine[...,None]); c=mix(c,col(.42,.38,.33),st*.8); return c,.7*mid+.5*big+.6*st+.15*fine,.93-.1*st,6
def wood():
    n=7; u=xx*n; ix=u.astype(int); f=u%1; e=np.minimum(f,1-f); g=ss(.01,.04,e); r=np.random.default_rng(6).random(n)[ix%n]; gr=spec(81,1.1,3,400,ax=.6,ay=12); c=mix(col(.23,.145,.085),col(.46,.32,.20),ss(.2,.8,gr))*(.72+.5*r[...,None]); return mix(col(.05,.04,.03),c,g),g+.25*gr,.72+.15*(gr-.5),5
def tiles():
    ny,nx=8,8; v=yy*ny; row=v.astype(int); u=xx*nx+.5*(row%2); f=u%1; fv=v%1; ix=u.astype(int)%nx; r=np.random.default_rng(7).random((ny,nx))[row%ny,ix]; arc=np.sqrt(np.clip(1-((f-.5)*2)**2,0,1)); h=arc*.7+(1-fv)*.9; c=mix(col(.42,.16,.09),col(.62,.30,.17),r)*(.7+.5*mid[...,None])*(.45+.55*ss(0,.18,1-fv)[...,None])*(.5+.5*ss(0,.4,arc)[...,None]); c=mix(c,col(.12,.13,.09),.5*ss(.6,.8,stain)); return c,h,.80,10
def mosaic():
    w=.5+.5*np.sin((yy*3+.16*np.sin(xx*2*np.pi*2))*2*np.pi); n=36; u=(xx*n)%1; v=(yy*n)%1; g=ss(.04,.14,np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))); r=np.random.default_rng(10).random((n,n))[(yy*n).astype(int),(xx*n).astype(int)]; W=w[((yy*n).astype(int)*N//n)%N,((xx*n).astype(int)*N//n)%N]
    c=mix(col(.72,.68,.60),col(.13,.27,.30),(W>.52)*1.0)*(.75+.4*r[...,None])*(.8+.35*stain[...,None]); return mix(col(.20,.19,.17),c,g),g*.8+.15*r+.1*mid,.55-.15*r+.25*(1-g),4
def metal():
    ch=ss(.66,.74,.7*stain+.3*mid); c=mix(col(.80,.80,.80)*(.93+.1*big[...,None]),mix(col(.25,.11,.05),col(.42,.21,.10),mid),ch); return c,.12*mid-.25*ch,.38+.45*ch,3
def bark():
    q=warp(spec(91,1.0,4,300,ax=.45,ay=3.2),40*(big-.5),0); c=mix(col(.10,.075,.055),col(.36,.29,.22),ss(.2,.85,q)); c=mix(c,col(.20,.25,.11),.4*ss(.55,.8,stain)); return c,q*1.4+.2*mid,.94,9
F=[asphalt,paving,plaster,brick,concrete,roof,corr,sand,grass,rock,dirt,wood,tiles,mosaic,metal,bark]
def save(name,a):
    H,W=a.shape[:2]; im=bpy.data.images.new(name,W,H,alpha=True); im.alpha_mode='CHANNEL_PACKED'; im.colorspace_settings.name='Non-Color'
    b=np.ones((H,W,4),np.float32); b[...,:a.shape[2]]=np.clip(a,0,1)[::-1]; im.pixels.foreach_set(b.ravel()); im.filepath_raw=os.path.join(OUT,name+'.png'); im.file_format='PNG'; im.save(); bpy.data.images.remove(im)
def srgb(c): c=np.clip(c,0,1); return np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
A=[];M=[]; R=1024; SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'src_tex')
# photoscans (Poly Haven, CC0) for every layer that has one; brightness is matched to the hand-made layer so tints keep working
SCAN=dict(asphalt='asphalt_04',paving='large_grey_tiles',plaster='painted_plaster_wall',brick='red_brick',concrete='dirty_concrete',roof='gravel_floor_02',corr='worn_corrugated_iron',sand='aerial_beach_01',grass='leafy_grass',rock='rock_face_03',dirt='dirt_floor',wood='weathered_planks',tiles='clay_roof_tiles_02',bark='bark_brown_02')
def load(n,m):
    im=bpy.data.images.load(os.path.join(SRC,'%s_%s.jpg'%(n,m))); im.colorspace_settings.name='Non-Color'; w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); assert w==R and h==R,(n,w,h); return a.reshape(h,w,4)[::-1,:,:3]
def lin(c): return np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
def down(a): return a.reshape(R,N//R,R,N//R,-1).mean((1,3))
for f in F:
    c,h,r,s=f(); h=h-h.mean(); gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; k=f.__name__
    if k in SCAN:
        q=lin(load(SCAN[k],'Diffuse')); old=c.mean((0,1)); new=q.mean((0,1)); tinted=k in('asphalt','paving','plaster','concrete','roof','corr'); g=old/new if tinted else np.ones(3)*old.mean()/new.mean()
        if k in('brick','grass','tiles'): g=(old/new)**.5*np.ones(3)
        q=q*g
        if k=='plaster': q=np.clip(q.mean((0,1))+(q-q.mean((0,1)))*1.5,0,1)*(.86+.22*big[...,None])*(1-.22*ss(.62,.9,streak)[...,None])
        if k=='sand': q=q*(.9+.2*fine[...,None])
        nm=load(SCAN[k],'nor_gl')[...,:2]; ro=load(SCAN[k],'Rough')[...,0]; ao=load(SCAN[k],'AO')[...,0]; A.append(srgb(q)); M.append(np.dstack([nm,np.clip(ro,.12,1),np.clip(ao,.2,1)])); print('scan',k,'gain',np.round(g,2),flush=True); continue
    l=np.sqrt(gx**2+gy**2+1); ao=np.clip(1-1.5*np.clip(blur(h,10)-h,0,1)-.8*np.clip(blur(h,3)-h,0,1),.25,1)
    A.append(srgb(down(c))); M.append(down(np.stack([-gx/l*.5+.5,gy/l*.5+.5,np.clip(r,.05,1)*np.ones((N,N)),ao],-1))); print('tex',k,flush=True)
g=lambda L:np.concatenate([np.concatenate(L[i*4:i*4+4],1) for i in range(4)],0)
save('surf_albedo',g(A)); save('surf_nrm',g(M))
# general noise for shaders: R fbm, G cellular, B streaks, A white
d1,_,_=worley(99,9); nz=np.stack([norm(spec(101,1.7,1,200)),norm(d1),streak,np.random.default_rng(1).random((N,N))],-1); save('noise',nz.reshape(256,4,256,4,4).mean((1,3)) if False else nz[::4,::4])

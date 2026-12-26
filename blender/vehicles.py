"""Original vehicles for Varsha Bay, modelled in code.   blender -b -P vehicles.py [-- hatch,sedan ...] [--fast]
Every car body is one smooth implicit surface (fillets, crown and character lines are part of the field), so normals are exact at
every level of detail. Panels, glass, lamps, grilles and shut lines are cut into that surface and then given real depth.
Axes: x left, y up, z forward (right-handed). Four explicit levels of detail are written per vehicle, body and glass separately.
Material codes (uv2.x): 0 paint 1 glass 2 chrome 3 black trim 4 head lamp 5 tail lamp 6 indicator 7 seat cloth 8 tyre 9 plate 10 beacon red 11 beacon blue 12 second paint
13 alloy 14 underbody 15 canvas 16 brake caliper 17 gloss black 18 grille mesh 19 clear lens 20 red lens 21 headliner 22 cabin plastic 23 dials and screen 24 brake disc 25 lamp housing 26 light guide 27 mirror glass 28 carpet and door card 29 steel wheel
Colour: r ambient occlusion, g and b free per code."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,bmesh,math,json,time,struct,numpy as np,mb
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game','assets','models'); ARG=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; FAST='--fast' in ARG; ONLY=[a for q in ARG if not q.startswith('--') for a in q.split(',')]
A=np.array; NQ=4
HM=[.034,.055,.11,.26]      # longest edge next to a cut, per level
HULL=[6000,2000,700,220]    # triangles of half a body shell before cutting
# ------------------------------------------------------------------ curves and fields
def tab(pts,s=.05,n=1600):
    """smooth curve through control points: monotone cubic, then blurred so highlights flow"""
    xs,ys=A([p[0] for p in pts],float),A([p[1] for p in pts],float)
    if xs[0]>xs[-1]: xs,ys=xs[::-1],ys[::-1]
    h=np.diff(xs); d=np.diff(ys)/h; m=np.zeros(len(xs)); m[0],m[-1]=d[0],d[-1]
    for i in range(1,len(xs)-1): m[i]=0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i])
    pad=max(s*4,.02); X=np.linspace(xs[0]-pad,xs[-1]+pad,n); i=np.clip(np.searchsorted(xs,X)-1,0,len(h)-1); t=(X-xs[i])/h[i]; tc=np.clip(t,0,1)
    Y=(2*tc**3-3*tc**2+1)*ys[i]+(tc**3-2*tc**2+tc)*h[i]*m[i]+(-2*tc**3+3*tc**2)*ys[i+1]+(tc**3-tc**2)*h[i]*m[i+1]; Y=np.where(X<xs[0],ys[0]+m[0]*(X-xs[0]),np.where(X>xs[-1],ys[-1]+m[-1]*(X-xs[-1]),Y))
    if s>0:
        dx=X[1]-X[0]; k=int(3*s/dx)+1; w=np.exp(-.5*(np.arange(-k,k+1)*dx/s)**2); w/=w.sum(); E=np.concatenate([Y[0]+(Y[1]-Y[0])*np.arange(-k,0),Y,Y[-1]+(Y[-1]-Y[-2])*np.arange(1,k+1)]); Y=np.convolve(E,w,'valid')
    return lambda x: np.interp(x,X,Y)
def smax(a,b,r): return np.maximum(a,b)+np.maximum(r-np.abs(a-b),0)**2/(4*r)
def smin(a,b,r): return -smax(-a,-b,r)
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def grad(f,P,e=.0015):
    G=np.empty_like(P)
    for i in range(3): d=np.zeros(3); d[i]=e; G[:,i]=(f(*(P+d).T)-f(*(P-d).T))/(2*e)
    return G
def unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def proj(f,P,it=3,mx=.02):
    P=P.copy()
    for _ in range(it): G=grad(f,P); s=f(*P.T)/np.maximum((G*G).sum(1),.05); P-=G*np.clip(s,-mx,mx)[:,None]
    return P
def cast(f,o,d,t1=6.,st=.02):
    """first hit of rays with the field from outside"""
    o,d=np.atleast_2d(A(o,float)),A(d,float); d=np.broadcast_to(unit(d),o.shape); n=len(o); lo=np.zeros(n); hit=np.zeros(n,bool)
    for t in np.arange(0,t1,st):
        q=~hit; v=np.full(n,1.); v[q]=f(*(o[q]+d[q]*t).T); new=q&(v<0); hit|=new; lo[q&~new]=t
    hi=lo+st
    for _ in range(12): m=(lo+hi)/2; v=f(*(o+d*m[:,None]).T)<0; hi=np.where(v,m,hi); lo=np.where(v,lo,m)
    return o+d*hi[:,None]
def loop(pts,n=6):
    """closed outline from (u,v[,r]) corners, each corner rounded with its own radius"""
    pts=[p for i,p in enumerate(pts) if math.dist(p[:2],pts[i-1][:2])>1e-6]; out=[]; m=len(pts)
    for i in range(m):
        p=A(pts[i][:2],float); r=pts[i][2] if len(pts[i])>2 else .02; a=A(pts[i-1][:2],float)-p; b=A(pts[(i+1)%m][:2],float)-p; la,lb=np.linalg.norm(a),np.linalg.norm(b); a/=la; b/=lb; c=np.clip(a@b,-1,1); ang=math.acos(c); t=min(r/math.tan(ang/2) if ang>.05 else 0,la*.48,lb*.48)
        if t<1e-4 or ang>3.1: out.append(p); continue
        k=max(2,n)
        for q in np.linspace(0,1,k): out.append((p+a*t)*(1-q)**2+p*2*q*(1-q)*(1-.10)+((p+a*t)+(p+b*t))*.10*q*(1-q)+(p+b*t)*q*q)
    return A(out)
def sdl(Q,u,v,closed=True):
    """signed distance to a closed outline (negative inside), or plain distance to an open line"""
    d=np.full(u.shape,1e9); s=np.ones(u.shape); n=len(Q); a_=Q; b_=np.roll(Q,-1,0)
    if not closed: a_,b_=Q[:-1],Q[1:]
    for a,b in zip(a_,b_):
        e=b-a; wx,wy=u-a[0],v-a[1]; t=np.clip((wx*e[0]+wy*e[1])/(e@e+1e-12),0,1); d=np.minimum(d,(wx-e[0]*t)**2+(wy-e[1]*t)**2)
        if closed: c1=v>=a[1]; c2=v<b[1]; c3=e[0]*wy>e[1]*wx; s=np.where((c1&c2&c3)|(~c1&~c2&~c3),-s,s)
    return s*np.sqrt(d) if closed else np.sqrt(d)
# ------------------------------------------------------------------ meshing
def snets(f,lo,hi,h):
    """naive surface nets of f<0"""
    ax=[np.arange(l-h*.5,u+h*1.5,h) for l,u in zip(lo,hi)]; n=[len(a) for a in ax]; F=np.empty(n,np.float32); Y,Z=np.meshgrid(ax[1],ax[2],indexing='ij')
    for i0 in range(0,n[0],8): X=ax[0][i0:i0+8,None,None]; sh=(X.shape[0],)+Y.shape; F[i0:i0+8]=f(np.broadcast_to(X,sh).ravel(),np.broadcast_to(Y,sh).ravel(),np.broadcast_to(Z,sh).ravel()).reshape(sh)
    S=F<0; m=[k-1 for k in n]; cnt=np.zeros(m,np.float32); acc=np.zeros(m+[3],np.float32); org=A([a[0] for a in ax])
    for a in range(3):
        b,c=(a+1)%3,(a+2)%3
        for db in(0,1):
            for dc in(0,1):
                s0=[None]*3; s1=[None]*3; s0[a]=slice(0,n[a]-1); s1[a]=slice(1,n[a]); s0[b]=s1[b]=slice(db,db+m[b]); s0[c]=s1[c]=slice(dc,dc+m[c]); F0,F1=F[tuple(s0)],F[tuple(s1)]; x=(F0<0)!=(F1<0); t=np.where(x,F0/np.where(x,F0-F1,1),0); cnt+=x; acc[...,a]+=t; acc[...,b]+=x*db; acc[...,c]+=x*dc
    on=cnt>0; idx=np.full(m,-1,np.int64); idx[on]=np.arange(on.sum()); C=np.argwhere(on); P=org+(C+acc[on]/cnt[on][:,None])*h; T=[]
    for a in range(3):
        b,c=(a+1)%3,(a+2)%3; s0=[slice(None)]*3; s1=[slice(None)]*3; s0[a]=slice(0,n[a]-1); s1[a]=slice(1,n[a]); x=S[tuple(s0)]!=S[tuple(s1)]; E=np.argwhere(x); ok=(E[:,b]>0)&(E[:,b]<n[b]-1)&(E[:,c]>0)&(E[:,c]<n[c]-1); E=E[ok]; ins=S[tuple(s0)][tuple(E.T)]
        def ix(ob,oc): q=E.copy(); q[:,b]+=ob; q[:,c]+=oc; return idx[tuple(q.T)]
        q=np.stack([ix(-1,-1),ix(0,-1),ix(0,0),ix(-1,0)],1); q=np.where(ins[:,None],q,q[:,::-1]); T+=[q[:,[0,1,2]],q[:,[0,2,3]]]
    return P,np.concatenate(T)
def decimate(P,T,n):
    if len(T)<=n: return P,T
    me=bpy.data.meshes.new('d'); me.from_pydata(P.tolist(),[],T.tolist()); o=bpy.data.objects.new('d',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=n/len(T); m.use_collapse_triangulate=True; dg=bpy.context.evaluated_depsgraph_get(); e=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); q=np.empty(len(e.vertices)*3); e.vertices.foreach_get('co',q); t=A([p.vertices[:] for p in e.polygons if len(p.vertices)==3]); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bpy.data.meshes.remove(e); return q.reshape(-1,3),t
def clean(P,T):
    T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; ar=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1); T=T[ar>1e-9]; u,i=np.unique(T,return_inverse=True); return P[u],i.reshape(-1,3)
def edges(T):
    E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); K=np.sort(E,1); u,i=np.unique(K,axis=0,return_inverse=True); return u,i.reshape(3,-1).T
def split(P,T,mk,M,u,ei):
    """split marked unique edges at points M; ei maps triangle edges to unique ones"""
    mid=np.full(len(u),-1); mid[mk]=len(P)+np.arange(mk.sum()); P=np.concatenate([P,M]); m=mid[ei]; b=(m>=0); n=b.sum(1); out=[T[n==0]]
    for k in range(3):
        r=[(k+q)%3 for q in range(3)]; a,b_,c=T[:,r[0]],T[:,r[1]],T[:,r[2]]; e0,e1,e2=m[:,r[0]],m[:,r[1]],m[:,r[2]]
        s=(n==1)&(e0>=0); out+=[np.stack([a[s],e0[s],c[s]],1),np.stack([e0[s],b_[s],c[s]],1)]
        s=(n==2)&(e2<0); out.append(np.stack([e0[s],b_[s],e1[s]],1)); la=np.linalg.norm(P[a]-P[e1],axis=1); lb=np.linalg.norm(P[e0]-P[c],axis=1); q=s&(la<lb); w=s&~q; out+=[np.stack([a[q],e0[q],e1[q]],1),np.stack([a[q],e1[q],c[q]],1),np.stack([a[w],e0[w],c[w]],1),np.stack([e0[w],e1[w],c[w]],1)]
    s=n==3; a,b_,c=T[s].T; x,y,z=m[s].T; out+=[np.stack(q,1) for q in((a,x,z),(x,b_,y),(z,y,c),(x,y,z))]; return P,np.concatenate(out)
def refine(P,T,g,h,f=None,it=7):
    for _ in range(it):
        u,ei=edges(T); G=g(P); a,b=P[u[:,0]],P[u[:,1]]; L=np.linalg.norm(a-b,axis=1); ga,gb=np.abs(G[u[:,0]]),np.abs(G[u[:,1]]); mk=(L>h)&((np.minimum(ga,gb)<L*.45)|((G[u[:,0]]<0)!=(G[u[:,1]]<0)))
        if not mk.any(): break
        M=(a[mk]+b[mk])/2; M=proj(f,M,2) if f is not None else M; P,T=split(P,T,mk,M,u,ei)
    return P,T
def cutline(P,T,g,f=None,snap=.16):
    """insert vertices along g=0"""
    G=g(P); u,ei=edges(T); a,b=u[:,0],u[:,1]; x=(G[a]<0)!=(G[b]<0); t=np.where(x,G[a]/np.where(x,G[a]-G[b],1),.5); P=P.copy(); on=np.zeros(len(P),bool); C=P[a]+(P[b]-P[a])*t[:,None]
    for e,w in((a,x&(t<snap)),(b,x&(t>1-snap))): P[e[w]]=C[w]; on[e[w]]=True
    G=np.where(on,0,G); mk=x&~on[a]&~on[b]
    if not mk.any(): return P,T
    M=C[mk]; M=proj(f,M,1) if f is not None else M; return split(P,T,mk,M,u,ei)
def border(T):
    """directed boundary edges"""
    E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); k=E[:,0]*10**7+E[:,1]; r=E[:,1]*10**7+E[:,0]; return E[~np.isin(k,r)]
def angnorm(P,T,ang):
    """corner normals smoothed below an angle; returns split P,N,T"""
    F=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); fu=unit(F); K=np.round(P*20000).astype(np.int64); _,pi=np.unique(K,axis=0,return_inverse=True); pi=pi.ravel(); c=pi[T].ravel(); fi=np.repeat(np.arange(len(T)),3); o=np.argsort(c,kind='stable'); st=np.flatnonzero(np.r_[True,np.diff(c[o])>0]); en=np.r_[st[1:],len(o)]; N=np.empty((len(c),3)); ca=math.cos(math.radians(ang))
    for a,b in zip(st,en): q=o[a:b]; k=fi[q]; w=(fu[k]@fu[k].T)>ca; N[q]=w@F[k]
    return P[T].reshape(-1,3),unit(N),np.arange(len(c)).reshape(-1,3)
# ------------------------------------------------------------------ output buffers
class Buf:
    def __init__(s): s.q={'body':[],'glass':[]}
    def add(s,P,T,code,N=None,uv=None,g=0.,b=0.,surf='body',mir=True,ang=36,ao=1.):
        P=np.asarray(P,float); T=np.asarray(T)
        if len(T)==0: return
        if N is None:
            if uv is not None: uv=np.asarray(uv,float)[T].reshape(-1,2)
            if isinstance(g,np.ndarray): g=g[T].ravel()
            P,N,T=angnorm(P,T,ang)
        uv=np.stack([P[:,2]+.6*P[:,0],P[:,1]],1) if uv is None else np.asarray(uv,float); n=len(P); C=np.ones((n,4)); C[:,0]=ao; C[:,1]=g; C[:,2]=b; code=np.broadcast_to(np.asarray(code,float),(n,))
        s.q[surf].append((P,N,T,uv,C,code))
        if mir: m=A([-1,1,1]); s.q[surf].append((P*m,N*m,T[:,::-1],uv,C,code))
    def grid(s,P,code,close=False,flip=False,uv=None,**k):
        P=np.asarray(P,float); n,m=P.shape[:2]; i,j=np.meshgrid(np.arange(n-1),np.arange(m if close else m-1),indexing='ij'); i,j=i.ravel(),j.ravel(); j1=(j+1)%m; q=np.stack([i*m+j,i*m+j1,(i+1)*m+j1,(i+1)*m+j],1); q=q[:,::-1] if flip else q; s.add(P.reshape(-1,3),np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]),code,uv=None if uv is None else np.asarray(uv).reshape(-1,2),**k)
    def tube(s,path,r,code,n=8,cap=True,up=None,flat=1.,**k):
        """round or flattened tube along a path; r may vary"""
        X=A(path,float); m=len(X); r=np.broadcast_to(np.asarray(r,float),(m,)); t=unit(np.gradient(X,axis=0)); u=A(up if up is not None else ((0,1,0) if abs(t[m//2][1])<.9 else (1,0,0)),float); a=unit(np.cross(t,u)); b=np.cross(a,t); th=np.arange(n)*2*math.pi/n; R=X[:,None]+r[:,None,None]*(np.cos(th)[None,:,None]*a[:,None]+flat*np.sin(th)[None,:,None]*b[:,None]); s.grid(R,code,close=True,flip=True,**k)
        if cap:
            for e,fl in((0,False),(m-1,True)): T=A([(0,i,i+1) for i in range(1,n-1)]); s.add(R[e],T[:,::-1] if fl else T,code,**k)
    def lathe(s,c,prof,code,n=24,axis=(1,0,0),uv=None,a0=0.,a1=2*math.pi,**k):
        """profile of (radius, distance along axis) turned about an axis; code may be a list per segment. Going along +axis faces outwards"""
        c=A(c,float); ax=unit(A(axis,float)); a=unit(np.cross((0,0,1.) if abs(ax[2])<.9 else (1.,0,0),ax)); b=np.cross(ax,a); th=np.linspace(a0,a1,n+1); R=np.cos(th)[:,None]*a+np.sin(th)[:,None]*b; P=[c+ax*x+R*r for r,x in prof]; cs=code if isinstance(code,(list,tuple)) else [code]*(len(prof)-1); i=0
        while i<len(cs):
            j=i
            while j<len(cs) and cs[j]==cs[i]: j+=1
            s.grid(P[i:j+1],cs[i],uv=None if uv is None else [[(q,uv[a]) for q in th/(2*math.pi)] for a in range(i,j+1)],**k); i=j
    def box(s,c,sz,code,r=None,bev=0.,**k):
        x,y,z=[q/2 for q in sz]; R=A(r) if r is not None else np.eye(3); bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=(2*x,2*y,2*z),verts=bm.verts)
        if bev>0: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,x*.9,y*.9,z*.9),segments=2 if bev>.012 else 1,affect='EDGES',profile=.6)
        bmesh.ops.triangulate(bm,faces=bm.faces); bm.verts.index_update(); P=A([v.co[:] for v in bm.verts]); T=A([[v.index for v in f.verts] for f in bm.faces]); bm.free(); s.add(A(c)+P@R.T,T,code,ang=50 if bev>0 else 30,**k)
    def blob(s,f,lo,hi,h,n,code,codef=None,cuts=(),hm=.03,half=False,**k):
        """implicit solid, decimated, with exact normals. codef(P)->codes per triangle centre"""
        P,T=snets(f,lo,hi,h); P=proj(f,P,2,h); P,T=decimate(P,T,n*(2 if half else 1)); P=proj(f,P,2,h)
        for g in cuts: P,T=refine(P,T,g,hm,f); P,T=cutline(P,T,g,f)
        if half: P,T=cutline(P,T,lambda p:p[:,0]); T=T[P[T].mean(1)[:,0]>0]
        P,T=clean(P,T); N=unit(grad(f,P)); c=codef(P[T].mean(1)) if codef else np.full(len(T),code)
        for q in np.unique(c): p,t=clean2(P,T[c==q]); s.add(P[p],t,q,N=N[p],**k)
def clean2(P,T): u,i=np.unique(T,return_inverse=True); return u,i.reshape(-1,3)
def rx(a): c,s_=math.cos(a),math.sin(a); return A([[1,0,0],[0,c,-s_],[0,s_,c]])
def ry(a): c,s_=math.cos(a),math.sin(a); return A([[c,0,s_],[0,1,0],[-s_,0,c]])
def rbox(p,c,h,r,R=None):
    """rounded box field, h half sizes"""
    q=np.stack(p,1)-A(c,float); q=q@R if R is not None else q; q=np.abs(q)-(A(h,float)-r); return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r
# ------------------------------------------------------------------ body shell
class Reg:
    """part of the shell bounded by g<0. kind: skin (code, optional inset), glass, hole. offs: extra parallel cuts"""
    def __init__(s,name,g,kind='skin',code=0,depth=0.,wall=3,q=3,**k): s.name,s.g,s.kind,s.code,s.depth,s.wall,s.q,s.k=name,g,kind,code,depth,wall,q,k
def wallstrip(B,P,E,D,code,**k):
    """quads from boundary edges E of P to displaced positions D"""
    if len(E)==0: return
    e=E[~((np.abs(P[E[:,0],0])<1e-5)&(np.abs(P[E[:,1],0])<1e-5))]; n=len(P); V=np.concatenate([P,D]); T=np.concatenate([np.stack([e[:,0],e[:,1],e[:,1]+n],1),np.stack([e[:,0],e[:,1]+n,e[:,0]+n],1)]); u,t=clean2(V,T); B.add(V[u],t,code,ang=50,**k)
def offx0(P,E): return E[~((np.abs(P[E[:,0],0])<1e-5)&(np.abs(P[E[:,1],0])<1e-5))]
def pull(P,N,E):
    """unit in-surface directions pointing into the patch at its border, mitred at corners"""
    m=np.zeros_like(P); c=np.zeros(len(P)); d=unit(np.cross((N[E[:,0]]+N[E[:,1]])/2,P[E[:,1]]-P[E[:,0]]))
    for k in(0,1): np.add.at(m,E[:,k],d); np.add.at(c,E[:,k],1)
    z=np.abs(P[:,0])<1e-5; m[z,0]=0; L=np.linalg.norm(m,axis=1)/np.maximum(c,1); return unit(m)/np.clip(L,.55,1)[:,None]*(c>0)[:,None]
def tuck(P,T,E,w):
    """merge inner vertices closer than w to the border into it so the border can be moved"""
    if len(E)==0: return T
    bv=np.unique(E); isb=np.zeros(len(P),bool); isb[bv]=True; iv=np.setdiff1d(np.unique(T),bv); a=P[E[:,0]]; e=P[E[:,1]]-a; l=(e*e).sum(1)+1e-12; mp=np.arange(len(P))
    for i0 in range(0,len(iv),400):
        v=iv[i0:i0+400]; q=P[v][:,None]-a[None]; t=np.clip((q*e[None]).sum(2)/l,0,1); d=np.linalg.norm(q-e[None]*t[...,None],axis=2); j=d.argmin(1); k=np.arange(len(v)); near=(d[k,j]<w)&~((np.abs(P[v,0])<1e-5)); mp[v]=np.where(near,np.where(t[k,j]<.5,E[j,0],E[j,1]),v)
    T=mp[T]; return T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]
def strip(B,A0,A1,E,code,N0=None,N1=None,**k):
    """band between two copies of a border, seen from the outside; interior lies to the left of the edges"""
    n=len(A0); V=np.concatenate([A0,A1]); T=np.concatenate([np.stack([E[:,0],E[:,1],E[:,1]+n],1),np.stack([E[:,0],E[:,1]+n,E[:,0]+n],1)]); u,t=clean2(V,T); B.add(V[u],t,code,N=None if N0 is None else unit(np.concatenate([N0,N1])[u]),ang=50,**k)
def shell(B,f,base,regs,gaps,q,code0):
    """cut regions and shut lines into a decimated copy of the base surface and give them depth. returns region name -> (P,N,T)"""
    P,T=decimate(*base,HULL[q]); P=proj(f,P,3); P,T=clean(P,T); P,T=cutline(P,T,lambda p:p[:,0],f); T=T[P[T].mean(1)[:,0]>0]; P[np.abs(P[:,0])<.0008,0]=0; h=HM[q]
    for r in regs:
        if q>r.q: continue
        P,T=refine(P,T,r.g,r.k.get('h',h) if q==0 else h,f); P,T=cutline(P,T,r.g,f,.18 if q<2 else .28); P,T=clean(P,T)
    gp=[g for g in gaps if q<=1]
    for g in gp: P,T=refine(P,T,g,h*1.3,f); P,T=cutline(P,T,g,f,.22); P,T=clean(P,T)
    P[np.abs(P[:,0])<.0008,0]=0; N=unit(grad(f,P)); N[P[:,0]==0,0]=0; N=unit(N); C=P[T].mean(1); lab=np.full(len(T),-1); res={}
    for i,r in enumerate(regs):
        if q<=r.q: lab[(lab<0)&(r.g(C)<0)]=i
    skin=lab==-1; kc=np.full(len(T),-1.); kc[skin]=code0(C[skin]) if skin.any() else 0; pan=np.where(skin&(kc!=14),0,-1)
    for i,r in enumerate(regs):
        if r.k.get('panel') and q<2: pan[lab==i]=0; kc[lab==i]=r.code
    for i,g in enumerate(gp): pan[(pan==0)&(g(C)<0)]=i+1
    T,kp=simplify(P,T,(lab+3)*40+pan+2+(kc==14)*7000,h*[.85,.85,.8,.7][q]); T,lab,pan,kc=T[kp],lab[kp],pan[kp],kc[kp]
    # neighbours across directed edges tell where a shut line runs
    Ed=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); ow=np.tile(np.arange(len(T)),3); key=Ed[:,0]*10**7+Ed[:,1]; rk=Ed[:,1]*10**7+Ed[:,0]; o=np.argsort(key); j=np.searchsorted(key[o],rk); j=np.minimum(j,len(o)-1); ok=key[o][j]==rk; nb=np.where(ok,ow[o][j],-1); pn=np.where(nb>=0,pan[nb],-1); po=pan[ow]
    w=.0026 if q==0 else .0045; bv=.0032 if q==0 else 0.
    for p in np.unique(pan[pan>=0]):
        t=T[pan==p]; kk=kc[pan==p]; E=offx0(P,Ed[(po==p)&(pn>=0)&(pn!=p)]); D=P
        if len(E):
            E=E; t0=t; mp=tuck(P,np.concatenate([t,t*0+t]),E,w+bv+.004); keep=None; m=pull(P,N,E); D=P+m*(w+bv); lo=P+m*w-N*.0022
            if q==0: strip(B,lo,D,E,0,N0=N-m*.4,N1=N,ao=.7); strip(B,P-N*.013,lo,E,3,N0=N*.4+m,N1=N*.4+m,b=1.)
            else: strip(B,P-N*.012,D,E,3,N0=N,N1=N,b=1.)
            tt=[]
            for v in np.unique(kk): a=tuck(P,t[kk==v],E,w+bv+.004); tt.append((v,a))
        else: tt=[(v,t[kk==v]) for v in np.unique(kk)]
        for v,a in tt:
            if len(a): u,i=clean2(P,a); B.add(D[u],i,v,N=N[u])
    for v in(14.,):
        t=T[(kc==v)&(pan<0)]
        if len(t): u,i=clean2(P,t); B.add(P[u],i,v,N=N[u])
    for i,r in enumerate(regs):
        t=T[(lab==i)&(pan<0)]
        if len(t)==0: continue
        E=border(t); E0=E; u,k=clean2(P,t); res[r.name]=(P[u],N[u],k); g_=r.k.get('ga',0.)
        if r.kind=='skin':
            D=P-N*r.depth; B.add(D[u],k,r.code,N=N[u],g=g_,b=r.k.get('b',0.))
            if r.depth>0 and q<2: wallstrip(B,P,E,D,r.wall)
        elif r.kind=='glass':
            fw,fc=r.k['frame']; EE=offx0(P,E)
            if q>=2: B.add(P[u],k,1,N=N[u],g=r.k.get('tint',.5),surf='glass'); continue
            t=tuck(P,t,EE,fw+.006); m=pull(P,N,EE); u,k=clean2(P,t); I=P+m*fw-N*.004; wallstrip(B,P,E,P-N*.0035,3); strip(B,P-N*.0035,I,EE,fc,N0=N,N1=N); B.add(I[u],k,1,N=N[u],g=r.k.get('tint',.5),surf='glass'); wallstrip(B,P+m*(fw if fw<.02 else fw*.5)-N*.0045,E,P+m*.004-N*.05,22)
        elif r.kind=='lamp':
            d=A(r.k['dir'],float)
            if q<2:
                t=tuck(P,t,offx0(P,E),.008); u,k=clean2(P,t); c=P[u].mean(0); D=P-d*r.depth; c=c-d*r.depth; D=c+(D-c)*.94; B.add(D[u],k,25,N=N[u],g=g_); m=pull(P,N,E); I=P+m*.003-N*.003; wallstrip(B,I,E,D,25,g=g_); strip(B,P,I,E,3,N0=N,N1=N,b=1.); B.add(I[u],k,r.k['lens'],N=N[u],surf='glass')
            else: B.add(P[u],k,r.code,N=N[u],g=.35)
        elif r.kind=='recess' and q<2:
            d=A(r.k['dir'],float); D=P+d*r.depth; dn=np.broadcast_to(-d,(len(u),3)); B.add(D[u],k,r.code,N=unit(N[u]*.4+dn*.6),uv=P[u][:,:2],g=g_); wallstrip(B,P,E,D,r.wall)
        elif r.kind=='recess': B.add(P[u],k,r.code,N=N[u],uv=P[u][:,:2],g=g_)
    return res
def simplify(P,T,L,h,it=6):
    """collapse short edges left over from cutting. L labels triangles; borders between labels keep their shape"""
    keep=np.ones(len(T),bool); T=T.copy(); Lz=int(L.max())+2
    for _ in range(it):
        t=T[keep]; l=L[keep]; vl=np.unique(np.stack([t.ravel(),np.repeat(l,3)],1),axis=0); nl=np.bincount(vl[:,0],minlength=len(P)); z=np.abs(P[:,0])<1e-5; nl=nl+z
        lsum=np.bincount(vl[:,0],weights=(vl[:,1]+1.)**2*7.13+vl[:,1],minlength=len(P))+z*1e5; u,ei=edges(t); a,b=u[:,0],u[:,1]; ln=np.linalg.norm(P[a]-P[b],axis=1)
        et=np.zeros((len(u),2))-1; et[ei.ravel(),0]=np.repeat(l,3); et[ei[::-1].ravel(),1]=np.repeat(l[::-1],3); feat=(et[:,0]!=et[:,1])|(z[a]&z[b]); same=np.abs(lsum[a]-lsum[b])<1e-6
        ab=(ln<h)&((nl[a]==1)|((nl[a]==2)&feat&(same|(nl[b]>2)))); ba=(ln<h)&~ab&((nl[b]==1)|((nl[b]==2)&feat&(same|(nl[a]>2)))); src=np.where(ab,a,b); dst=np.where(ab,b,a); c=np.flatnonzero(ab|ba); c=c[np.argsort(ln[c])]; mp=np.arange(len(P)); used=np.zeros(len(P),bool); n=0
        for e in c:
            i,j=src[e],dst[e]
            if used[i] or used[j]: continue
            used[i]=used[j]=True; mp[i]=j; n+=1
        if n==0: break
        n0=unit(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]))
        for _ in range(4):
            t2=mp[T]; dg=(t2[:,0]==t2[:,1])|(t2[:,1]==t2[:,2])|(t2[:,0]==t2[:,2]); n1=unit(np.cross(P[t2[:,1]]-P[t2[:,0]],P[t2[:,2]]-P[t2[:,0]])); bad=keep&~dg&((n0*n1).sum(1)<.5)
            if not bad.any(): break
            q=np.unique(T[bad]); mp[q]=q
        T=mp[T]; keep&=~((T[:,0]==T[:,1])|(T[:,1]==T[:,2])|(T[:,0]==T[:,2]))
    return T,keep
class Body:
    """car body field built from drawn curves. See hatch() for the meaning of the entries"""
    def __init__(s,**k):
        s.k=k; s.__dict__.update({a:b for a,b in k.items() if not isinstance(b,list)}); T=lambda n,sm=.05,d=None: tab(k.get(n,d),sm); s.Tplan=T('plan',.10); s.Tyc=T('crease',.10); s.Tins=T('sec',.022); s.Tnp=T('nose',.028); s.Ttp=T('tail',.028); s.Tdk=T('deck',.05); s.Tgw=T('ghw',.10); s.Tws=T('screen',.05); s.Tbl=T('back',.05); s.Trf=T('roof',.10); s.Tsill=T('sill',.10)
        s.ck=k.get('ck',.24); s.cr=k.get('cr',.010); s.mods=k.get('mods',[]); s.dmods=k.get('dmods',[]); s.smods=k.get('smods',[]); s.xin=k.get('xin',.18); s.gr=k.get('gr',dict(ws=.10,rail=.13,hd=.16,bk=.10,cp=.18)); s.lean=k['lean']; s.gb=k.get('gbulge',.012)
    def side(s,y,z):
        t=y-s.Tyc(z); ins=s.Tins(t)+s.ck*np.maximum(smax(t,0*t,s.cr),0); w=s.Tplan(z)-ins
        for zw in s.wz: d=np.hypot(z-zw,y-s.wr); w=w+s.flare*(1-sst(s.Ra+.012,s.Ra+s.k.get('fw',.13),d))
        for m in s.smods: w=w+m(y,z)
        return w
    def deck(s,x,z):
        d=s.Tdk(z)-s.k.get('dcrown',.05)*(x/s.hw)**2-s.k.get('dcrown4',.02)*(x/s.hw)**4
        for m in s.dmods: d=d+m(x,z)
        return d
    def low(s,x,y,z):
        ax=np.abs(x); a=ax-s.side(y,z); b=(y-s.deck(ax,z))*.97; c=z-(s.zf-s.Tnp(y)-s.nbow*(ax/s.hw)**s.k.get('npow',2.4)); d=(s.zr+s.Ttp(y)+s.tbow*(ax/s.hw)**s.k.get('tpow',2.6))-z; e=s.Tsill(z)-y
        f=smax(smax(a,c,s.k.get('rfc',.26)),d,s.k.get('rrc',.22)); f=smax(f,b,s.k.get('rdeck',.07)); return smax(f,e,s.k.get('rbot',.05))
    def gh(s,x,y,z):
        ax=np.abs(x); t=y-s.yb; a=(ax-(s.Tgw(z)-s.lean*t+s.gb*4*np.clip(t/(s.H-s.yb),0,1)*(1-np.clip(t/(s.H-s.yb),0,1))))*s.k.get('gn',.96); w=(z-(s.Tws(y)-s.wbow*(ax/.7)**2))*s.k.get('wn',.52); b=((s.Tbl(y)+s.bbow*(ax/.7)**2)-z)*s.k.get('bn',.85); r=y-(s.Trf(z)-s.k.get('rcrown',.045)*(ax/.6)**2); g=s.gr
        return np.maximum(smax(smax(smax(a,w,g['ws']),b,g['cp']),smax(smax(r,w,g['hd']),smax(r,b,g['bk']),.01)-.0025,g['rail']),s.yb-s.k.get('ghd',.10)-y)
    def f(s,x,y,z):
        v=s.low(x,y,z)
        if s.k.get('cab',True): v=smin(v,s.gh(x,y,z),s.k.get('rbelt',.03))
        for m in s.mods: v=m(v,x,y,z)
        ax=np.abs(x)
        for zw in s.wz: d=np.hypot(z-zw,y-s.wr-.004)-s.Ra; v=smax(v,-smax(d,s.tx-s.xin-ax,.04),.011)
        return v
    def bounds(s): return (-.03,s.k.get('y0',.14),s.zr-.03),(s.hw+.08,s.H+.05,s.zf+.03)
def bump(x,a,b,w): return sst(a-w,a+w,x)*(1-sst(b-w,b+w,x))
class Chart:
    """2D drawing plane: u across, v up, seen along direction yaw (0 = from the front, 90 = from the left side, 180 = from behind)"""
    def __init__(s,yaw,f=None): a=math.radians(yaw); s.d=A([math.sin(a),0,math.cos(a)]); s.t=A([math.cos(a),0,-math.sin(a)]); s.fn=f
    def uv(s,P): return P@s.t,P[:,1]
    def sd(s,Q,lim=None):
        def g(P): u,v=s.uv(P); d=sdl(Q,u,v); return d if lim is None else np.maximum(d,lim(P))
        return g
    def at(s,uv):
        """points of the drawing on the body"""
        uv=np.atleast_2d(A(uv,float)); o=uv[:,0:1]*s.t+uv[:,1:2]*A([0,1,0])+s.d*4.; return cast(s.fn,o,-s.d,8.)
SIDE=Chart(90) # u=-z, v=y
def zy(pts): return [(-p[0],*p[1:]) for p in pts][::-1]
def sidegap(pts,lim=lambda P:.35-P[:,0],n=6): Q=loop(zy(pts),n); return lambda P: np.where(lim(P)<0,sdl(Q,-P[:,2],P[:,1]),1.)
def occlusion(B,q):
    """vertex ambient occlusion by ray casting against the model and the ground"""
    Pa=[];Ta=[];o=0
    for s in('body',):
        for P,N,T,uv,C,c in B.q[s]: Pa.append(P); Ta.append(T+o); o+=len(P)
    V=np.concatenate(Pa); T=np.concatenate(Ta); bv=BVHTree.FromPolygons(V.tolist(),T.tolist()); nr=20 if FAST else [56,40,28,20][q]; i=np.arange(nr)+.5; ph=np.arccos(1-2*i/nr); th=math.pi*(1+5**.5)*i; D=np.stack([np.cos(th)*np.sin(ph),np.cos(ph),np.sin(th)*np.sin(ph)],1); memo={}
    for s in('body',):
        for k,(P,N,T,uv,C,c) in enumerate(B.q[s]):
            ao=np.ones(len(P))
            for j in range(len(P)):
                p,n=P[j],N[j]; key=(round(abs(p[0])*400),round(p[1]*400),round(p[2]*400),round(abs(n[0])*6),round(n[1]*6),round(n[2]*6))
                if key in memo: ao[j]=memo[key]; continue
                w=D@n; tot=0.; vis=0.; og=Vector(p+n*.004)
                for r in range(nr):
                    if w[r]<=.05: continue
                    tot+=w[r]; h=bv.ray_cast(og,Vector(D[r]),1.6)
                    if h[0] is not None: vis+=w[r]*min(1.,h[3]/1.6)**.8*.75; continue
                    if D[r][1]<0: t=p[1]/-D[r][1]; vis+=w[r]*(.55*min(1.,t/1.2)+.0); continue
                    vis+=w[r]
                ao[j]=memo[key]=vis/max(tot,1e-6)
            C[:,0]=np.clip(ao*1.08,0,1)*C[:,0]
ALL=[]; META={}
def emit(name,surf,q,lst):
    m=mb.Mesh()
    for P,N,T,uv,C,c in lst:
        m.p.append(P.astype(np.float32)); m.n.append(N.astype(np.float32)); m.uv.append(uv.astype(np.float32)); m.c.append(C.astype(np.float32)); m.k.append(np.stack([c,np.zeros(len(c))],1).astype(np.float32)); m.i.append((T.ravel()+m.nv).astype(np.uint32)); m.nv+=len(P)
    if not lst: m.add([[0,0,0]]*3,(0,1,0),[[0,0]]*3,(1,1,1),(1,0),[0,1,2])
    P,N,U,C,K,I=m.arrays(); key=np.round(np.concatenate([P*4000,N*80,U*2000,C*60,K],1)).astype(np.int64); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); w=mb.Mesh(); w.p,w.n,w.uv,w.c,w.k,w.i=[P[ix]],[N[ix]],[U[ix]],[C[ix]],[K[ix]],[inv.ravel()[I].astype(np.uint32)]; w.nv=len(ix); ALL.append(('%s:%s:%d'%(name,surf,q),w)); return len(I)//3
# ------------------------------------------------------------------ parts shared by the cars
def pipe(B,ch,uv,inset,r,code,n=8,smooth=5,**k):
    """light guide or trim following a line drawn on the body"""
    uv=A(uv,float)
    if smooth>1: s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(uv,axis=0),axis=1))]; x=np.linspace(0,s[-1],max(4,int(s[-1]/.03)*1+2) if n>5 else max(3,len(uv))); uv=np.stack([np.interp(x,s,uv[:,0]),np.interp(x,s,uv[:,1])],1)
    B.tube(ch.at(uv)-ch.d*inset,r,code,n=n,**k)
def projector(B,ch,uv,r,inset,n=20):
    c=ch.at([uv])[0]-ch.d*inset; B.lathe(c,[(r*1.35,-.05),(r*1.35,0),(r*1.22,.006),(r*1.08,0),(r*1.05,-.012)],2,n=n,axis=ch.d); B.lathe(c,[(r*1.05,-.012)]+[(r*math.cos(t),-.012+r*.55*math.sin(t)) for t in np.linspace(0,1.45,5)]+[(.0005,-.012+r*.55)],4,n=n,axis=ch.d,g=1.)
def bars(B,bd,ys,xf,q,h=.012,dep=.02,inset=.012,code=2,z=1,nx=9):
    """grille slats following the nose between -x and x"""
    for y in ys:
        x=np.linspace(0,xf(y),nx if q==0 else 4); P=cast(bd.f,np.stack([x,0*x+y,0*x+z*4],1),(0,0,-z),8.); P[:,2]-=z*inset; sec=[(h/2,0),(-h/2,0),(-h/2,-dep),(h/2,-dep)]; B.grid([[p+A([0,a,z*b]) for a,b in sec] for p in P],code,close=True,flip=z>0,ang=30)
PLATE_N=[0]
def plate(B,p,n,w=.50,h=.11,seed=0):
    """number plate with frame; uv 0..1 for the lettering"""
    p=A(p,float); n=unit(A(n,float)); t=unit(np.cross((0,1,0),n)); u=np.cross(n,t); R=np.stack([t,u,n],1); B.box(p+n*.004,(w+.024,h+.024,.012),3,R,bev=.004,mir=False); q=[p+n*.0112+t*a*w/2+u*b*h/2 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; B.add(q,[[0,1,2],[0,2,3]],9,N=A([n]*4),uv=[(0,1),(1,1),(1,0),(0,0)],mir=False,g=seed)
    for a in(-1,1): B.lathe(p+n*.011+t*a*w*.36+u*h*.36,[(.006,0),(.005,.002),(.0005,.0025)],2,n=8,axis=n,mir=False)
def mirror(B,q,c,sz=(.105,.07,.075),foot=None,code=0,ind=True,yaw=.12):
    """door mirror: shell, glass, repeater and foot. c is the shell centre on the left side"""
    c=A(c,float); a,b,d=sz; R=ry(yaw)
    def f(x,y,z):
        p=(np.stack([x,y,z],1)-c)@R; x,y,z=p.T; e=(np.abs(x/a)**2.6+np.abs((y+.10*x)/(b*(1-.16*np.clip(x/a,-1,1))))**2.6+np.abs(np.minimum(z-.01,0)/(d*1.6))**3+np.abs(np.maximum(z-.01,0)/d)**2.1)**(1/2.4)-1; return smax(e*min(b,d)*.75,-(z+.035),.012)
    if q>=3: B.box(c,(a*1.7,b*1.7,d*1.4),code,R); return
    N_=[620,240,90][q]
    def cf(p): l=(p-c)@R; return np.where(l[:,2]<-.0335,27,np.where((l[:,1]<-b*.42),3,np.where((np.abs(l[:,1]+.002)<.007)&(l[:,2]>.012)&ind,6,code)))
    cuts=[lambda p:((p-c)@R)[:,2]+.0335,lambda p:((p-c)@R)[:,1]+b*.42]+([lambda p:np.abs(((p-c)@R)[:,1]+.002)-.007] if q==0 and ind else []); B.blob(f,c-.16,c+.16,.009 if q==0 else .016,N_,0,codef=cf,cuts=cuts if q<2 else cuts[:1],hm=.013 if q==0 else .03)
    if foot is not None: k=A(foot,float); B.tube([k-A([.03,0,0]),k+(c-k)*.4,c+A([-a*.35,-b*.55,0])],[.03,.022,.02],3,n=10 if q==0 else 5,flat=.6,up=(0,0,1))
def handle(B,q,bd,z,y,code=0,L=.19):
    if q>1: return
    p=cast(bd.f,[(3.,y,z)],(-1,0,0))[0]; n=unit(grad(bd.f,p[None]))[0]; pts=[p+A([0,.0,L/2])-n*.012,p+A([0,.0,L/2-.012])+n*.016,p+A([0,.001,L/4])+n*.030,p+A([0,.001,0])+n*.033,p+A([0,.001,-L/4])+n*.030,p+A([0,0,-L/2+.012])+n*.016,p+A([0,0,-L/2])-n*.012]
    if q==0: s=np.linspace(0,1,13); k=np.linspace(0,1,7); pts=np.stack([np.interp(s,k,A(pts)[:,i]) for i in range(3)],1)
    B.tube(pts,np.interp(np.linspace(0,1,len(pts)),[0,.12,.5,.88,1],[.010,.0135,.0145,.0135,.010]),code,n=10 if q==0 else 5,up=(0,1,0),flat=1.0)
def cup(z,y,a=.10,b=.032):
    """pressing behind a door handle, as a change of the side surface"""
    return lambda Y,Z: -.013*np.clip(1-((Z-z)/a)**2-((Y-y)/b)**2,0,1)**.7
def wipers(B,q,bd,ch,arms,y0=None):
    if q>1: return
    for piv,ang,Lb in arms:
        a=math.radians(ang); d=A([math.cos(a),math.sin(a)]); p0=A(piv,float); tip=p0+d*Lb; pv=ch.at([p0])[0]; X=ch.at([p0+d*Lb*t for t in(0,.25,.55)]); B.lathe(pv+A([0,.004,0]),[(.016,-.01),(.016,.018),(.010,.024),(.0005,.024)],3,n=10,axis=(0,.8,.6),mir=False); nn=unit(grad(bd.f,X)); B.tube(X+nn*A([.022,.028,.024])[:,None],[.009,.007,.005],3,n=6,mir=False); Y=ch.at([p0+d*Lb*t+A([0,.0]) for t in np.linspace(.18,1.0,7)]); nn=unit(grad(bd.f,Y)); B.tube(Y+nn*.010,.0065,3,n=5,mir=False)
def fin(B,q,p,code=0):
    if q>1: return
    p=A(p,float)
    def f(x,y,z): t=(z-p[2]); u=np.clip((t+.085)/.17,0,1); hh=.055*(1-u)**.75+.001; return smax(np.hypot((x-p[0])/(.02+.012*(1-u)),(np.maximum(y-p[1],0))/hh)*.02-.02,np.maximum(np.abs(t)-.085,p[1]-.02-y),.008)
    B.blob(f,p-A([.05,.03,.1]),p+A([.05,.07,.1]),.006,300,code,mir=False)
def seat(B,q,x,y,z,w=.25,h=.62,lean=.30,head=True,mir=True,code=7):
    """bucket seat, y is the top of the cushion under the sitter, z the back of the hips"""
    if q==3: return
    if q==2: B.box((x,y-.05,z+.20),(w*2,.14,.50),code,mir=mir); B.box((x,y+h*.45,z-.12),(w*1.9,h,.12),code,rx(-lean),mir=mir); return
    Rb=rx(-lean); up=Rb@A([0,1,0]); bk=A([x,y-.03,z-.075]); ct=bk+up*h*.52; hd=bk+up*(h+.115)+A([0,0,.02])
    def f(X,Y,Z):
        p=np.stack([X,Y,Z],1); l=(p-ct)@Rb; dx=np.abs(X-x); base=rbox((X,Y-.028*sst(w*.55,w,dx)-.05*np.clip((Z-z-.1)/.4,0,1),Z),(x,y-.075,z+.19),(w,.075,.27),.05)
        wd=w*(1-.18*sst(.1,h*.6,l[:,1])); b=rbox((l[:,0]*w/wd,l[:,1],l[:,2]-.035*sst(w*.5,w,dx)*(1-sst(h*.25,h*.5,l[:,1]))),(0,0,0),(w,h*.53,.055),.05); r=smin(base,b,.03)
        if head: r=np.minimum(r,rbox(((p-hd)@Rb).T,(0,0,0),(.125,.085,.045),.04))
        return r
    cz=A([[-w-.03,-.18,-.42],[w+.03,h+.30,.50]]); o=A([x,y,z]); B.blob(f,o+cz[0],o+cz[1],.017 if q==0 else .03,1100 if q==0 else 260,code,mir=mir)
    if head and q==0:
        for s in(-.05,.05): B.tube([bk+up*(h-.02)+A([s,0,0]),hd-up*.05+A([s,0,0])],.007,2,n=6,mir=mir)
def bench(B,q,y,z,w,h=.58,lean=.36,heads=(-.36,.36),code=7):
    if q==3: return
    Rb=rx(-lean); up=Rb@A([0,1,0]); bk=A([0,y-.03,z-.08]); ct=bk+up*h*.52
    if q==2: B.box((0,y-.06,z+.18),(w*2,.14,.48),code,mir=False); B.box(ct,(w*2,h,.12),code,Rb,mir=False); return
    def f(X,Y,Z):
        p=np.stack([X,Y,Z],1); l=(p-ct)@Rb; g=.010*np.exp(-((np.abs(X)-w*.33)/.018)**2); r=smin(rbox((X,Y+.0,Z),(0,y-.075,z+.18),(w,.075,.26),.05)+g,rbox((l[:,0],l[:,1],l[:,2]),(0,0,0),(w,h*.53,.065),.05)+g,.03)
        for hx in heads: r=np.minimum(r,rbox(((p-(bk+up*(h+.07)+A([hx,0,.02])))@Rb).T,(0,0,0),(.12,.06,.04),.035))
        return r
    o=A([0,y,z]); B.blob(f,o+A([-w-.03,-.18,-.42]),o+A([w+.03,h+.22,.48]),.02 if q==0 else .035,1300 if q==0 else 300,code,mir=False)
def steering(B,q,c,tilt=.42,r=.18):
    """right-hand drive: c is on the -x side"""
    if q>1: return
    c=A(c,float); R=rx(-tilt); n=26 if q==0 else 12; th=np.linspace(0,2*math.pi,n,endpoint=False); X=c+np.stack([r*np.cos(th),r*np.sin(th),0*th],1)@R.T; m=8 if q==0 else 5; ph=np.arange(m)*2*math.pi/m; rad=unit(X-c); ax=R@A([0,0,1.]); G=[[x+.0145*(math.cos(p)*u+math.sin(p)*ax) for p in ph] for x,u in zip(X,rad)]; G.append(G[0]); B.grid(G,22,close=True,flip=False,mir=False,b=.6)
    def f(x,y,z): l=(np.stack([x,y,z],1)-c)@R; hub=rbox(l.T,(0,-.005,.012),(.062,.052,.026),.022); sp=rbox(l.T,(0,0,.006),(r-.01,.016,.007),.006); lo=rbox(l.T,(0,-.09,.006),(.020,r*.5-.012,.006),.005); return smin(hub,np.minimum(sp,lo),.02)
    B.blob(f,c-.2,c+.2,.008 if q==0 else .016,560 if q==0 else 120,22,mir=False,b=.5); B.tube([c+ax*.02,c+ax*.30-A([0,.02,0])],.028,22,n=8,mir=False)
def dashboard(B,q,bd,y,z,sx,depth=.24,hg=.16,wide=None,console=True,screen=True):
    """dash top at y, face at z; sx is the driver side x"""
    if q==3: return
    w=wide or bd.hw
    def f(X,Y,Z):
        top=y+.02*sst(z,z+.2,Z)-Y; face=(z+.05*sst(y-.05,y-.32,Y)*1.-Z); d=np.maximum(np.abs(X)-w,smax(smax(-top,face,.07),np.maximum(Y*-1+y-hg*2,Z-z-depth*1.6),.03)); hood=rbox((X,Y,Z),(sx,y+.012,z+.055),(.17,.045,.085),.04); d=smin(d,hood,.03)
        if console: d=smin(d,rbox((X,Y,Z),(0,y-.30,z-.28),(.095,.10,.52),.03),.04)
        return smax(d,bd.f(X,Y,Z)+.03,.01)
    B.blob(f,(-w,y-hg*2-.08,z-.86),(w,y+.09,z+depth*1.7),.022 if q==0 else .045,1500 if q==0 else 380,22,mir=False)
    if q<2:
        B.box((sx,y-.012,z-.032),(.27,.085,.004),23,rx(-.25),mir=False,g=.2)
        if screen: B.box((0,y-.005,z-.018),(.235,.135,.016),22,rx(-.18),bev=.006,mir=False); q_=A([0,y-.005,z-.0275]); R=rx(-.18); B.add([q_+R@A(p) for p in((.108,-.058,0),(-.108,-.058,0),(-.108,.058,0),(.108,.058,0))],[[0,1,2],[0,2,3]],23,uv=[(0,1),(1,1),(1,0),(0,0)],mir=False,g=.8)
    if q==0:
        for a in(-w*.80,-.17,.17,w*.80): B.box((a,y-.075,z-.012),(.12,.045,.02),3,bev=.006,mir=False); [B.box((a,y-.075+k,z-.024),(.11,.004,.012),22,mir=False,b=.8) for k in(-.012,0,.012)]
        if console: B.tube([(0,y-.21,z-.20),(0,y-.13,z-.22)],[.011,.009],2,n=8,mir=False); B.box((0,y-.115,z-.222),(.042,.05,.05),22,bev=.018,mir=False)
def liner(B,q,bd,holes,z0,z1,y0,th=.05,belt=.95,sill=None):
    """inside of the cabin: door cards, floor and headliner, with the window openings cut out"""
    if q==3: B.box((0,(y0+belt)/2,(z0+z1)/2),(bd.hw*1.5,belt-y0,z1-z0),22); return
    def f(x,y,z): return smax(np.maximum(bd.f(x,y,z)+th,np.maximum(z-z1,z0-z)),y0-y,.03)
    P,T=snets(f,(-.03,y0-.02,z0-.05),(bd.hw+.02,bd.H+.02,z1+.05),.03); P=proj(f,P,2); P,T=decimate(P,T,[1500,500,160][q]); P=proj(f,P,2); P,T=cutline(P,T,lambda p:p[:,0]); T=T[P[T].mean(1)[:,0]>0]
    if q<2:
        for g in holes: P,T=refine(P,T,g,.07 if q==0 else .14); P,T=cutline(P,T,g)
        for yy in(belt,): P,T=cutline(P,T,lambda p:p[:,1]-yy)
    C=P[T].mean(1); k=np.ones(len(T),bool)
    for g in holes: k&=~(g(C)<0)
    P,T=clean(P,T[k]); N=-unit(grad(f,P)); C=P[T].mean(1); c=np.where(C[:,1]>belt,21,28)
    for v in np.unique(c): u,i=clean2(P,T[c==v]); B.add(P[u],i[:,::-1],v,N=N[u],uv=np.stack([P[u][:,2]*1.,P[u][:,1]],1),b=belt)
    if q==0: # arm rests, window switches, pulls
        for z in bd.k.get('arms',()): p=cast(lambda *a:bd.f(*a)+th,[(3.,belt-.20,z)],(-1,0,0))[0]; B.box(p-A([.03,0,0]),(.08,.045,.42),28,bev=.018,b=belt); B.box(p+A([-.036,.10,.13]),(.02,.02,.10),2,bev=.007)
def underside(B,q,bd,y,z0,z1,pipes=((.45,-1.),),r=.026):
    if q>1: return
    B.tube([(0,y-.012,z1-.2),(.0,y-.02,z0+.9),(pipes[0][0]*.6,y-.02,z0+.6)],.03,24,n=8,mir=False,g=.3); B.lathe((pipes[0][0]*.75,y+.0,z0+.55),[(.001,0),(.08,.01),(.085,.40),(.001,.41)],24,n=12,axis=(0,0,-1),mir=False,g=.3)
def exhaust(B,q,x,y,z,r=.032,mir=False,oval=1.):
    if q>1: return
    B.lathe((x,y,z),[(r,-.12),(r,.018),(r*.93,.022),(r*.86,.016),(r*.86,-.10)],[2,2,2,3],n=18 if q==0 else 10,axis=(0,0,-1),mir=mir)
# ------------------------------------------------------------------ wheels, axle along +x facing outwards
def spokes(style,n,rh,ro):
    """field over the wheel face, negative on metal"""
    def g(r,th):
        s=2*math.pi/n; p=np.mod(th+s/2,s)-s/2; l=np.abs(r*np.sin(p)); k=np.clip((r-rh)/(ro-rh),0,1); hub=r-rh; rim=ro-.020-r
        if style=='twin': sp=np.abs(l-(.008+.036*k**.8))-(.0115+.003*k)
        elif style=='multi': sp=np.abs(l-(.002+.020*np.clip((k-.35)/.65,0,1)))-(.0085-.0015*k)
        elif style=='turbine': p2=np.mod(th+.42*k+s/2,s)-s/2; sp=np.abs(r*np.sin(p2))-(.010+.012*k)
        elif style=='five': sp=l-(.030-.006*k+.010*k*k)
        elif style=='six': sp=np.abs(l-(.004+.016*k*k))-(.014)
        else: sp=l-.02
        return smin(smin(hub,sp,.022),rim,.026)
    return g
def wheel(r,w,style='twin',n=5,rf=.66,steel=False,cal=0.):
    out=[]; h=w/2; rr=r*rf
    for q in range(NQ):
        B=Buf(); nt=[64,34,20,10][q]; st=r-rr
        prof=[(rr-.004,-h*.80),(rr+.004,-h*.90),(rr+st*.30,-h*1.0),(rr+st*.55,-h*1.02),(rr+st*.80,-h*.96),(r-.010,-h*.84),(r-.003,-h*.72),(r,-h*.5),(r,0),(r,h*.5),(r-.003,h*.72),(r-.010,h*.84),(rr+st*.80,h*.96),(rr+st*.55,h*1.02),(rr+st*.30,h*1.0),(rr+.004,h*.90),(rr-.004,h*.80)]
        if q==1: prof=[prof[i] for i in(0,2,4,6,8,10,12,14,16)]
        if q>=2: prof=[prof[i] for i in(0,4,6,10,12,16)]
        x=A([p[1] for p in prof]); y=A([p[0] for p in prof]); v=np.where(np.abs(x)<=h*.841,.5+.42*x/(h*.84)*.5,0.); sw=(y-rr)/st; tread=np.abs(x)<h*.845
        # tread and side walls get separate strips of the detail texture
        i0=int(np.argmax(tread)); i1=len(prof)-int(np.argmax(tread[::-1]))
        B.lathe((0,0,0),prof[:i0+1],8,n=nt,uv=list(.52+.20*np.clip(sw[:i0+1],0,1)),g=0.,ang=60,mir=False); B.lathe((0,0,0),prof[i0:i1],8,n=nt,uv=list(.02+.46*(x[i0:i1]/(h*.845)*.5+.5)),g=1.,ang=60,mir=False); B.lathe((0,0,0),prof[i1-1:],8,n=nt,uv=list(.52+.20*np.clip(sw[i1-1:],0,1)),g=0.,ang=60,mir=False)
        ro=rr-.006; lip=[(rr-.002,h*.80),(rr+.004,h*.865),(rr-.002,h*.90),(rr-.010,h*.88),(ro-.012,h*.80)]; code=29 if steel else 13
        if q<3: B.lathe((0,0,0),lip if q<2 else [lip[0],lip[2],lip[4]],code,n=nt,g=.0,mir=False); B.lathe((0,0,0),[(ro-.012,h*.80),(ro-.016,h*.5),(ro-.030,-h*.75)],code,n=nt,g=.75,mir=False)
        xf=lambda R,t: h*(.60+.14*(1-np.clip(R/ro,0,1))**1.0-.34*np.exp(-((R-ro*.55)/(ro*.30))**2)*.55+.12*sst(ro*.75,ro,R)) if not steel else h*(.38+.30*sst(ro*.50,ro*.38,R)-.12*np.exp(-((R-ro*.66)/(ro*.12))**2)+.20*sst(ro*.8,ro*.95,R))
        if steel: gf=lambda R,t:-smin(np.full_like(R,1.),np.hypot(R-ro*.72,R*(np.mod(t+math.pi/n,2*math.pi/n)-math.pi/n)*.62)-ro*.085,.001)
        else: gf=spokes(style,n,ro*.27,ro)
        if q==3: B.lathe((0,0,0),[(rr,h*.80),(ro*.9,h*.55),(.0005,h*.62)],code,n=nt,mir=False,g=.45,ang=80); out.append(B); continue
        nr=[9,5,3][q]; R=np.linspace(0,ro-.004,nr+1)[1:]; th=np.arange(nt)*2*math.pi/nt; P=np.concatenate([[[0,0,0]],np.stack([np.zeros((nr,nt)),R[:,None]*np.cos(th),R[:,None]*np.sin(th)],2).reshape(-1,3)]); T=[(0,1+j,1+(j+1)%nt) for j in range(nt)]
        for i in range(nr-1):
            for j in range(nt): a,b=1+i*nt+j,1+i*nt+(j+1)%nt; T+=[(a,a+nt,b+nt),(a,b+nt,b)]
        T=A(T); pg=lambda p:gf(np.hypot(p[:,1],p[:,2]),np.arctan2(p[:,2],p[:,1])); P,T=refine(P,T,pg,[.013,.026,.05][q]); P,T=cutline(P,T,pg,None,.2); P,T=clean(P,T); T=T[pg(P[T].mean(1))<0]; P,T=clean(P,T)
        ht=lambda p:(lambda R_,t:xf(R_,t)-(0 if steel or q>1 else .006*sst(-.010,-.0015,gf(R_,t))))(np.hypot(p[:,1],p[:,2]),np.arctan2(p[:,2],p[:,1])); e=.0015; N=np.ones((len(P),3)); N[:,1]=-(ht(P+A([0,e,0]))-ht(P-A([0,e,0])))/(2*e); N[:,2]=-(ht(P+A([0,0,e]))-ht(P-A([0,0,e])))/(2*e); N=unit(N); D=P.copy(); D[:,0]=ht(P); E=border(T); B.add(D,T,code,N=N,g=0.,mir=False)
        if q<2:
            k=D.copy(); k[:,0]-=.030 if not steel else .008; rim=np.hypot(P[E[:,0],1],P[E[:,0],2])<ro-.006; ee=E[rim]; n_=len(D); V=np.concatenate([D,k]); W=np.concatenate([np.stack([ee[:,1],ee[:,0],ee[:,0]+n_],1),np.stack([ee[:,1],ee[:,0]+n_,ee[:,1]+n_],1)]); u,t=clean2(V,W); B.add(V[u],t[:,::-1],code,g=.65,ang=50,mir=False)
        # disc, bell and caliper
        rd=ro*.80; xd=-h*.36
        if not steel or q<1:
            B.lathe((0,0,0),[(rd,xd-.011),(rd,xd+.011),(rd*.62,xd+.011),(rd*.52,xd+.004),(rd*.50,h*.20),(.001,h*.20)],24,n=nt,mir=False,g=.0)
        B.lathe((0,0,0),[(ro-.02,-h*.70),(.001,-h*.70)],14,n=max(8,nt//2),mir=False)
        if q<2 and not steel:
            a0,a1=cal+math.pi/2-.42,cal+math.pi/2+.42; sec=[(rd*.70,xd+.012),(rd*.66,xd+.040),(rd*.74,xd+.052),(rd*1.02,xd+.046),(rd*1.075,xd+.020),(rd*1.075,xd-.03)][::-1]; B.lathe((0,0,0),sec,16,n=10 if q==0 else 4,a0=a0,a1=a1,mir=False,ang=40)
            for a,fl in((a0,1),(a1,0)):
                c=math.cos(a),math.sin(a); V=A([(x_,r_*c[0],r_*c[1]) for r_,x_ in sec]); T=A([(0,i,i+1) for i in range(1,len(V)-1)]); B.add(V,T if fl else T[:,::-1],16,mir=False)
        # hub: cap, nuts
        x0=float(ht(A([[0,.0,.0]]))[0]); B.lathe((x0-.002,0,0),[(.031,-.004),(.031,.004),(.027,.007),(.0005,.008)] if q==0 else [(.031,0),(.0005,.007)],29 if steel else 13,n=20 if q==0 else 9,g=.45,mir=False)
        if q==0:
            for i in range(5):
                a=(i+.5)*2*math.pi/5; c=A([0,ro*.225*math.cos(a),ro*.225*math.sin(a)]); xn=float(ht(c[None])[0]); B.lathe(c+A([xn,0,0]),[(.0115,-.004),(.0115,.001)],3,n=10,mir=False); B.lathe(c+A([xn,0,0]),[(.0085,0),(.0085,.010),(.0065,.013),(.0005,.013)],2,n=6,mir=False,ang=20)
            a=.35; B.lathe((h*.86,(ro-.018)*math.cos(a),(ro-.018)*math.sin(a)),[(.004,0),(.0035,.018),(.0005,.019)],3,n=6,mir=False)
        out.append(B)
    return out
def finish(name,bd,build,wh,mass,seat,power,top,**k):
    """build(q) -> Buf for each level; writes all surfaces and the metadata"""
    t0=time.time(); tr=[]
    for q in range(NQ):
        t1=time.time(); B=build(q); '--stat' in ARG and print('build',q,time.time()-t1); occlusion(B,q); [print(q,'code %2d'%c,sum(len(l[2]) for l in B.q['body'] if l[5][0]==c)) for c in range(30) if '--stat' in ARG and any(l[5][0]==c for l in B.q['body'])]; a=emit(name,'body',q,B.q['body']); b=emit(name,'glass',q,B.q['glass']); w=wh[q]; occ_wheel(w,bd); c=emit(name,'wheel',q,w.q['body']); tr.append((a+b,c))
    META[name]=dict(wheels=[[bd.tx,bd.wz[0]],[bd.tx2 if hasattr(bd,'tx2') else bd.tx,bd.wz[1]]],r=bd.wr,w=k.pop('ww'),mass=mass,dims=[round(bd.W,3),round(bd.H+k.pop('extra',0.),3),round(bd.zf-bd.zr,3)],seat=seat,power=power,top=top,**k); print('CAR',name,'body+glass / wheel triangles per level:',tr,'%.0fs'%(time.time()-t0),flush=True)
def occ_wheel(B,bd):
    """cheap occlusion for wheels: deep parts are dark"""
    h=bd.ww/2
    for P,N,T,uv,C,c in B.q['body']:
        R=np.hypot(P[:,1],P[:,2]); tyre=c==8; C[:,0]=np.where(tyre,np.where(np.abs(P[:,0])<h*.8,.55,.85),np.clip(.35+.75*(P[:,0]/h+.35),.12,1))
# ------------------------------------------------------------------ the vehicles
def prep(bd,h=.016):
    P,T=snets(bd.f,*bd.bounds(),h if not FAST else .024); return proj(bd.f,P,3),T
def glasswork(bd,side,ws,bl,pillars=(),belt=.95,tint=(.35,.25,.55),seal=.013,frit=.035,blyaw=180):
    """regions of the greenhouse. side: list of window outlines as (z,y,r); ws, bl: outlines in front and rear view (half, x>=0)"""
    F=Chart(0); K=Chart(180); R=[]; H=[]; zc=(bd.zf+bd.zr)/2
    qs=[loop(zy(s)) for s in side]; lim=lambda P:np.maximum(.35-P[:,0],bd.k.get('ylim',belt-.12)-P[:,1])
    def ds(P): d=np.min([sdl(Q,-P[:,2],P[:,1]) for Q in qs],0); return np.maximum(d,lim(P))
    full=lambda s:loop([(x,y,*r) for x,y,*r in s]+[(-x,y,*r) for x,y,*r in s[::-1]])
    if ws: W=full(ws); zl=bd.k.get('zws',bd.zf*.05); dw=lambda P:np.maximum(sdl(W,P[:,0],P[:,1]),zl-P[:,2])
    if bl: L=full(bl); zb=bd.k.get('zbl',-.6); db=lambda P:np.maximum(sdl(L,P[:,0],P[:,1]),P[:,2]-zb)
    for z0,z1,sl in pillars: R.append(Reg('pil%g'%z0,lambda P,z0=z0,z1=z1,sl=sl:np.maximum(np.abs(P[:,2]-(z0+z1)/2-sl*(P[:,1]-belt))-(z1-z0)/2,ds(P)),code=17,q=2))
    R.append(Reg('sglass',ds,'glass',tint=tint[0],frame=(seal,3))); H.append(ds)
    if ws: R.append(Reg('wglass',dw,'glass',tint=tint[1],frame=(frit,17),h=.05)); H.append(lambda P:dw(P)+frit*.3)
    if bl: R.append(Reg('bglass',db,'glass',tint=tint[2],frame=(frit,17),h=.045)); H.append(lambda P:db(P)+frit*.3)
    return R,H,ds
def wells(bd): return Reg('well',lambda P:np.maximum(np.min([np.hypot(P[:,2]-z,P[:,1]-bd.wr-.004) for z in bd.wz],0)-bd.Ra+.004,.2-P[:,0]),code=14,q=2)
def undercode(bd,belt=None):
    def c(C):
        k=np.zeros(len(C))
        G=grad(bd.f,C); k[(G[:,1]<-.72)&(C[:,1]<bd.Tsill(C[:,2])+.05)]=14; return k
    return c
def hatch():
    W=1.70; bd=Body(W=W,H=1.50,hw=.85,zf=1.935,zr=-1.925,wz=(1.24,-1.26),wr=.31,ww=.195,Ra=.352,tx=.735,flare=.016,yb=.95,lean=.37,
        plan=[(-1.95,.79),(-1.6,.822),(-1.2,.84),(-.5,.846),(.4,.846),(1.2,.836),(1.6,.79),(1.95,.70)],
        crease=[(-1.95,.905),(-1.2,.875),(0,.835),(1.0,.80),(1.6,.765),(1.95,.72)],
        sec=[(-.70,.085),(-.62,.045),(-.52,.020),(-.42,.016),(-.30,.020),(-.18,.018),(-.08,.006),(0,0),(.06,.004),(.2,.03),(.4,.09)],
        nose=[(.10,.16),(.20,.075),(.27,.035),(.36,.010),(.46,.0),(.54,.004),(.62,.030),(.70,.075),(.78,.16),(.90,.34)],nbow=.235,
        tail=[(.10,.20),(.24,.085),(.34,.018),(.46,.0),(.56,.006),(.64,.030),(.80,.045),(1.0,.075),(1.4,.10)],tbow=.10,
        deck=[(-1.95,.98),(-1,1.0),(.6,1.0),(1.0,.955),(1.3,.905),(1.6,.825),(1.8,.745),(1.95,.67)],dcrown=.045,dcrown4=.03,
        ghw=[(-1.95,.70),(-1.6,.745),(-1.2,.782),(-.4,.80),(.3,.795),(.8,.765),(1.1,.73)],
        screen=[(.90,1.14),(1.0,.985),(1.2,.655),(1.4,.24),(1.5,-.02)],wbow=.15,back=[(.90,-1.90),(1.0,-1.865),(1.2,-1.735),(1.38,-1.53),(1.5,-1.33)],bbow=.09,
        roof=[(-1.95,1.36),(-1.5,1.405),(-1.0,1.458),(-.4,1.492),(.1,1.485),(.5,1.44),(.9,1.36)],sill=[(-1.95,.29),(-1.6,.215),(-1,.185),(1,.185),(1.6,.20),(1.95,.215)],
        dmods=[lambda x,z:.010*bump(x,-.1,.50+.10*np.clip((1.75-z)/.8,0,1),.018)*sst(1.86,1.6,z)],
        smods=[lambda y,z:-.012*np.exp(-((y-.70-.02*z)/.055)**2)*bump(z,-1.0,1.0,.25),lambda y,z:.012*np.exp(-((y-.36-.03*(-z))/.035)**2)*bump(z,-.75,.78,.12),cup(.02,.80),cup(-.86,.825)],arms=(.25,-.75))
    f=bd.f; F=Chart(0,f); K=Chart(180,f); HL=Chart(38,f); TL=Chart(150,f)
    R,H,ds=glasswork(bd,[[(.80,.968,.02),(.755,1.03,.02),(.26,1.355,.06),(-.30,1.385,.2),(-.90,1.350,.12),(-1.24,1.245,.05),(-1.37,1.10,.04),(-1.30,1.055,.04),(-.3,1.0,.3)]],
        [(.0,.99),(.625,1.0,.05),(.515,1.39,.06),(.0,1.42)],[(0,1.06),(.60,1.075,.05),(.535,1.345,.05),(0,1.375)],pillars=[(-.23,-.14,-.03),(-1.025,-.99,-.10)])
    hl=HL.uv(cast(f,[(.34,.625,4),(.33,.69,4),(.60,.755,4)],(0,0,-1))); hq=[(hl[0][0],.632,.02),(hl[0][1],.695,.02),(hl[0][2],.752,.10)]
    s3=HL.uv(cast(f,[(4,.795,1.40),(4,.745,1.47),(4,.665,1.62)],(-1,0,0))); hq+=[(s3[0][0],.800,.015),(s3[0][1],.735,.05),(s3[0][2],.665,.05)]; HQ=loop(hq,8)
    tk=TL.uv(cast(f,[(4,.90,-1.45),(4,.79,-1.55),(4,.72,-1.70)],(-1,0,0)))[0]; ti=TL.uv(cast(f,[(.46,.72,-4),(.48,.83,-4),(.62,.93,-4)],(0,0,1)))[0]; TQ=loop([(tk[0],.905,.015),(tk[1],.80,.05),(tk[2],.715,.04),(ti[0],.725,.03),(ti[1],.83,.03),(ti[2],.93,.05)],8)
    near=lambda P:1.05-P[:,2]; far=lambda P:P[:,2]+1.35
    regs=[wells(bd),Reg('head',HL.sd(HQ,lambda P:np.maximum(near(P),.2-P[:,0])),'lamp',4,.085,dir=HL.d,lens=19,h=.02),Reg('tail',TL.sd(TQ,lambda P:np.maximum(far(P),.3-P[:,0])),'lamp',5,.05,dir=TL.d,lens=20,h=.02,ga=1.),
        Reg('grille',F.sd(loop([(0,.545),(.34,.552,.02),(.42,.612,.03),(.33,.655,.02),(0,.664)]+[(-.33,.655,.02),(-.42,.612,.03),(-.34,.552,.02)]),near),'recess',18,.045,dir=(0,0,-1)),
        Reg('intake',F.sd(loop([(0,.245),(.50,.25,.03),(.585,.31,.03),(.50,.425,.05),(0,.428),(-.50,.425,.05),(-.585,.31,.03),(-.50,.25,.03)]),near),'recess',18,.06,dir=(0,0,-1),ga=1.),
        Reg('fog',F.sd(loop([(.625,.31,.03),(.755,.33,.03),(.745,.455,.03),(.585,.415,.03)]),near),'recess',3,.05,dir=(0,0,-1)),
        Reg('plater',K.sd(loop([(.30,.66,.03),(.33,.79,.03),(-.33,.79,.03),(-.30,.66,.03)]),far),'recess',0,.022,wall=0,dir=(0,0,1)),
        Reg('diff',lambda P:np.maximum(np.maximum(P[:,1]-.40-.03*sst(.5,.8,P[:,0]),far(P)),-9.),code=3,q=2),
        Reg('refl',K.sd(loop([(.56,.455,.01),(.74,.465,.01),(.73,.495,.01),(.56,.482,.01)]),far),code=5,depth=.003,q=1),Reg('sill',lambda P:np.maximum(P[:,1]-.262,np.maximum(np.abs(P[:,2])-1.6,.5-P[:,0])),code=3,q=2),Reg('lip',lambda P:np.maximum(P[:,1]-.235,near(P)),code=3,q=2)]+R
    cowl=Reg('cowl',lambda P:np.maximum(np.maximum(P[:,2]-(1.045-.17*(P[:,0]/.7)**2),.80-P[:,2]),np.maximum(P[:,0]-.70,.93-P[:,1])),code=3,q=2); regs.append(cowl)
    top=lambda P:np.maximum(.70-P[:,1],.7-P[:,2]); BN=loop([(-1.06,.0),(-.89,.70,.03),(-1.52,.645,.3),(-1.70,.50,.10),(-1.79,.0),(-1.70,-.50,.10),(-1.52,-.645,.3),(-.89,-.70,.03)],8)
    gaps=[sidegap([(.90,.285,.05),(.93,.62,.2),(.885,.95,.1),(.80,1.02,.05),(.27,1.415,.08),(-.20,1.435,.02),(-.19,.98,.05),(-.185,.285,.05)]),sidegap([(-.12,.285,.05),(-.12,1.435,.02),(-.90,1.405,.08),(-1.06,1.33,.05),(-1.06,1.05,.1),(-1.02,.86,.12),(-.87,.62,.12),(-.82,.285,.05)]),
        lambda P:np.where(top(P)<0,sdl(BN,-P[:,2],P[:,0]),1.),
        (lambda Q:lambda P:np.where((P[:,2]<-1.30)&(P[:,1]>.5),sdl(Q,P[:,0],P[:,1]),1.))(loop([(.60,.60,.06),(.665,.95,.05),(.625,1.10,.05),(.54,1.41,.06),(-.54,1.41,.06),(-.625,1.10,.05),(-.665,.95,.05),(-.60,.60,.06)])),
        sidegap([(-1.40,.60),(-1.58,.665,.05),(-1.72,.70),(-2.3,.70),(-2.3,0),(-1.4,0)],lambda P:P[:,2]+1.2),sidegap([(1.40,.60),(1.58,.665,.05),(1.75,.70),(2.3,.70),(2.3,0),(1.4,0)],lambda P:1.2-P[:,2])]
    base=prep(bd); uc=undercode(bd)
    def build(q):
        B=Buf(); res=shell(B,f,base,regs,gaps,q,uc); liner(B,q,bd,H,-1.72,.93,.27,belt=.955)
        dashboard(B,q,bd,.955,.72,-.36); [seat(B,q,x,.475,-.02) for x in((.36,))]; bench(B,q,.475,-.93,.60); steering(B,q,(-.36,.86,.43))
        mirror(B,q,(.93,1.015,.70),foot=(.79,.965,.75)); handle(B,q,bd,.02,.805); handle(B,q,bd,-.86,.83); fin(B,q,(0,1.472,-1.18)); underside(B,q,bd,.19,-1.75,1.6); exhaust(B,q,-.48,.285,-1.885)
        plate(B,cast(f,[(0,.48,4)],(0,0,-1))[0]+A([0,0,-.002]),(0,.08,1)) if q<3 else None; plate(B,cast(f,[(0,.725,-4)],(0,0,1))[0]+A([0,0,.02]),(0,.05,-1)) if q<3 else None
        wipers(B,q,bd,F,[((-.52,1.005),14,.52),((.08,1.0),12,.46)])
        if q<2:
            projector(B,HL,(hl[0][2]-.02,.698),.037,.028,20 if q==0 else 10); projector(B,HL,(hl[0][2]+.115,.722),.030,.030,20 if q==0 else 10); pipe(B,HL,[(hl[0][0]+.03,.660),(hl[0][2]-.02,.650),(s3[0][2]-.03,.684),(s3[0][1]-.03,.742)],.012,.0065,26,n=8 if q==0 else 5); pipe(B,HL,[(s3[0][1]-.04,.765),(s3[0][0]-.05,.785)],.02,.008,6,n=6)
            pipe(B,TL,[(tk[0]-.075,.880),(tk[1]-.075,.80),(tk[2]-.03,.745),(ti[0]+.03,.752)],.012,.0085,5,n=8 if q==0 else 5); pipe(B,TL,[(ti[2]-.0,.905),(ti[1]+.03,.83),(ti[1]+.05,.80)],.012,.0085,5,n=8 if q==0 else 5); pipe(B,TL,[(ti[1]+.07,.825),(tk[1]-.16,.825)],.024,.013,6,n=8)
            for c_ in[(.68,.375)]: projector(B,F,c_,.030,.022,18 if q==0 else 9)
            bars(B,bd,[.605],lambda y:.40,q,h=.016,dep=.022,inset=.004,code=2); bars(B,bd,[.335],lambda y:.575,q,h=.012,dep=.03,inset=.02,code=17)
            B.box((0,.845,cast(f,[(0,.845,-4)],(0,0,1))[0][2]-.004),(.62,.020,.022),2,bev=.006,mir=False)
        return B
    # roof spoiler is part of the shape
    finish('hatch',bd,build,wheel(.31,.195,'twin',5),980,[-.36,.42,.05],1.0,43,ww=.195,extra=.03)
CARS=dict(hatch=hatch)
def main():
    """each vehicle is cached on its own, so single ones can be rebuilt; the game file is the merge of all"""
    import tempfile; cd=os.environ.get('CAR_CACHE') or os.path.join(tempfile.gettempdir(),'carcache'); os.makedirs(cd,exist_ok=True)
    for n in (ONLY or CARS): ALL.clear(); CARS[n](); mb.write(cd+'/%s.bin'%n,ALL); json.dump(META[n],open(cd+'/%s.json'%n,'w'))
    out=os.environ.get('CAR_OUT') or OUT; got=[n for n in CARS if os.path.exists(cd+'/%s.bin'%n)]; raw=[open(cd+'/%s.bin'%n,'rb').read() for n in got]
    with open(out+'/vehicles.bin','wb') as f: f.write(struct.pack('<I',sum(struct.unpack('<I',r[:4])[0] for r in raw))); [f.write(r[4:]) for r in raw]
    json.dump({n:json.load(open(cd+'/%s.json'%n)) for n in got},open(out+'/vehicles.json','w'))
main()

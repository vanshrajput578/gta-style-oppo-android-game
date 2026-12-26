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
HM=[.046,.075,.11,.26]      # longest edge next to a cut, per level
HK=1.               # coarser cuts for very large vehicles
HULL=[4600,1700,700,220]    # triangles of half a body shell before cutting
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
    P,T=decimate(*base,HULL[q]); P=proj(f,P,3); P,T=clean(P,T); P,T=cutline(P,T,lambda p:p[:,0],f); T=T[P[T].mean(1)[:,0]>0]; P[np.abs(P[:,0])<.0008,0]=0; h=HM[q]*HK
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
    w=.0031 if q==0 else .0045; bv=.0032 if q==0 else 0.
    for p in np.unique(pan[pan>=0]):
        t=T[pan==p]; kk=kc[pan==p]; E=offx0(P,Ed[(po==p)&(pn>=0)&(pn!=p)]); D=P
        if len(E):
            E=E; t0=t; mp=tuck(P,np.concatenate([t,t*0+t]),E,w+bv+.004); keep=None; m=pull(P,N,E); D=P+m*(w+bv); lo=P+m*w-N*.0022
            if q==0: strip(B,lo,D,E,0,N0=N,N1=N,ao=.6); strip(B,P-N*.013,lo,E,3,N0=N*.4+m,N1=N*.4+m,b=1.)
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
        uv=np.atleast_2d(A(uv,float)); o=uv[:,0:1]*s.t+uv[:,1:2]*A([0,1,0])+s.d*6.; return cast(s.fn,o,-s.d,10.)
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
    cuts=[lambda p:((p-c)@R)[:,2]+.0335,lambda p:((p-c)@R)[:,1]+b*.42]+([lambda p:np.abs(((p-c)@R)[:,1]+.002)-.007] if q==0 and ind else []); B.blob(f,c-.16,c+.16,.009 if q==0 else .016,N_,0,codef=cf,cuts=cuts if q<2 else cuts[:1],hm=.022 if q==0 else .04)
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
    cz=A([[-w-.03,-.18,-.42],[w+.03,h+.30,.50]]); o=A([x,y,z]); B.blob(f,o+cz[0],o+cz[1],.017 if q==0 else .03,760 if q==0 else 200,code,mir=mir)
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
    o=A([0,y,z]); B.blob(f,o+A([-w-.03,-.18,-.42]),o+A([w+.03,h+.22,.48]),.02 if q==0 else .035,900 if q==0 else 240,code,mir=False)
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
    B.blob(f,(-w,y-hg*2-.08,z-.86),(w,y+.09,z+depth*1.7),.022 if q==0 else .045,1000 if q==0 else 300,22,mir=False)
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
    P,T=snets(f,(-.03,y0-.02,z0-.05),(bd.hw+.02,bd.H+.02,z1+.05),.03); P=proj(f,P,2); P,T=decimate(P,T,[1000,360,140][q]); P=proj(f,P,2); P,T=cutline(P,T,lambda p:p[:,0]); T=T[P[T].mean(1)[:,0]>0]
    if q<2:
        for g in holes: P,T=refine(P,T,g,HK*(.07 if q==0 else .14)); P,T=cutline(P,T,g)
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
        B=Buf(); nt=[48,26,18,10][q]; st=r-rr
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
        T=A(T); pg=lambda p:gf(np.hypot(p[:,1],p[:,2]),np.arctan2(p[:,2],p[:,1])); P,T=refine(P,T,pg,[.019,.034,.06][q]); P,T=cutline(P,T,pg,None,.2); P,T=clean(P,T); T=T[pg(P[T].mean(1))<0]; P,T=clean(P,T)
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
    META[name]=dict(wheels=[[bd.tx,bd.wz[0]],[bd.tx2 if hasattr(bd,'tx2') else bd.tx,bd.wz[1]]],r=bd.wr,w=k.pop('ww'),mass=mass,dims=[round(bd.W,3),round(bd.H+k.pop('extra',0.),3),round(getattr(bd,"L",bd.zf-bd.zr),3)],seat=seat,power=power,top=top,**k); print('CAR',name,'body+glass / wheel triangles per level:',tr,'%.0fs'%(time.time()-t0),flush=True)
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
        dmods=[lambda x,z:.010*bump(x,-.1,.50+.10*np.clip((1.75-z)/.8,0,1),.05)*sst(1.86,1.6,z)],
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
def mir(s): return loop([(x,y,*r) for x,y,*r in s]+[(-x,y,*r) for x,y,*r in s[::-1]],8)
def lq(ch,f,pts):
    """drawing points given on the front (f x y), rear (r x y) or side (s z y) of the car, moved to a chart"""
    o=[]
    for k,a,y,*r in pts: P=cast(f,[(a,y,9.) if k=='f' else ((a,y,-9.) if k=='r' else (4.,y,a))],dict(f=(0,0,-1),r=(0,0,1),s=(-1,0,0))[k],9. if k!='s' else 4.); o.append((float(ch.uv(P)[0][0]),y,*r))
    return o
def rowseats(B,q,rows,w=.25,h=.62,low=False):
    for r in rows:
        if r[0]=='bench': bench(B,q,r[1],r[2],r[3])
        else: seat(B,max(q,2) if low and q<3 else q,r[0],r[1],r[2],w=w,h=h)
def car(name,bd,S,wh,mass,seat_,power,top,**meta):
    """assemble a vehicle from its drawing S: glass, lamps, openings, shut lines, cabin and loose parts"""
    f=bd.f; F=Chart(0,f); K=Chart(180,f); HL=Chart(S.get('hyaw',38),f); TL=Chart(S.get('tyaw',150),f); zn=S.get('znear',bd.zf-.9); zt=S.get('zfar',bd.zr+.6); near=lambda P:zn-P[:,2]; far=lambda P:P[:,2]-zt; belt=S['belt']
    R,H,ds=glasswork(bd,S['side'],S.get('ws'),S.get('bl'),S.get('pil',()),belt=belt,tint=S.get('tint',(.35,.25,.55)))
    regs=[wells(bd)]+list(S.get('first',[]))
    if 'head' in S: regs.append(Reg('head',HL.sd(loop(lq(HL,f,S['head']),8),lambda P:np.maximum(near(P),.15-P[:,0])),'lamp',4,S.get('hdep',.085),dir=HL.d,lens=19,h=.022))
    if 'tail' in S: regs.append(Reg('tail',TL.sd(loop(lq(TL,f,S['tail']),8),lambda P:np.maximum(far(P),.05-P[:,0])),'lamp',5,.045,dir=TL.d,lens=20,h=.022,ga=1.))
    for i,(pts,dep,code,ga) in enumerate(S.get('open',[])): regs.append(Reg('open%d'%i,F.sd(mir(pts),near),'recess',code,dep,dir=(0,0,-1),ga=ga))
    for i,(pts,dep,code) in enumerate(S.get('pods',[])): regs.append(Reg('pod%d'%i,F.sd(loop(pts),near),'recess',code,dep,dir=(0,0,-1)))
    if 'plater' in S: regs.append(Reg('plater',K.sd(mir(S['plater']),lambda P:far(P)),'recess',0,.022,wall=0,dir=(0,0,1)))
    if 'refl' in S: x,y=S['refl']; regs.append(Reg('refl',K.sd(loop([(-x-.09,y,.01),(-x+.09,y-.008,.01),(-x+.09,y+.02,.01),(-x-.09,y+.03,.01)]),far),code=5,depth=.003,q=1))
    if 'diff' in S: regs.append(Reg('diff',lambda P:np.maximum(P[:,1]-S['diff']-.03*sst(.5,.8,P[:,0]),far(P)),code=3,q=2))
    if 'lip' in S: regs.append(Reg('lip',lambda P:np.maximum(P[:,1]-S['lip'],near(P)),code=3,q=2))
    if 'sill' in S: regs.append(Reg('sill',lambda P:np.maximum(P[:,1]-S['sill'],np.maximum(np.abs(P[:,2]-.5*(bd.wz[0]+bd.wz[1]))-.55*(bd.wz[0]-bd.wz[1]),.4-P[:,0])),code=3,q=2))
    regs+=R
    if 'cowl' in S: zc,yc=S['cowl']; regs.append(Reg('cowl',lambda P:np.maximum(np.maximum(P[:,2]-(zc-.17*(P[:,0]/.7)**2),zc-.25-P[:,2]),np.maximum(P[:,0]-S.get('cowlx',.70),yc-P[:,1])),code=3,q=2))
    regs+=S.get('last',[]); gaps=[sidegap(d) for d in S.get('doors',[])]
    if 'bonnet' in S:
        BN=loop([(-z,x,*r) for z,x,*r in S['bonnet']]+[(-z,-x,*r) for z,x,*r in S['bonnet'][::-1]],8); yb=S.get('bony',.6); zb=S['bonnet'][1][0]-.2; gaps.append(lambda P:np.where((P[:,1]>yb)&(P[:,2]>zb),sdl(BN,-P[:,2],P[:,0]),1.))
    if 'boot' in S: BT=mir(S['boot']); gaps.append(lambda P:np.where(P[:,1]>.4,np.maximum(sdl(BT,P[:,0],P[:,1]),P[:,2]-S.get('bootz',-1.3)),1.))
    gaps+=S.get('gaps',[])
    for z,y in S.get('bump',[]): sg=1 if z>0 else -1; gaps.append(sidegap([(sg*(abs(z)-.0),y),(sg*(abs(z)+.18),y+.06,.05),(sg*(abs(z)+.32),y+.09),(sg*9,y+.09),(sg*9,0),(sg*abs(z),0)],lambda P,sg=sg:.4-sg*P[:,2]))
    base=prep(bd,S.get('h',.016)); uc0=undercode(bd); cf=S.get('codef'); uc=(lambda C:cf(C,uc0(C))) if cf else uc0
    pl=[cast(f,[(0,y,9. if d>0 else -9.)],(0,0,-d),9.)[0]+A([0,0,-d*o]) for y,d,o in((S['plf'],1,.002),(S['plr'],-1,S.get('plo',.02)))]
    def build(q):
        B=Buf(); shell(B,f,base,regs,gaps,q,uc); L=S['cabin']; liner(B,q,bd,H,L[0],L[1],L[2],belt=belt+.005)
        if 'dash' in S: dashboard(B,q,bd,*S['dash'],seat_[0],**S.get('dashk',{})); steering(B,q,S['steer'],**S.get('steerk',{}))
        rowseats(B,q,S.get('seats',[]))
        if 'mirror' in S: mirror(B,q,*S['mirror'],**S.get('mirrork',{}))
        for z,y in S.get('handles',[]): handle(B,q,bd,z,y,S.get('hcode',0))
        if 'fin' in S: fin(B,q,S['fin'])
        underside(B,q,bd,S.get('uy',.19),bd.zr+.15,bd.zf-.35)
        for x,y,z in S.get('exh',[]): exhaust(B,q,x,y,z,r=S.get('exr',.032))
        if q<3: plate(B,pl[0],(0,.06,1)); plate(B,pl[1],(0,.04,-1))
        if 'wip' in S: wipers(B,q,bd,F,S['wip'])
        if q<2:
            n=20 if q==0 else 9
            for p,r in S.get('proj',[]): projector(B,HL,lq(HL,f,[p])[0][:2],r,.03,n)
            for p,r in S.get('fogs',[]): projector(B,F,p,r,.024,n)
            for ch,k,ins,r,code in((HL,'drl',.012,.0065,26),(HL,'hind',.02,.008,6),(TL,'strips',.012,.0085,5),(TL,'tind',.022,.012,6)):
                for pts in S.get(k,[]): pipe(B,ch,[p[:2] for p in lq(ch,f,pts)],ins,r,code,n=8 if q==0 else 5)
        for y,x,h,ins,code in S.get('bars',[]):
            if q<2: bars(B,bd,[y],lambda _:x,q,h=h,dep=.02,inset=ins,code=code,z=1)
        if 'chr' in S and q<3: y,x=S['chr']; z=cast(f,[(0,y,-9)],(0,0,1),9.)[0][2]; B.box((0,y,z-.003),(x*2,.018,.022),2,bev=.006 if q<2 else 0,mir=False)
        if 'extra' in S: S['extra'](B,q)
        return B
    finish(name,bd,build,wh,mass,seat_,power,top,ww=bd.ww,extra=S.get('extrah',0.),**meta)
SEC=[(-.70,.085),(-.62,.045),(-.52,.020),(-.42,.016),(-.30,.020),(-.18,.018),(-.08,.006),(0,0),(.06,.004),(.2,.03),(.4,.09)]
def rail(bd,x,zs,h):
    P=cast(bd.f,[(x,4.,z) for z in zs],(0,-1,0)); P[1:-1,1]+=h; P[0,1]-=.01; P[-1,1]-=.01; return P
def lightbar(B,q,y,z,w=1.16):
    B.box((0,y,z),(w*.9,.03,.20),3,bev=.01 if q<2 else 0,mir=False); [B.box((s*w*.29,y+.06,z),(w*.40,.085,.23),10 if s<0 else 11,bev=.03 if q<2 else 0,mir=False) for s in(-1,1)]; B.box((0,y+.055,z),(w*.17,.07,.20),4,bev=.015 if q<2 else 0,mir=False)
    if q<2: [B.box((s*w*.44,y-.03,z),(.05,.06,.10),3,mir=False) for s in(-1,1)]
def sedan(name='sedan',police=False,taxi=False):
    bd=Body(W=1.78,H=1.455,hw=.89,zf=2.21,zr=-2.21,wz=(1.36,-1.34),wr=.325,ww=.205,Ra=.366,tx=.775,flare=.016,yb=.96,lean=.40,
        plan=[(-2.25,.81),(-1.9,.855),(-1.34,.882),(-.4,.888),(.5,.886),(1.36,.876),(1.8,.83),(2.25,.73)],crease=[(-2.25,.915),(-1.3,.895),(0,.855),(1.2,.82),(1.8,.785),(2.25,.73)],sec=SEC,
        nose=[(.10,.17),(.20,.075),(.28,.03),(.38,.006),(.50,.0),(.60,.012),(.68,.04),(.76,.09),(.84,.19),(.95,.36)],nbow=.27,tail=[(.10,.22),(.24,.09),(.34,.02),(.46,.0),(.58,.004),(.68,.030),(.85,.05),(1.0,.075),(1.1,.11)],tbow=.13,
        deck=[(-2.25,1.03),(-2.12,1.035),(-1.6,1.045),(-1,1.05),(.8,1.01),(1.12,.965),(1.5,.915),(1.85,.84),(2.08,.76),(2.25,.67)],dcrown=.045,dcrown4=.03,
        ghw=[(-1.9,.66),(-1.3,.755),(-.5,.812),(.3,.812),(.9,.775),(1.2,.74)],screen=[(.90,1.27),(1.0,1.10),(1.2,.77),(1.36,.45),(1.46,.18)],wbow=.15,back=[(.90,-2.06),(1.02,-1.80),(1.2,-1.42),(1.34,-1.06),(1.46,-.66)],bbow=.14,bn=.5,
        roof=[(-1.7,1.27),(-1.0,1.385),(-.4,1.445),(0,1.455),(.4,1.42),(.9,1.33)],sill=[(-2.25,.31),(-1.8,.225),(-1,.19),(1,.19),(1.8,.21),(2.25,.23)],
        dmods=[lambda x,z:.010*bump(x,-.1,.50+.10*np.clip((2.0-z)/.8,0,1),.05)*sst(2.10,1.85,z)*sst(.6,.9,z)],smods=[lambda y,z:-.012*np.exp(-((y-.72-.02*z)/.055)**2)*bump(z,-1.0,1.0,.25),lambda y,z:.012*np.exp(-((y-.37+.03*z)/.035)**2)*bump(z,-.85,.85,.12),cup(.08,.825),cup(-.86,.845)],arms=(.25,-.75))
    st=[]
    if police: st=[Reg('band',lambda P:np.maximum(np.maximum(np.abs(P[:,1]-.60-.0*P[:,2])-.095,np.abs(P[:,2])-1.90),.5-P[:,0]),code=12,panel=True,q=3)]
    if taxi: st=[Reg('band',lambda P:np.maximum(np.maximum(np.minimum(np.abs(P[:,1]-.70)-.022,np.abs(P[:,1]-.635)-.012),np.abs(P[:,2]+.0)-.93),.5-P[:,0]),code=12,panel=True,q=1)]
    def extra(B,q):
        if police:
            lightbar(B,q,1.49,-.05)
            if q<2: # push bar
                for s in(-1,1): B.tube([(s*.26,.30,2.20),(s*.26,.36,2.30),(s*.26,.70,2.30),(s*.22,.76,2.22)],.024,3,n=8,mir=False)
                [B.tube([(-.40,y,2.30),(.40,y,2.30)],.022,3,n=8,mir=False) for y in(.42,.64)]
            if q<2: B.tube([(.5,1.43,-1.0),(.5,1.62,-1.35)],[.006,.002],3,n=5,mir=False)
        if taxi: B.box((0,1.535,-.10),(.44,.13,.15),26,bev=.03 if q<2 else 0,mir=False,g=.5); B.box((0,1.465,-.10),(.47,.03,.18),3,mir=False); [B.add([(-s*.17,1.49,-.10+s*.0765),(s*.17,1.49,-.10+s*.0765),(s*.17,1.58,-.10+s*.0765),(-s*.17,1.58,-.10+s*.0765)],[[0,1,2],[0,2,3]],9,N=A([[0,0,s*1.]]*4),uv=[(0,1),(1,1),(1,0),(0,0)],mir=False,g=2.) for s in(-1,1)] if q<3 else 0
    S=dict(belt=.965,side=[[(.88,.985,.02),(.82,1.05,.02),(.34,1.318,.06),(-.20,1.352,.2),(-.72,1.335,.12),(-1.08,1.235,.08),(-1.40,1.085,.03),(-1.32,1.045,.03),(-.3,1.005,.3)]],ws=[(0,1.005),(.62,1.015,.05),(.505,1.345,.06),(0,1.378)],bl=[(0,1.085),(.60,1.095,.05),(.50,1.32,.05),(0,1.35)],pil=[(-.175,-.085,-.03),(-1.055,-1.02,-.12)],
        head=[('f',.40,.655,.02),('f',.40,.72,.02),('f',.64,.775,.10),('s',1.62,.815,.015),('s',1.70,.75,.05),('s',1.86,.675,.05)],proj=[(('f',.62,.722),.036),(('f',.735,.738),.030)],drl=[[('f',.43,.70),('f',.60,.678),('s',1.90,.70),('s',1.76,.755)]],hind=[[('s',1.76,.775),('s',1.68,.795)]],
        tail=[('s',-1.74,.945,.015),('s',-1.84,.83,.05),('s',-1.98,.765,.04),('r',.47,.775,.03),('r',.45,.87,.03),('r',.55,.965,.05)],strips=[[('s',-1.86,.92),('s',-1.92,.84),('r',.74,.80),('r',.50,.80)],[('r',.57,.93),('r',.70,.925),('s',-1.98,.90)]],tind=[[('r',.52,.865),('r',.74,.865)]],
        open=[([(0,.545),(.33,.55,.02),(.385,.635,.03),(.355,.715,.03),(0,.728)],.045,18,0.),([(0,.245),(.52,.25,.03),(.60,.31,.03),(.52,.415,.05),(0,.42)],.06,18,1.)],bars=[(.594,.355,.010,.006,2),(.636,.372,.010,.006,2),(.678,.362,.010,.006,2),(.33,.56,.012,.02,17)],
        pods=[([(.655,.30,.03),(.80,.33,.03),(.79,.455,.03),(.615,.415,.03)],.05,3)],fogs=[((.715,.375),.03)],plater=[(0,.70),(.30,.70,.03),(.32,.83,.03),(0,.83)],refl=(.66,.45),diff=.38,lip=.235,sill=.262,cowl=(1.155,.94),
        bonnet=[(1.165,0),(.985,.73,.03),(1.66,.70,.3),(1.92,.55,.10),(2.035,0)],bootz=-1.83,boot=[(0,.655),(.60,.655,.05),(.655,.95,.05),(.655,1.6),(0,1.6)],bump=[(1.52,.62),(-1.50,.64)],
        doors=[[(1.03,.29,.05),(1.05,.62,.2),(.99,.95,.1),(.89,1.03,.05),(.34,1.365,.08),(-.135,1.39,.02),(-.13,.98,.05),(-.125,.29,.05)],[(-.06,.29,.05),(-.06,1.39,.02),(-.72,1.37,.08),(-1.07,1.26,.08),(-1.13,1.06,.1),(-1.10,.88,.12),(-.95,.64,.12),(-.90,.29,.05)]],
        cabin=(-1.72,1.05,.27),dash=(.965,.84),steer=(-.36,.88,.53),seats=[(.36,.50,.03),('bench',.50,-.86,.62)],mirror=((.965,1.025,.80),),mirrork=dict(foot=(.82,.985,.86)),handles=[(.08,.83),(-.86,.85)],fin=(0,1.422,-.98),exh=[(-.55,.295,-2.16)],plf=.475,plr=.765,wip=[((-.54,1.02),13,.54),((.08,1.01),11,.47)],chr=None,first=[],last=st,extra=extra); S.pop('chr')
    car(name,bd,S,wheel(.325,.205,'multi' if not (police or taxi) else 'five',10 if not (police or taxi) else 5,steel=taxi),1280,[-.36,.44,.10],1.35 if police else 1.05,58 if police else 46)
def coupe():
    bd=Body(W=1.90,H=1.245,hw=.95,zf=2.2,zr=-2.2,wz=(1.36,-1.30),wr=.345,ww=.25,Ra=.380,tx=.815,flare=.026,yb=.87,lean=.50,y0=.07,xin=.20,
        plan=[(-2.25,.87),(-1.8,.925),(-1.3,.940),(-.5,.915),(.3,.905),(1.36,.932),(1.8,.88),(2.25,.77)],crease=[(-2.25,.875),(-1.3,.85),(-.3,.775),(.6,.745),(1.4,.765),(2.0,.67),(2.25,.60)],
        sec=[(-.64,.085),(-.56,.05),(-.47,.026),(-.38,.020),(-.28,.028),(-.17,.026),(-.07,.008),(0,0),(.06,.004),(.2,.03),(.4,.09)],
        nose=[(.08,.14),(.14,.055),(.2,.015),(.3,.0),(.40,.008),(.48,.04),(.56,.105),(.64,.21),(.8,.46)],nbow=.30,tail=[(.08,.26),(.25,.10),(.36,.03),(.48,.0),(.6,.008),(.72,.035),(.84,.06),(1.0,.10)],tbow=.12,
        deck=[(-2.25,.965),(-2.05,.965),(-1.6,.955),(-1,.94),(.5,.875),(.92,.86),(1.36,.835),(1.7,.745),(2.0,.62),(2.25,.52)],dcrown=.02,dcrown4=.02,
        ghw=[(-2.0,.62),(-1.3,.735),(-.6,.80),(.2,.80),(.8,.745),(1.0,.71)],screen=[(.80,1.24),(.9,1.02),(1.05,.68),(1.18,.31),(1.25,.0)],wbow=.17,wn=.42,back=[(.84,-2.02),(.95,-1.74),(1.08,-1.34),(1.18,-.92),(1.25,-.45)],bbow=.12,bn=.34,
        roof=[(-1.8,1.02),(-1.0,1.165),(-.5,1.225),(-.1,1.242),(.3,1.21),(.8,1.11)],sill=[(-2.25,.29),(-1.8,.20),(-1,.145),(1,.145),(1.8,.145),(2.25,.15)],rcrown=.04,gr=dict(ws=.09,rail=.11,hd=.14,bk=.12,cp=.16),
        dmods=[lambda x,z:.016*bump(x,-.1,.36+.16*np.clip((1.95-z)/.9,0,1),.06)*sst(2.0,1.7,z)*sst(.7,.95,z)],smods=[lambda y,z:-.022*np.exp(-((y-.56-.05*z)/.07)**2)*bump(z,-.75,.85,.3),lambda y,z:.016*np.exp(-((y-.27)/.04)**2)*bump(z,-.75,.80,.12)],arms=(.10,))
    strp=Reg('strp',lambda P:np.maximum(np.abs(P[:,0]-.155)-.085,.50-P[:,1]),code=12,panel=True,q=3)
    def extra(B,q):
        P=[(x,1.045-.012*(x/.8)**2,-2.06+.05*(x/.8)**2) for x in np.linspace(-.80,.80,13 if q==0 else 5)]; B.tube(P,.135,0,n=14 if q==0 else 6,flat=.13,up=(0,1,-.12),mir=False)
        for s in(-1,1): B.box((s*.62,.99,-2.03),(.028,.11,.12),3,bev=.008 if q==0 else 0,mir=False)
        if q<2: # splitter and diffuser fins
            [B.box((x,.275,-2.04),(.012,.09,.20),3,mir=False) for x in(-.40,-.15,.15,.40)]
    S=dict(belt=.885,side=[[(.68,.905,.02),(.62,.95,.02),(.22,1.12,.05),(-.25,1.152,.2),(-.65,1.122,.1),(-.98,1.03,.06),(-1.16,.965,.02),(-.4,.912,.3)]],ws=[(0,.905),(.62,.91,.05),(.47,1.150,.06),(0,1.178)],bl=[(0,.99),(.52,.995,.05),(.42,1.13,.05),(0,1.15)],tint=(.42,.28,.6),
        head=[('f',.46,.50,.02),('f',.46,.545,.02),('s',1.58,.685,.02),('s',1.66,.62,.05),('s',1.88,.535,.05)],proj=[(('f',.66,.545),.028),(('f',.76,.558),.024)],drl=[[('f',.49,.515),('f',.70,.522),('s',1.80,.575),('s',1.66,.655)]],hind=[[('s',1.74,.65),('s',1.68,.665)]],hdep=.07,
        tail=[('s',-1.80,.865,.02),('s',-1.92,.785,.03),('r',.12,.775,.02),('r',.12,.845,.02),('r',.70,.875,.05)],strips=[[('r',.16,.825),('r',.72,.848),('s',-1.96,.845)],[('r',.16,.795),('r',.74,.805)]],tind=[],
        open=[([(0,.19),(.52,.195,.03),(.60,.27,.03),(.50,.41,.05),(0,.425)],.07,18,1.)],bars=[(.30,.56,.012,.02,17)],pods=[([(.67,.21,.02),(.83,.25,.03),(.82,.41,.03),(.64,.37,.04)],.07,18)],plater=[(0,.50),(.32,.50,.03),(.34,.64,.03),(0,.64)],refl=(.74,.40),diff=.36,lip=.175,sill=.21,cowl=(1.09,.82),
        bonnet=[(1.10,0),(.93,.72,.03),(1.62,.70,.3),(1.90,.48,.12),(1.99,0)],bony=.5,bootz=-1.78,boot=[(0,.655),(.66,.655,.05),(.70,.85,.05),(.70,1.5),(0,1.5)],bump=[(1.55,.52),(-1.48,.60)],
        doors=[[(.86,.235,.05),(.90,.5,.2),(.84,.82,.1),(.72,.95,.05),(.24,1.165,.08),(-.42,1.185,.05),(-.66,1.02,.1),(-.70,.75,.15),(-.62,.235,.05)]],
        cabin=(-1.45,.88,.20),dash=(.84,.62),steer=(-.38,.73,.22),steerk=dict(tilt=.30),dashk=dict(hg=.13),seats=[(.38,.36,-.36)],mirror=((.985,.93,.60),(.10,.06,.075)),mirrork=dict(foot=(.80,.895,.66),code=17),handles=[(-.50,.735)],exh=[(x,.30,-2.12) for x in(-.60,-.50,.50,.60)],exr=.04,plf=.20,plr=.57,uy=.15,wip=[((-.52,.92),9,.56),((.08,.912),8,.48)],last=[strp],extra=extra)
    car('coupe',bd,S,wheel(.345,.25,'twin',5,rf=.74),1340,[-.38,.32,-.30],2.0,70)
def suv():
    bd=Body(W=1.90,H=1.72,hw=.95,zf=2.28,zr=-2.28,wz=(1.42,-1.38),wr=.39,ww=.25,Ra=.435,tx=.81,flare=.022,yb=1.12,lean=.27,y0=.22,xin=.20,
        plan=[(-2.3,.875),(-1.9,.915),(-1.38,.936),(-.4,.94),(.5,.94),(1.42,.932),(1.9,.89),(2.3,.80)],crease=[(-2.3,1.075),(-1.2,1.06),(0,1.03),(1.2,1.01),(1.9,.97),(2.3,.91)],sec=[(-.82,.09),(-.72,.05),(-.60,.022),(-.45,.016),(-.30,.02),(-.16,.018),(-.07,.006),(0,0),(.06,.004),(.2,.03),(.4,.09)],
        nose=[(.2,.16),(.32,.07),(.40,.03),(.52,.0),(.66,.0),(.80,.015),(.92,.045),(1.0,.10),(1.1,.22)],nbow=.24,tail=[(.2,.2),(.36,.07),(.46,.01),(.6,.0),(.74,.015),(.9,.035),(1.1,.055),(1.7,.10)],tbow=.09,
        deck=[(-2.3,1.17),(.8,1.18),(1.1,1.150),(1.5,1.11),(1.9,1.04),(2.15,.96),(2.3,.87)],ghw=[(-2.3,.80),(-1.8,.838),(-1,.868),(.3,.868),(.9,.835),(1.2,.80)],screen=[(1.06,1.30),(1.15,1.16),(1.4,.80),(1.6,.48),(1.72,.25)],wbow=.13,wn=.58,back=[(1.06,-2.20),(1.2,-2.15),(1.45,-2.03),(1.62,-1.90),(1.72,-1.74)],bbow=.08,bn=.93,
        roof=[(-2.2,1.625),(-1.5,1.685),(-.6,1.715),(.1,1.705),(.5,1.66),(1.0,1.56)],sill=[(-2.3,.42),(-1.8,.33),(-1,.29),(1,.29),(1.8,.31),(2.3,.35)],dmods=[lambda x,z:.014*bump(x,-.1,.52+.10*np.clip((2.0-z)/.8,0,1),.05)*sst(2.18,1.9,z)*sst(.7,1.,z)],smods=[lambda y,z:-.012*np.exp(-((y-.86-.02*z)/.06)**2)*bump(z,-1.0,1.0,.25),cup(.10,.985),cup(-.86,1.0)],arms=(.25,-.75))
    clad=Reg('clad',lambda P:np.maximum(np.minimum(np.min([np.hypot(P[:,2]-z,P[:,1]-.394) for z in bd.wz],0)-bd.Ra-.055,np.maximum(P[:,1]-.44,np.abs(P[:,2]-.02)-1.1)),.5-P[:,0]),code=3,depth=.0,q=2)
    def extra(B,q):
        n=8 if q==0 else 5
        if q<3: B.tube(rail(bd,.62,[.38,.26,-.2,-.7,-1.2,-1.55,-1.68],.045),.017,2,n=n)
    S=dict(belt=1.125,side=[[(.94,1.145,.02),(.88,1.21,.02),(.42,1.55,.06),(-.1,1.60,.2),(-1.2,1.59,.15),(-1.70,1.53,.08),(-1.86,1.30,.06),(-1.80,1.20,.05),(-.3,1.165,.3)]],ws=[(0,1.17),(.66,1.18,.05),(.56,1.59,.06),(0,1.625)],bl=[(0,1.20),(.65,1.21,.06),(.57,1.545,.06),(0,1.58)],pil=[(-.13,-.04,-.02),(-1.14,-1.07,-.03)],
        head=[('f',.50,.82,.02),('f',.50,.915,.02),('f',.70,.94,.06),('s',1.80,.965,.02),('s',1.86,.86,.05),('s',1.98,.82,.04)],proj=[(('f',.65,.875),.042),(('f',.775,.885),.034)],drl=[[('f',.53,.90),('f',.53,.838),('f',.74,.838),('s',1.96,.85)]],hind=[[('s',1.95,.93),('s',1.88,.94)]],hyaw=35,
        tail=[('s',-1.98,1.10,.03),('s',-2.02,.88,.04),('r',.64,.86,.04),('r',.62,1.10,.04)],strips=[[('r',.66,1.07),('r',.66,.89),('r',.80,.885)],[('r',.72,1.07),('r',.82,1.06)]],tind=[[('r',.73,.97),('r',.82,.97)]],
        open=[([(0,.70),(.38,.705,.03),(.455,.80,.03),(.43,.925,.04),(0,.935)],.05,18,0.),([(0,.40),(.58,.405,.03),(.66,.47,.03),(.58,.56,.05),(0,.565)],.06,18,1.)],bars=[(.76,.40,.018,.004,2),(.815,.43,.018,.004,2),(.87,.42,.018,.004,2)],pods=[([(.70,.45,.03),(.84,.47,.03),(.83,.60,.03),(.68,.57,.03)],.05,3)],fogs=[((.76,.525),.034)],
        plater=[(0,.80),(.30,.80,.03),(.33,.95,.03),(0,.95)],refl=(.70,.56),diff=.52,lip=.40,cowl=(1.17,1.09),bony=.8,bonnet=[(1.20,0),(1.01,.76,.03),(1.70,.74,.3),(2.0,.60,.10),(2.10,0)],boot=[(0,.74),(.62,.74,.06),(.70,1.10,.05),(.66,1.30,.06),(.57,1.62,.06),(0,1.62)],bump=[(1.64,.72),(-1.60,.74)],
        doors=[[(1.0,.40,.05),(1.0,.78,.2),(1.0,1.1,.1),(.92,1.2,.05),(.43,1.605,.08),(-.09,1.64,.02),(-.085,.40,.05)],[(-.02,.40,.05),(-.02,1.64,.02),(-1.02,1.63,.08),(-1.19,1.5,.1),(-1.19,1.2,.1),(-1.12,.98,.12),(-.93,.78,.1),(-.88,.40,.05)]],
        cabin=(-2.05,1.05,.38),dash=(1.13,.86),steer=(-.40,1.03,.60),steerk=dict(tilt=.5),seats=[(.40,.64,.13),('bench',.64,-.82,.66)],mirror=((1.03,1.185,.86),(.105,.085,.075)),mirrork=dict(foot=(.88,1.14,.92)),handles=[(.10,.99),(-.86,1.005)],fin=(0,1.685,-1.55),exh=[(-.62,.40,-2.22)],plf=.635,plr=.875,uy=.29,wip=[((-.55,1.185),12,.56),((.08,1.175),11,.48)],first=[clad],extra=extra,extrah=.06)
    car('suv',bd,S,wheel(.39,.25,'six',6,rf=.68),1750,[-.40,.58,.20],1.2,47)
def pickup():
    bx=lambda x,y,z:rbox((x,y,z),(0,1.42,-1.555),(.785,.55,.865),.05)
    bd=Body(W=1.90,H=1.755,hw=.95,zf=2.5,zr=-2.5,wz=(1.52,-1.52),wr=.39,ww=.24,Ra=.435,tx=.80,flare=.022,yb=1.11,lean=.26,y0=.24,xin=.17,
        plan=[(-2.52,.905),(-2.2,.93),(-1.52,.938),(-.4,.94),(.5,.94),(1.52,.932),(2.1,.885),(2.52,.80)],crease=[(-2.52,1.03),(-1.2,1.03),(0,1.02),(1.4,1.0),(2.1,.96),(2.52,.90)],sec=[(-.82,.09),(-.72,.05),(-.60,.022),(-.45,.016),(-.30,.02),(-.16,.018),(-.07,.006),(0,0),(.06,.004),(.2,.012),(.4,.05)],ck=.10,
        nose=[(.2,.16),(.32,.07),(.40,.03),(.52,.0),(.66,.0),(.80,.012),(.92,.04),(1.0,.10),(1.1,.22)],nbow=.22,tail=[(.2,.12),(.40,.05),(.50,.0),(.64,.0),(.72,.03),(1.2,.035)],tbow=.03,tpow=6,rrc=.10,
        deck=[(-2.52,1.17),(-.5,1.17),(1.0,1.17),(1.35,1.14),(1.7,1.10),(2.1,1.03),(2.35,.95),(2.52,.86)],dcrown=.02,dcrown4=.02,rdeck=.05,ghw=[(-.8,.85),(0,.862),(.6,.858),(1.2,.825),(1.4,.80)],screen=[(1.04,1.52),(1.15,1.33),(1.4,.97),(1.6,.65),(1.75,.40)],wbow=.13,wn=.58,back=[(1.0,-.645),(1.4,-.62),(1.75,-.54)],bbow=.02,bn=.97,
        roof=[(-.8,1.725),(-.2,1.752),(.2,1.75),(.6,1.70),(1.1,1.60)],sill=[(-2.52,.50),(-2,.38),(-1,.32),(1,.32),(2,.34),(2.52,.40)],mods=[lambda v,x,y,z:smax(v,-bx(x,y,z),.02)],smods=[lambda y,z:-.012*np.exp(-((y-.86-.01*z)/.06)**2)*bump(z,-1.0,1.0,.25),cup(-.18,.97)],arms=(.35,),zbl=-.3)
    def extra(B,q):
        n=10 if q==0 else 5
        B.tube([(.70,1.16,-.80),(.665,1.50,-.80),(.60,1.72,-.80),(.52,1.79,-.80),(0,1.80,-.80)][:5 if q<3 else 4],.03,2,n=n); 
        if q<2: B.tube([(.665,1.50,-.80),(.71,1.17,-1.35)],.025,2,n=n); B.tube([(-.65,1.36,-.80),(.65,1.36,-.80)],.018,2,n=n,mir=False); [B.box((x,.885,-1.555),(.05,.014,1.62),3,mir=False) for x in np.linspace(-.66,.66,9)]; B.tube([(-.78,.50,-2.60),(-.6,.50,-2.62),(.6,.50,-2.62),(.78,.50,-2.60)],.055,2,n=n,mir=False); [B.box((x,.52,-2.52),(.06,.08,.2),3,mir=False) for x in(-.4,.4)]
    tg=lambda P:np.where(P[:,1]>.55,np.maximum(np.maximum(np.abs(P[:,0])-.70,.69-P[:,1]),P[:,2]+2.448),1.); bed=lambda P:np.maximum(np.abs(P[:,2]+3.68)-3.0,.05-P[:,0])
    S=dict(belt=1.12,side=[[(1.08,1.145,.02),(1.02,1.21,.02),(.57,1.55,.06),(.1,1.625,.2),(-.36,1.615,.05),(-.40,1.17,.04)]],ws=[(0,1.17),(.66,1.18,.05),(.56,1.62,.06),(0,1.655)],bl=[(0,1.24),(.62,1.24,.05),(.54,1.60,.05),(0,1.62)],
        head=[('f',.52,.80,.02),('f',.52,.93,.02),('s',2.02,.95,.03),('s',2.08,.82,.04)],proj=[(('f',.65,.868),.045),(('f',.78,.872),.036)],drl=[[('f',.55,.815),('f',.76,.815),('s',2.12,.85)]],hind=[[('s',2.12,.92),('s',2.08,.925)]],hyaw=30,
        tail=[('s',-2.38,1.10,.02),('s',-2.38,.76,.02),('r',.755,.75,.02),('r',.755,1.10,.02)],tyaw=160,strips=[[('r',.79,1.07),('r',.79,.80)],[('r',.84,1.07),('r',.84,.94)]],tind=[[('r',.84,.90),('r',.84,.84)]],
        open=[([(0,.70),(.42,.70,.03),(.48,.80,.03),(.46,.935,.04),(0,.94)],.05,18,0.),([(0,.42),(.58,.42,.03),(.64,.48,.03),(.58,.56,.05),(0,.565)],.06,18,1.)],bars=[(.82,.455,.05,.0,2)],pods=[([(.70,.47,.03),(.83,.49,.03),(.82,.60,.03),(.68,.58,.03)],.05,3)],fogs=[((.755,.54),.032)],lip=.42,sill=.40,cowl=(1.35,1.09),bony=.8,bonnet=[(1.375,0),(1.18,.77,.03),(1.9,.74,.3),(2.2,.60,.10),(2.31,0)],bump=[(1.74,.70)],gaps=[tg,bed],
        doors=[[(1.04,.42,.05),(1.10,.80,.1),(1.13,1.1,.1),(1.05,1.2,.05),(.58,1.61,.08),(.1,1.67,.1),(-.43,1.665,.05),(-.45,.42,.05)]],last=[Reg('bedin',lambda P:np.maximum(bx(*P.T)-.03,P[:,1]-1.150),code=3,q=3)],cabin=(-.55,1.18,.40),dash=(1.12,1.0),steer=(-.40,1.03,.72),steerk=dict(tilt=.5),seats=[(.40,.64,.23)],mirror=((1.03,1.19,.99),(.10,.10,.07)),mirrork=dict(foot=(.88,1.14,1.05),code=3),handles=[(-.18,.975)],hcode=3,exh=[(-.70,.40,-2.42)],plf=.635,plr=.585,plo=-.10,uy=.32,wip=[((-.55,1.185),12,.56),((.08,1.175),11,.48)],extra=extra,extrah=.05)
    S['plr']=.60; car('pickup',bd,S,wheel(.39,.24,'six',6,rf=.64),1700,[-.40,.58,.30],1.1,42)
def van(name='van',amb=False):
    bd=Body(W=1.88,H=2.14,hw=.94,zf=2.35,zr=-2.35,wz=(1.45,-1.45),wr=.345,ww=.21,Ra=.388,tx=.80,flare=.018,yb=1.10,lean=.085,y0=.20,gbulge=.02,
        plan=[(-2.38,.895),(-2.0,.92),(-1.4,.932),(0,.932),(1.0,.93),(1.5,.92),(2.0,.86),(2.38,.77)],crease=[(-2.38,1.0),(0,.985),(1.2,.97),(1.9,.93),(2.38,.86)],ck=.08,sec=[(-.76,.09),(-.68,.05),(-.58,.022),(-.44,.016),(-.30,.02),(-.16,.018),(-.07,.006),(0,0),(.06,.004),(.2,.008),(.4,.03)],
        nose=[(.2,.14),(.30,.06),(.38,.02),(.5,.0),(.62,.0),(.74,.02),(.84,.06),(.94,.14),(1.04,.28)],nbow=.24,tail=[(.2,.12),(.34,.05),(.44,.0),(.58,.0),(.66,.03),(1.2,.035)],tbow=.05,tpow=5,rrc=.14,
        deck=[(-2.38,1.25),(1.3,1.25),(1.65,1.14),(1.95,1.04),(2.18,.93),(2.38,.80)],rdeck=.10,ghw=[(-2.38,.885),(-1.8,.91),(0,.912),(1.0,.90),(1.5,.865),(1.9,.80)],screen=[(1.0,1.96),(1.15,1.75),(1.5,1.33),(1.85,.94),(2.14,.58)],wbow=.14,wn=.62,back=[(1.0,-2.33),(1.6,-2.30),(2.14,-2.22)],bbow=.04,bn=.98,gr=dict(ws=.10,rail=.16,hd=.22,bk=.10,cp=.14),
        roof=[(-2.35,2.095),(-1,2.13),(0,2.14),(.6,2.11),(1.0,2.03),(1.5,1.85)],rcrown=.03,sill=[(-2.38,.38),(-1.9,.30),(-1,.27),(1,.27),(1.9,.28),(2.38,.32)],smods=[cup(.36,.98)],arms=(.75,),zws=.4)
    K0=lambda P:P[:,2]+2.0; blk=[Reg('rw',lambda P:np.maximum(sdl(loop([(.04,1.30,.04),(.72,1.30,.06),(.68,1.80,.06),(.04,1.80,.04)]),P[:,0],P[:,1]),K0(P)),code=17,depth=.004,q=2)]
    if amb: cr=lambda u,v:np.minimum(np.maximum(np.abs(u)-.24,np.abs(v)-.075),np.maximum(np.abs(u)-.075,np.abs(v)-.24)); blk+=[Reg('sw',SIDE.sd(loop(zy([(-.10,1.42,.05),(-.10,1.78,.05),(-.92,1.78,.05),(-.92,1.42,.05)])),lambda P:.4-P[:,0]),code=17,depth=.004,q=2),Reg('cross',lambda P:np.maximum(cr(P[:,2]+1.55,P[:,1]-1.60),.4-P[:,0]),code=12,q=3),Reg('band',lambda P:np.maximum(np.maximum(np.minimum(np.abs(P[:,1]-.86)-.055,np.abs(P[:,1]-.755)-.018),np.abs(P[:,2]+.1)-2.0),.4-P[:,0]),code=12,panel=True,q=3)]
    def extra(B,q):
        if amb: lightbar(B,q,2.165,.42,1.36); q<3 and lightbar(B,max(q,1),2.13,-2.0,.9)
        elif q<2: B.tube(rail(bd,.62,[.3,.2,-.4,-1.1,-1.8,-1.9],.05),.013,3,n=6)
        if q<2: p=cast(bd.f,[(3,1.0,z) for z in(-1.08,-1.6,-2.1)],(-1,0,0)); B.tube(p+A([.002,0,0]),.012,3,n=6)
    S=dict(belt=1.11,side=[[(1.31,1.135,.02),(1.26,1.22,.02),(.99,1.62,.08),(.90,1.70,.1),(.34,1.72,.06),(.32,1.15,.04)]],ws=[(0,1.16),(.665,1.17,.06),(.60,1.83,.10),(0,1.87)],
        head=[('f',.50,.70,.02),('f',.50,.80,.03),('s',1.84,.95,.03),('s',1.95,.76,.05),('s',2.05,.71,.04)],proj=[(('f',.63,.775),.042),(('f',.755,.80),.034)],drl=[[('f',.53,.722),('f',.74,.735),('s',1.98,.80),('s',1.90,.90)]],hind=[[('s',1.96,.89),('s',1.90,.915)]],
        tail=[('s',-2.24,1.16,.03),('s',-2.24,.74,.03),('r',.785,.74,.03),('r',.785,1.16,.03)],tyaw=155,strips=[[('r',.82,1.12),('r',.82,.78)]],tind=[[('r',.87,1.0),('r',.87,.90)]],
        open=[([(0,.62),(.36,.625,.02),(.42,.70,.03),(.36,.775,.03),(0,.785)],.045,18,0.),([(0,.31),(.54,.315,.03),(.62,.38,.03),(.54,.475,.05),(0,.48)],.06,18,1.)],bars=[(.70,.40,.014,.004,2)],pods=[([(.68,.38,.03),(.80,.40,.03),(.79,.50,.03),(.66,.48,.03)],.05,3)],fogs=[((.735,.44),.03)],plater=[(0,.88),(.30,.88,.03),(.30,1.01,.03),(0,1.01)],refl=(.72,.50),diff=.46,lip=.30,sill=.35,
        cowl=(1.76,1.09),cowlx=.72,bony=.8,bonnet=[(1.78,0),(1.60,.70,.03),(1.95,.66,.2),(2.13,.52,.10),(2.20,0)],gaps=[lambda P:np.where((P[:,2]<-2.1)&(P[:,1]>.5),np.maximum(sdl(loop([(.012,.66),(.775,.66,.05),(.735,2.0,.08),(.012,2.0)]),P[:,0],P[:,1]),-9),1.),lambda P:np.where((P[:,2]<-2.1)&(P[:,1]>.67)&(P[:,1]<1.99),P[:,0]-.012,1.)][:1],
        doors=[[(1.03,.36,.05),(1.05,.68,.1),(1.20,.82,.12),(1.42,1.02,.1),(1.37,1.2,.05),(1.05,1.69,.08),(.90,1.78,.1),(.25,1.80,.05),(.22,.36,.05)],[(.14,.36,.05),(.16,1.86,.05),(-.98,1.86,.05),(-1.0,.84,.05),(-1.02,.36,.05)]],
        cabin=(.10,1.62,.34),dash=(1.12,1.38),steer=(-.42,1.10,1.02),steerk=dict(tilt=.7),seats=[(.42,.78,.48)],mirror=((1.05,1.25,1.34),(.10,.125,.07)),mirrork=dict(foot=(.88,1.13,1.40),code=3),handles=[(.36,.985),(-.86,.985)],hcode=3,exh=[(-.6,.34,-2.28)],plf=.55,plr=.945,uy=.27,wip=[((-.58,1.175),12,.62),((.08,1.165),11,.52)],last=blk,extra=extra,extrah=.10 if amb else .04)
    car(name,bd,S,wheel(.345,.21,'five',6,steel=True),1900,[-.42,.72,.55],1.15 if amb else .85,48 if amb else 36)
def bus():
    global HK; HK=2.2
    bd=Body(W=2.44,H=2.93,hw=1.22,zf=4.70,zr=-4.70,wz=(2.75,-2.70),wr=.48,ww=.28,Ra=.55,tx=1.05,flare=.0,yb=1.25,lean=.035,y0=.28,xin=.24,gbulge=.005,ck=.03,
        plan=[(-4.75,1.18),(-4.3,1.208),(0,1.215),(4.2,1.208),(4.75,1.15)],crease=[(-4.75,1.12),(4.75,1.12)],sec=[(-.80,.05),(-.70,.015),(-.5,.002),(0,0),(.4,.0)],nose=[(.3,.10),(.42,.03),(.55,.0),(1.0,.0),(1.3,.012)],nbow=.13,npow=2.6,tail=[(.3,.08),(.45,.01),(.6,.0),(1.3,.01)],tbow=.03,tpow=6,rfc=.30,rrc=.18,
        deck=[(-4.75,1.42),(4.75,1.42)],dcrown=0,dcrown4=0,ghw=[(-4.75,1.18),(-4.2,1.20),(0,1.205),(4.2,1.195),(4.75,1.15)],screen=[(1.1,4.70),(1.4,4.69),(2.2,4.62),(2.6,4.53),(2.93,4.40)],wbow=.045,wn=.98,back=[(1.1,-4.69),(2.4,-4.67),(2.93,-4.60)],bbow=.01,bn=.98,gr=dict(ws=.26,rail=.24,hd=.26,bk=.20,cp=.16),roof=[(-4.75,2.92),(4.75,2.92)],rcrown=.012,sill=[(-4.75,.46),(-4,.38),(4,.38),(4.75,.40)],arms=(),zws=3.5,ghd=.05,ylim=1.2)
    wn=[[(z+.40,1.42,.05),(z+.40,2.28,.05),(z-.40,2.28,.05),(z-.40,1.42,.05)] for z in np.arange(-4.02,3.2,.90)]+[[(4.28,1.30,.05),(4.24,2.30,.05),(3.50,2.30,.05),(3.50,1.30,.05)]]
    band=[Reg('b1',lambda P:np.maximum(np.maximum(np.abs(P[:,1]-1.10)-.12,np.abs(P[:,2])-4.55),.6-P[:,0]),code=12,panel=True,q=3),Reg('b2',lambda P:np.maximum(np.maximum(P[:,1]-.52,np.abs(P[:,2])-4.8),-1.-P[:,0]),code=12,panel=True,q=2),Reg('dest',Chart(0).sd(mir([(0,2.50),(.80,2.50,.03),(.78,2.72,.04),(0,2.72)]),lambda P:3.5-P[:,2]),code=17,depth=.004,q=2),Reg('rwin',Chart(180).sd(mir([(0,1.55),(.86,1.55,.08),(.84,2.30,.10),(0,2.30)]),lambda P:P[:,2]+3.5),code=17,depth=.004,q=2)]
    def extra(B,q):
        z=np.arange(-4.0,3.0,.80)
        if q<3:
            for k in z: B.box((.72,1.26,k),(.84,.10,.42),7,bev=.02 if q==0 else 0); B.box((.72,1.56,k-.22),(.84,.62,.08),7,rx(-.14),bev=.03 if q==0 else 0)
            if q<2: [B.tube([(.72,1.88,k-.30),(1.10,1.88,k-.30)],.014,2,n=5) for k in z]; [B.tube([(.36,.96,k),(.36,2.80,k)],.014,2,n=6) for k in(-3.,-1.,1.)]; B.tube([(.36,2.62,-4.2),(.36,2.62,3.4)],.014,2,n=6)
        seat(B,q,-.62,1.46,3.48,mir=False)
        B.box((0,2.99,-1.6),(1.6,.18,2.2),0,bev=.06 if q<2 else 0,mir=False)
        if q<3:
            B.tube([(1.12,2.50,4.55),(1.28,2.52,4.80),(1.34,2.30,4.86)],.018,3,n=6); B.box((1.34,2.08,4.86),(.20,.42,.10),3,bev=.03 if q<2 else 0); B.add([(1.26,1.90,4.808),(1.42,1.90,4.808),(1.42,2.26,4.808),(1.26,2.26,4.808)],[[0,2,1],[0,3,2]],27,N=A([[0,0,-1.]]*4))
            B.add([(-.55,2.53,4.60),(.55,2.53,4.60),(.55,2.69,4.565),(-.55,2.69,4.565)],[[0,1,2],[0,2,3]],9,N=A([[0,.2,.98]]*4),uv=[(0,1),(1,1),(1,0),(0,0)],mir=False,g=.0,b=1.)
            B.tube([(-.95,.42,4.73),(-.7,.44,4.78),(.7,.44,4.78),(.95,.42,4.73)],.06,3,n=8 if q<2 else 5,mir=False)
        if q<2: [B.box((x,1.1,-4.70),(.9,.012,.02),3,mir=False) for x in(0,)]; [B.box((0,y,-4.70),(1.0,.02,.02),3,mir=False) for y in(.86,.92,.98,1.04,1.16,1.22)]
    S=dict(belt=1.36,side=wn,ws=[(0,1.42),(1.02,1.42,.12),(.99,2.42,.12),(0,2.44)],tint=(.45,.25,.5),znear=4.0,zfar=-4.3,
        head=[('f',.72,.62,.04),('f',.72,.82,.05),('f',1.08,.84,.06),('f',1.09,.62,.06)],hyaw=12,proj=[(('f',.80,.72),.062),(('f',.95,.72),.055)],drl=[[('f',.74,.645),('f',1.04,.645)]],hind=[[('f',1.05,.70),('f',1.05,.79)]],
        tail=[('r',.86,.70,.03),('r',.86,1.06,.03),('r',1.08,1.06,.03),('r',1.08,.70,.03)],tyaw=172,strips=[[('r',.92,1.02),('r',1.03,1.02)],[('r',.92,.95),('r',1.03,.95)]],tind=[[('r',.92,.80),('r',1.03,.80)]],
        open=[([(0,.66),(.52,.66,.04),(.54,.80,.04),(0,.80)],.04,18,1.)],bars=[(.70,.5,.012,.004,2),(.76,.5,.012,.004,2)],diff=.5,doors=[[(4.36,.46,.04),(4.32,2.40,.06),(3.42,2.40,.06),(3.42,.46,.04)],[(-3.35,.55,.03),(-3.35,.98,.03),(-4.3,.98,.03),(-4.3,.55,.03)],[(1.9,.55,.03),(1.9,.96,.03),(.8,.96,.03),(.8,.55,.03)],[(.7,.55,.03),(.7,.96,.03),(-.6,.96,.03),(-.6,.55,.03)]],
        cabin=(-4.62,4.60,.95),dash=(1.50,4.10),dashk=dict(depth=.3,console=False,hg=.22),steer=(-.62,1.62,3.93),steerk=dict(tilt=1.0,r=.22),plf=.55,plr=.60,exh=[(-.8,.40,-4.66)],uy=.42,wip=[((-.75,1.46),18,.8),((.12,1.46),18,.75)],last=band,extra=extra,extrah=.12,h=.03)
    car('bus',bd,S,wheel(.48,.28,'five',10,rf=.60,steel=True),8200,[-.62,1.40,3.55],.62,26); HK=1.
def truck():
    bd=Body(W=2.2,H=2.32,hw=1.08,zf=3.30,zr=1.42,wz=(2.60,-1.55),wr=.46,ww=.30,Ra=.52,tx=.93,flare=.012,yb=1.26,lean=.07,y0=.42,xin=.24,gbulge=.012,ck=.05,
        plan=[(1.3,1.07),(2.2,1.07),(2.9,1.055),(3.35,.98)],crease=[(1.3,1.16),(3.35,1.14)],sec=[(-.70,.05),(-.60,.018),(-.45,.004),(-.2,.0),(0,0),(.4,.0)],nose=[(.4,.09),(.5,.03),(.62,.0),(.95,.0),(1.1,.012),(1.3,.05)],nbow=.12,npow=2.6,rfc=.24,tail=[(.4,.0),(2.4,.0)],tbow=.0,rrc=.10,deck=[(1.3,1.40),(3.35,1.38)],dcrown=0,dcrown4=0,
        ghw=[(1.3,1.02),(2.3,1.02),(3.0,.99),(3.35,.94)],screen=[(1.1,3.27),(1.4,3.215),(1.9,3.07),(2.15,2.95),(2.32,2.78)],wbow=.07,wn=.95,back=[(1.1,1.43),(2.32,1.50)],bbow=.0,bn=1.,gr=dict(ws=.16,rail=.16,hd=.22,bk=.12,cp=.12),roof=[(1.3,2.27),(2.0,2.32),(2.6,2.30),(3.2,2.2)],rcrown=.02,sill=[(1.3,.52),(3.35,.52)],smods=[],arms=(2.35,),zws=2.2,ylim=1.2)
    bd.L=6.6        # cab and load bed together
    pn=[Reg('p1',lambda P:np.maximum(np.maximum(np.abs(P[:,1]-1.20)-.045,-P[:,2]),-1.-P[:,0]),code=12,panel=True,q=3)]
    def extra(B,q):
        z0,z1=-3.30,1.32; zc=(z0+z1)/2; Lz=z1-z0; b=.012 if q<2 else 0; B.box((0,.95,zc),(2.12,.10,Lz),3,mir=False); B.box((.45,.76,zc+.0),(.10,.26,Lz+.1),3); B.box((0,1.00,zc),(2.02,.02,Lz-.06),28,mir=False,b=2.)
        B.box((1.06,1.50,zc),(.05,1.04,Lz),0,bev=b); B.box((1.075,2.05,zc),(.085,.07,Lz),12,bev=b); B.box((1.075,.99,zc),(.085,.06,Lz),12,bev=b); B.box((0,1.50,z0+.025),(2.08,1.04,.05),0,bev=b,mir=False); B.box((0,1.62,z1-.025),(2.08,1.28,.05),0,bev=b,mir=False); B.box((0,2.28,z1-.025),(2.14,.07,.08),12,mir=False)
        if q<3:
            for z in np.linspace(z0+.05,z1-.05,9 if q<2 else 5): B.box((1.10,1.50,z),(.045,1.0,.07),12,bev=.008 if q==0 else 0)
            if q<2:
                for y in(1.22,1.45,1.70): B.box((1.092,y,zc),(.02,.018,Lz-.1),0)
                for x in np.linspace(-.8,.8,5): B.box((x,1.5,z0-.012),(.06,.98,.03),12,mir=False)
                B.lathe((.80,.70,.95),[(.001,-.36),(.19,-.36),(.20,-.34),(.20,.34),(.19,.36),(.001,.36)],2,n=16 if q==0 else 8,axis=(0,0,1)); [B.box((.80,.70,.95+k),(.42,.42,.03),3) for k in(-.2,.2)]
                for z in(-1.0,): B.box((.80,.66,zc+.9),(.05,.30,1.0),3)
            for zf_ in(-2.18,): B.box((.93,.55,zf_),(.34,.42,.012),3)
            B.box((.72,.72,z0-.02),(.36,.13,.04),3); B.box((.80,.72,z0-.045),(.16,.10,.012),5); B.box((.62,.72,z0-.045),(.12,.10,.012),6); B.tube([(-.95,.55,z0+.05),(.95,.55,z0+.05)],.045,3,n=6,mir=False)
            B.tube([(0,.48,-1.55),(.80,.48,-1.55)],.06,3,n=8); B.lathe((0,.48,-1.55),[(.001,-.13),(.14,-.10),(.16,0),(.14,.10),(.001,.13)],3,n=10,axis=(0,0,1),mir=False)
            for z in(-1.55,2.6): B.tube([(.62,.66,z-.55),(.62,.52,z),(.62,.66,z+.55)],[.035]*3,3,n=4)
            B.tube([(1.02,2.02,2.98),(1.20,2.0,3.08),(1.24,1.86,3.10)],.014,3,n=5); B.box((1.24,1.68,3.10),(.17,.36,.07),3,bev=.025 if q<2 else 0); B.add([(1.17,1.52,3.063),(1.31,1.52,3.063),(1.31,1.84,3.063),(1.17,1.84,3.063)],[[0,2,1],[0,3,2]],27,N=A([[0,0,-1.]]*4)); B.box((0,2.36,2.35),(1.5,.24,.9),12,bev=.08 if q<2 else 0,mir=False); [B.box((x,2.35,2.81),(.16,.06,.03),6,mir=False) for x in(-.5,0,.5)]
            B.tube([(-.98,.50,3.30),(-.7,.52,3.37),(.7,.52,3.37),(.98,.50,3.30)],.075,12,n=10 if q<2 else 5,flat=1.2,mir=False)
    S=dict(belt=1.30,side=[[(3.02,1.36,.03),(2.90,1.98,.08),(1.86,2.0,.06),(1.84,1.34,.04)]],ws=[(0,1.40),(.86,1.40,.10),(.80,2.08,.12),(0,2.10)],znear=2.9,zfar=1.6,head=[('f',.60,.76,.04),('f',.60,.94,.04),('f',.94,.95,.06),('f',.95,.76,.06)],hyaw=14,proj=[(('f',.69,.85),.056),(('f',.83,.85),.046)],drl=[[('f',.62,.785),('f',.90,.785)]],hind=[[('f',.91,.83),('f',.91,.91)]],
        open=[([(0,.77),(.48,.77,.04),(.50,1.06,.04),(0,1.06)],.04,18,1.)],bars=[(.80,.47,.016,.002,2),(.87,.48,.016,.002,2),(.94,.48,.016,.002,2),(1.01,.48,.016,.002,2)],doors=[[(1.70,.62,.04),(2.06,.66,.05),(2.20,1.0,.1),(3.02,1.06,.1),(3.12,1.24,.05),(2.96,2.08,.08),(1.74,2.10,.05)]],
        cabin=(1.52,3.10,.72),dash=(1.38,2.86),dashk=dict(console=False,hg=.18),steer=(-.48,1.36,2.60),steerk=dict(tilt=.85,r=.20),seats=[(.48,.96,2.08)],handles=[(1.86,1.12)],hcode=3,plf=.69,plr=.70,plo=0.,uy=.60,wip=[((-.66,1.43),14,.62),((.08,1.43),14,.56)],last=pn,extra=extra,extrah=.08,h=.022,exh=[])
    car('truck',bd,S,wheel(.46,.30,'five',8,rf=.60,steel=True),4600,[-.48,.90,2.15],.72,29)
def rick():
    """three-wheeled auto rickshaw"""
    import types; bd=types.SimpleNamespace(W=1.34,H=1.75,zf=1.36,zr=-1.36,wz=(.98,-.86),wr=.23,ww=.12,tx=.575,hw=.67); sq=lambda x,p:np.abs(x)**p
    def tub(x,y,z):
        o=rbox((x,y,z),(0,.575,-.82),(.655-.0,.275,.54),.13); i=rbox((x,y,z),(0,.90,-.62),(.60,.34,.60),.08); d=np.hypot(z+.86,y-.235)-.275; return smax(smax(o,-i,.02),-smax(d,.44-np.abs(x),.02),.012)
    def floor(x,y,z): w=.60-.16*np.clip((z-.35)/.6,0,1)**2; return smax(np.abs(x)-w,np.maximum(np.abs(y-.315)-.035,np.maximum(z-.80,-.45-z)),.03)
    def cowlo(x,y,z):
        t=np.clip((y-.36)/.66,0,1); w=.30+.26*sst(0,.75,t); return smax(np.abs(x)-w,np.maximum(z-(1.13+.05*np.sin(t*3.1)-.16*t-.55*(x/ .8)**2),np.maximum(y-1.02,.40-y)),.10)
    cowl=lambda x,y,z:smax(cowlo(x,y,z),-np.maximum(cowlo(x,y,z+.05)+.0,-9),.012)
    def guard(x,y,z): r=np.hypot(z-.98,y-.235); return smax(np.maximum(np.abs(r-.300)-.018,np.abs(x)-.105+.05*np.clip((y-.45)*4,0,1)*0),np.maximum(.30-y+.12*np.clip((z-.98)*2,-1,1),-9),.02)
    def hood(x,y,z):
        o=smax(smax(np.abs(x)-(.625-.05*np.clip((y-.9)/.8,0,1)-.0),np.abs(z+.26)-1.06+.05*np.clip((y-.9)/.8,0,1),.16),y-1.735+.05*(x/.6)**2+.03*((z+.2)/1.)**2,.16); i=smax(smax(np.abs(x)-.595+.05*np.clip((y-.9)/.8,0,1),np.abs(z+.26)-1.03+.05*np.clip((y-.9)/.8,0,1),.16),y-1.705+.05*(x/.6)**2+.03*((z+.2)/1.)**2,.16)
        v=smax(np.maximum(o,-i),.80-y,.01); v=smax(v,-np.maximum(np.maximum(y-1.50,-.58-z),-9),.05); return smax(v,-rbox((x,y,z),(0,1.27,-1.3),(.34,.13,.3),.05),.01)
    tcode=lambda C:np.where(np.hypot(C[:,2]+.86,C[:,1]-.235)<.29,14,np.where((np.abs(C[:,0])<.59)&(C[:,1]>.56)&(C[:,2]>-1.28)|(C[:,1]<.33),3,0))
    N_=lambda q,n:max(12,int(n*[1,.34,.10,.03][q])); hh=lambda q,h:h*[1,1.5,2,2.6][q]
    def build(q):
        B=Buf(); n=10 if q==0 else 5
        B.blob(tub,(-.70,.24,-1.42),(.70,.95,-.2),hh(q,.018),N_(q,4200),0,codef=tcode,mir=False); B.blob(floor,(-.66,.25,-.5),(.66,.38,.85),hh(q,.02),N_(q,500),3,mir=False)
        B.blob(cowl,(-.62,.36,.60),(.62,1.06,1.26),hh(q,.014),N_(q,4200),0,codef=lambda C:np.where(cowlo(C[:,0],C[:,1],C[:,2])<-.02,3,0),mir=False); B.blob(guard,(-.13,.20,.62),(.13,.58,1.36),hh(q,.012),N_(q,1100),0,mir=False)
        B.blob(hood,(-.68,.76,-1.38),(.68,1.78,.86),hh(q,.016),N_(q,5200),15,mir=False)
        # screen: frame tubes, glass, wiper
        yb,yt=1.00,1.58; zb,zt=.985,.76; X=np.linspace(-.50,.50,9 if q==0 else 5); bow=lambda x:-.10*(x/.5)**2; G=[[(x*(1-.06*t),yb+(yt-yb)*t,zb+(zt-zb)*t+bow(x)) for x in X] for t in(0,1.)]; B.grid(G,1,surf='glass',mir=False,g=.22,ang=80)
        if q<3: B.tube([(.505,.98,.888),(.49,1.35,.745),(.475,1.60,.655)],.018,3,n=n); [B.tube(g,.014,3,n=n,mir=False) for g in G]; B.tube([(.52,.95,.86),(.545,.60,.80),(.55,.34,.62)],.016,3,n=n); B.tube([(.575,.86,-.30),(.565,1.52,-.34)],.016,2,n=n); B.tube([(.585,.80,-.32),(.585,.80,.0),(.58,.62,.12)],.015,2,n=n); B.tube([(.545,1.55,.60),(.56,1.60,-.3),(.56,1.60,-1.0)],.013,3,n=n)
        if q<2: B.tube([(.02,1.545,.79),(.10,1.22,.925)],.006,3,n=5,mir=False); B.box((0,1.60,.66),(.96,.08,.10),12,bev=.02,mir=False)
        # seats, bar, meter
        bv=.035 if q<2 else 0; B.box((0,.58,.22),(.46,.12,.36),7,bev=bv,mir=False); B.box((0,.84,.02),(.44,.34,.07),7,rx(-.12),bev=bv,mir=False); B.box((0,.46,.22),(.40,.16,.30),3,mir=False); B.box((0,.62,-.70),(1.08,.13,.46),7,bev=bv,mir=False); B.box((0,.90,-.99),(1.08,.50,.10),7,rx(-.16),bev=bv,mir=False)
        if q<3:
            B.tube([(0,.36,.90),(0,.98,.70)],.026,3,n=n,mir=False); B.tube([(-.32,1.00,.60),(-.18,1.03,.68),(.18,1.03,.68),(.32,1.00,.60)],.013,3,n=n,mir=False)
            for s in(-1,1): B.tube([(s*.31,1.00,.605),(s*.40,.985,.555)],.018,22,n=n,mir=False)
            B.box((.22,1.05,.84),(.16,.12,.08),3,bev=.012 if q<2 else 0,mir=False); B.box((.22,1.055,.797),(.12,.07,.004),23,mir=False,g=.8); B.tube([(-.42,1.10,.86),(-.60,1.16,.88)],.008,3,n=5); mirror(B,max(q,1),(.65,1.17,.88),(.05,.07,.04),code=3,ind=False)
        # lamps
            for s in(-1,1): c=A([s*.24,.80,1.025]); B.lathe(c,[(.06,-.06),(.082,.0),(.086,.05),(.078,.056),(.074,.045)],[0,0,2,2],n=20 if q==0 else 9,mir=False,axis=(0,0,1)); B.lathe(c,[(.074,.045),(.055,.058),(.03,.066),(.0005,.068)],4,n=20 if q==0 else 9,mir=False,axis=(0,0,1),g=1.); B.box((s*.40,.80,.955),(.06,.05,.05),6,ry(s*.5),bev=.012 if q<2 else 0,mir=False); B.box((s*.555,.66,-1.355),(.10,.17,.035),3,bev=.01 if q<2 else 0,mir=False); B.box((s*.555,.695,-1.372),(.08,.075,.02),5,bev=.008 if q<2 else 0,mir=False); B.box((s*.555,.61,-1.372),(.08,.055,.02),6,bev=.008 if q<2 else 0,mir=False)
            plate(B,(0,.50,-1.362),(0,0,-1),w=.36,h=.10); plate(B,(0,.545,1.290),(0,.35,1),w=.30,h=.075)
            B.tube([(-.62,.36,-1.36),(-.4,.35,-1.40),(.4,.35,-1.40),(.62,.36,-1.36)],.024,3,n=n,mir=False); [B.box((0,.58+k,-1.362),(.62,.016,.012),3,mir=False) for k in((.05,.09,.13,.17) if q<2 else ())]
            B.tube([(0,.235,-.86),(.5,.235,-.86)],.03,3,n=n); B.box((0,.32,-.95),(.5,.18,.5),14,mir=False); B.tube([(.075,.235,.98),(.075,.50,.92)],.02,3,n=n)
        return B
    finish('rick',bd,build,wheel(.23,.12,'five',6,rf=.56,steel=True),460,[0.,.62,.30],.62,21,ww=.12,three=True)
CARS=dict(hatch=hatch,sedan=sedan,taxi=lambda:sedan('taxi',taxi=True),police=lambda:sedan('police',police=True),coupe=coupe,suv=suv,pickup=pickup,rick=rick,bus=bus,van=van,ambulance=lambda:van('ambulance',True),truck=truck)
def main():
    """each vehicle is cached on its own, so single ones can be rebuilt; the game file is the merge of all"""
    import tempfile; cd=os.environ.get('CAR_CACHE') or os.path.join(tempfile.gettempdir(),'carcache'); os.makedirs(cd,exist_ok=True)
    for n in ([] if '--merge' in ARG else ONLY or CARS): ALL.clear(); CARS[n](); mb.write(cd+'/%s.bin'%n,ALL); json.dump(META[n],open(cd+'/%s.json'%n,'w'))
    out=os.environ.get('CAR_OUT') or OUT; got=[n for n in CARS if os.path.exists(cd+'/%s.bin'%n)]; raw=[open(cd+'/%s.bin'%n,'rb').read() for n in got]
    with open(out+'/vehicles.bin','wb') as f: f.write(struct.pack('<I',sum(struct.unpack('<I',r[:4])[0] for r in raw))); [f.write(r[4:]) for r in raw]
    json.dump({n:json.load(open(cd+'/%s.json'%n)) for n in got},open(out+'/vehicles.json','w'))
main()

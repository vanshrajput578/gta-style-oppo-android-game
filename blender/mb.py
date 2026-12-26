"""Mesh builder shared by the city and prop scripts. Game axes: x east, y up, z south."""
import numpy as np, math, struct
L=dict(asphalt=0,paving=1,plaster=2,brick=3,concrete=4,roof=5,corr=6,sand=7,grass=8,rock=9,dirt=10,wood=11,tiles=12,mosaic=13,metal=14,bark=15,glow=16,glass=17,leaf=18)
class Mesh:
    def __init__(s): s.p=[];s.n=[];s.uv=[];s.c=[];s.k=[];s.i=[];s.nv=0
    def add(s,P,N,UV,C,K,I):
        P=np.asarray(P,np.float32).reshape(-1,3); m=len(P); s.p.append(P); s.n.append(np.broadcast_to(np.asarray(N,np.float32),(m,3))); s.uv.append(np.asarray(UV,np.float32).reshape(-1,2))
        c=np.asarray(C,np.float32); c=np.append(c,1.0) if c.ndim==1 and len(c)==3 else c; s.c.append(np.broadcast_to(c,(m,4))); s.k.append(np.broadcast_to(np.asarray(K,np.float32),(m,2))); s.i.append(np.asarray(I,np.uint32).ravel()+s.nv); s.nv+=m
    def quad(s,a,b,c,d,uv,col,layer,seed=0):
        """a,b,c,d counter-clockwise seen from outside"""
        a,b,c,d=[np.asarray(v,float) for v in(a,b,c,d)]; n=np.cross(b-a,d-a); l=np.linalg.norm(n)
        if l<1e-9: n=np.cross(c-b,a-b); l=np.linalg.norm(n)+1e-9
        s.add([a,b,c,d],n/l,uv,col,(layer,seed),[0,2,1,0,3,2])
    def rect(s,o,u,v,col,layer,scale=1.0,seed=0,uv0=(0,0)):
        o,u,v=[np.asarray(q,float) for q in(o,u,v)]; lu,lv=np.linalg.norm(u)*scale,np.linalg.norm(v)*scale; a,b=uv0
        s.quad(o,o+u,o+u+v,o+v,[(a,b),(a+lu,b),(a+lu,b+lv),(a,b+lv)],col,layer,seed)
    def box(s,c,size,yaw=0,col=(1,1,1),layer=14,seed=0,bottom=False,pitch=0,roll=0):
        c=np.asarray(c,float); w,h,d=[q/2 for q in size]; R=rot(yaw,pitch,roll); X,Y,Z=R[:,0],R[:,1],R[:,2]
        f=[(Z,X,Y,w,h,d),(-Z,-X,Y,w,h,d),(X,-Z,Y,d,h,w),(-X,Z,Y,d,h,w),(Y,X,-Z,w,d,h)]
        if bottom: f.append((-Y,X,Z,w,d,h))
        for n,u,v,a,b,e in f: s.rect(c+n*e-u*a-v*b,u*2*a,v*2*b,col,layer,1.0,seed)
    def cyl(s,a,b,r0,r1=None,n=8,col=(1,1,1),layer=14,cap=True,seed=0):
        a,b=np.asarray(a,float),np.asarray(b,float); r1=r0 if r1 is None else r1; ax=b-a; h=np.linalg.norm(ax); ax=ax/h
        t=np.cross(ax,(0,0,1.) if abs(ax[2])<.9 else (1.,0,0)); t/=np.linalg.norm(t); q=np.cross(ax,t); th=np.linspace(0,2*np.pi,n+1); d=np.cos(th)[:,None]*t+np.sin(th)[:,None]*q
        P=np.concatenate([a+d*r0,b+d*r1]); N=np.concatenate([d+ax*(r0-r1)/h]*2); N/=np.linalg.norm(N,axis=1)[:,None]; u=th*max(r0,r1); I=[]
        for i in range(n): I+=[i,n+1+i+1,i+1,i,n+1+i,n+1+i+1] 
        s.add(P,N,np.concatenate([np.stack([u,0*u],1),np.stack([u,0*u+h],1)]),col,(layer,seed),I if np.dot(np.cross(t,q),ax)<0 else np.array(I).reshape(-1,3)[:,::-1])
        if cap and r1>.001:
            P=np.concatenate([[b],b+d*r1]); I=[(0,i+1,i+2) for i in range(n)]; I=np.array(I); s.add(P,ax,np.stack([(P-b)@t,(P-b)@q],1),col,(layer,seed),I if np.dot(np.cross(t,q),ax)<0 else I[:,::-1])
    def lathe(s,c,prof,n=16,col=(1,1,1),layer=14,smooth=True,cols=None):
        c=np.asarray(c,float); th=np.linspace(0,2*np.pi,n+1); 
        for k in range(len(prof)-1):
            (r0,y0),(r1,y1)=prof[k],prof[k+1]; s.cyl(c+(0,y0,0),c+(0,y1,0) if abs(y1-y0)>1e-4 else c+(0,y0+1e-3,0),r0,r1,n,(cols[k] if cols else col),layer,cap=False)
    def tri(s,P,T,col,layer,n=(0,1,0),uvs=1.0,seed=0):
        P=np.asarray(P,float); s.add(P,n,P[:,[0,2]]*uvs,col,(layer,seed),T)
    def merge(s,o,pos=(0,0,0),yaw=0,scale=1,tint=None):
        P,N,U,C,K,I=o.arrays(); R=rot(yaw).T*1.0; P=(P*scale)@R+np.asarray(pos); N=N@R; C=C.copy()
        if tint is not None: C[:,:3]*=np.asarray(tint)
        s.p.append(P.astype(np.float32)); s.n.append(N.astype(np.float32)); s.uv.append(U); s.c.append(C); s.k.append(K); s.i.append(I+s.nv); s.nv+=len(P)
    def arrays(s):
        P,N,U,C,K,I=(np.concatenate(a).astype(t) for a,t in((s.p,np.float32),(s.n,np.float32),(s.uv,np.float32),(s.c,np.float32),(s.k,np.float32),(s.i,np.uint32)))
        T=I.reshape(-1,3); f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); m=(f*N[T].sum(1)).sum(1)>0; T=T.copy(); T[m]=T[m][:,::-1]  # Godot front faces are clockwise
        return P,N,U,C,K,T.ravel()
def rot(yaw,pitch=0,roll=0):
    c,s=math.cos(yaw),math.sin(yaw); Y=np.array([[c,0,s],[0,1,0],[-s,0,c]]); c,s=math.cos(pitch),math.sin(pitch); X=np.array([[1,0,0],[0,c,-s],[0,s,c]]); c,s=math.cos(roll),math.sin(roll); Z=np.array([[c,-s,0],[s,c,0],[0,0,1]]); return Y@X@Z
def write(path,parts):
    """parts: list of (name, Mesh). Binary: count, then name,nv,ni,pos,nrm,uv,col8,uv2,idx"""
    with open(path,'wb') as f:
        parts=[(n,m) for n,m in parts if m.nv]; f.write(struct.pack('<I',len(parts)))
        for n,m in parts:
            P,N,U,C,K,I=m.arrays(); b=n.encode(); f.write(struct.pack('<I',len(b))+b+struct.pack('<II',len(P),len(I))); f.write(P.tobytes()+N.tobytes()+U.tobytes()+C.tobytes()+K.tobytes()+I.astype(np.int32).tobytes())
def to_blender(name,m,col=True):
    import bpy
    P,N,U,C,K,I=m.arrays(); me=bpy.data.meshes.new(name); Q=np.stack([P[:,0],-P[:,2],P[:,1]],1); T=I.reshape(-1,3)[:,::-1]
    me.vertices.add(len(Q)); me.vertices.foreach_set('co',Q.ravel()); me.loops.add(len(I)); me.loops.foreach_set('vertex_index',T.ravel().astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start',np.arange(0,len(I),3,dtype=np.int32)); me.update(calc_edges=True); me.validate(clean_customdata=False)
    if col:
        a=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',C.ravel())
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o

"""Hair cards grown from the scalp. Everything here is generated; no external data."""
import math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sst=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
nz=lambda v:v/(np.linalg.norm(v)+1e-9)
STYLE=dict( # lengths in metres; fwd/side/lift steer the top, n = roots on top / sides / back
 crop=dict(top=.050,side=.017,back=.020,lift=.017,fwd=.75,sweep=.55,part=.030,rough=.20,n=(680,470,450),w=(.0095,.0065),fringe=1.0),
 messy=dict(top=.062,side=.030,back=.036,lift=.022,fwd=.55,sweep=.35,part=.0,rough=.52,n=(460,330,330),w=(.0130,.0105),fringe=1.0),
 sidepart=dict(top=.066,side=.024,back=.026,lift=.012,fwd=.10,sweep=1.0,part=.034,rough=.14,n=(440,330,300),w=(.0125,.009),fringe=.35),
 buzz=dict(top=.013,side=.008,back=.009,lift=.006,fwd=.6,sweep=.2,part=.0,rough=.25,n=(420,330,300),w=(.0095,.0080),fringe=1.0),
 back=dict(top=.070,side=.034,back=.034,lift=.014,fwd=-.95,sweep=.12,part=.0,rough=.12,n=(420,330,300),w=(.0125,.0095),fringe=.0),
 old=dict(top=.040,side=.026,back=.028,lift=.007,fwd=-.6,sweep=.4,part=.03,rough=.22,n=(230,330,320),w=(.0125,.0095),fringe=.0),
 curly=dict(top=.045,side=.032,back=.034,lift=.030,fwd=.2,sweep=.2,part=.0,rough=1.0,n=(560,420,380),w=(.0140,.0130),fringe=1.0))
def grow(style,co,T,uv,mask,seed,density=1.0,hat_z=None,ear=None):
    """co: posed body verts, T: triangles, uv per corner, mask: scalp image in that UV. Returns arrays of the hair surface."""
    s=STYLE[style]; r=np.random.default_rng(seed); tr=BVHTree.FromPolygons([tuple(v) for v in co],[tuple(int(i) for i in t) for t in T]); a,b,c=(co[T[:,i]] for i in range(3)); fn=np.cross(b-a,c-a); ar=np.linalg.norm(fn,axis=1)/2; n=mask.shape[0]; mu=uv.mean(1); mv=mask[np.clip(((1-mu[:,1])*n).astype(int),0,n-1),np.clip((mu[:,0]*n).astype(int),0,n-1)]; key=np.nonzero(mv>.12)[0]; p=ar[key]/ar[key].sum(); zt=co[T[key]][...,2].max(); vn=np.zeros_like(co); [np.add.at(vn,T[:,i],fn) for i in range(3)]; vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-9
    m=co[T[key]].reshape(-1,3); y0,y1=m[:,1].min(),m[:,1].max(); crown=np.array([.012,y1-.055,zt-.012]); P,N,U,TA,AO,I=[],[],[],[],[],[]; got=[0,0,0]; want=[int(q*density) for q in s['n']]; pts=[[],[],[]]; tries=0; O=0; cz=zt-.10
    while any(g<w for g,w in zip(got,want)) and tries<60000:
        tries+=1; t=key[r.choice(len(key),p=p)] if tries%512==1 else None
        if t is None:
            if not hasattr(grow,'_b') or len(grow._b)==0: grow._b=list(r.choice(len(key),2048,p=p))
            t=key[grow._b.pop()%len(key)]
        q=r.random(2); q=1-q if q.sum()>1 else q; w3=np.array([1-q.sum(),q[0],q[1]]); u=w3@uv[t]; M=mask[min(n-1,int((1-u[1])*n)),min(n-1,int(u[0]*n))]
        if r.random()>M*1.15: continue
        x=w3@co[T[t]]; nn=nz(w3@vn[T[t]]); tp=float(sst(.30,.62,nn[2])); z=0 if tp>.5 else (2 if nn[1]>.35 else 1)
        if hat_z is not None and x[2]>hat_z: continue
        if got[z]>=want[z]: continue
        if ear is not None and ((abs(x[0])>ear[0]-.026 and abs(x[1]-ear[1]-.002)<.022 and x[2]<ear[2]+.034) or (z==1 and x[1]<ear[1]+.018 and x[2]<ear[2]+.016)): continue
        md=(.0028,.0028,.0030)[z]
        if pts[z] and np.min(np.linalg.norm(np.array(pts[z][-900:])-x,axis=1))<md*(1-tries/70000): continue
        pts[z].append(x); got[z]+=1
        # growth direction: whorl on the crown, forward or back on top, down on the sides
        d=x-crown; d[2]=0; rad=nz(d); sg=1.0 if x[0]>-s['part'] else -1.0; top=nz(rad*.5+np.array([-rad[1],rad[0],0])*.45*max(0,1-np.linalg.norm(d)/.05)+np.array([s['sweep']*sg*(.5 if s['part']==0 else 1),-s['fwd'],0])); dn=np.array([0,.30 if z==1 else .05,-1.0]); fl=nz(top*tp+dn*(1-tp)+r.normal(0,s['rough'],3)*(.6+.4*tp)); fl=nz(fl-nn*fl@nn)
        L=(s['top']*tp+(1-tp)*(s['back'] if z==2 else s['side'])); hgt=float(sst(.02,.115,x[2]-cz+.10)); L*=(.45+.55*hgt if tp<.5 else 1)*r.uniform(.72,1.15); edge=float(sst(.25,.8,M)); L*=.45+.55*edge; low=(z==1 and ear is not None)*float(sst(ear[2]+.045,ear[2]+.0,x[2]) if ear is not None else 0)+(z==2)*float(sst(cz+.02,cz-.045,x[2])); L*=1-.55*low
        front=float(sst(y0+.035,y0+.005,x[1]))*tp; L*=1-(1-s['fringe'])*.35*front; lift=(s['lift']*tp+(1-tp)*.0065)*r.uniform(.45,1.1)*(L/(s['top']*tp+(1-tp)*s['side']+1e-6))**.5; W=(s['w'][0]*tp+s['w'][1]*(1-tp))*r.uniform(.8,1.25)*(1-.35*low); seg=4 if tp>.5 and L>.03 else (3 if L>.022 else 2); col=r.integers(0,6) if r.random()<.82 else r.integers(6,8); roll=r.normal(0,.26); nc=max(0,1-np.linalg.norm(x-crown)/.042); fl=nz(fl+r.normal(0,1,3)*.55*nc); fl=nz(fl-nn*fl@nn); pos=x-nn*.0015-fl*L*.38*nc; dr=fl.copy(); sh=r.uniform(.72,1.12); layer=r.random(); fnn=nn
        cu=r.uniform(0,6.28); 
        for k in range(seg+1):
            f=k/seg; W_=W*(1-.35*f*f); sd=nz(np.cross(dr,fnn)); sd=nz(sd*math.cos(roll)+fnn*math.sin(roll)*1.0); nn2=nz(np.cross(sd,dr)); nn2=nn2 if nn2@fnn>0 else -nn2; sm=nz(fnn*.75+nn2*.45)
            for e in(-1,1): P.append(pos+sd*W_*.5*e); N.append(nz(sm+sd*e*.45)); U.append(((col+(.04 if e<0 else .96))/8,1-f*.985-.005)); TA.append(dr); AO.append((sh,min(1,(.34+.66*f)*(.62+.38*layer) if z==0 else (.45+.55*f)*(.7+.3*layer))))
            if k<seg:
                st=L/seg; fnew=nz(fl*.8+dr*.6+r.normal(0,s['rough']*.22,3)+np.array([0,0,-.18*f*tp-.10])); 
                if style=='curly': fnew=nz(fnew+.9*np.array([math.sin(cu+f*7),math.cos(cu+f*7),math.sin(cu*2+f*5)]))
                pos=pos+fnew*st; h=lift*math.sin(math.pi*min(1,f+1/seg)*.62)*1.05+.0012+.0018*layer; loc,nm,_,dist=tr.find_nearest(Vector(pos)); loc=np.array(loc); nm=np.array(nm); fnn=nz(fnn*.4+nm*.6); pos=pos*.25+(loc+nm*h)*.75; o=np.array(P[-1]+P[-2])/2; dr=nz(pos-o)
        for k in range(seg): i=O+k*2; I+=[(i,i+1,i+3),(i,i+3,i+2)]
        O+=2*(seg+1)
    print('  hair cards',got,'tris',len(I)); A=np.array(AO); return dict(P=np.array(P),N=np.array(N),U=np.array(U),T=np.array(TA),sh=A[:,0],ao=A[:,1],I=np.array(I))

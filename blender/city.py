"""Builds Varsha Bay. blender -b -P city.py"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, math, json, random, time
from plan import *
import plan, mb
from mb import Mesh,L,rot
from PIL import Image,ImageDraw,ImageFilter,ImageFont
T0=time.time(); R=random.Random(2026); OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game','assets'); CH=200
os.makedirs(OUT+'/city',exist_ok=True)
CHK={}
def ck(x,z): return (int(math.floor(x/CH)),int(math.floor(z/CH)))
def M(cat,x,z): return CHK.setdefault(ck(x,z),{}).setdefault(cat,Mesh())
def geoms(g): return [q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>.02]
def tris(g):
    for t in shapely.constrained_delaunay_triangles(g).geoms: yield list(t.exterior.coords)[:3]
def flat(g,y,cat,layer,col=(1,1,1),uvs=1.0,chunk=True):
    x0,z0,x1,z1=g.bounds
    for i in range(int(x0//CH),int(x1//CH)+1):
        for j in range(int(z0//CH),int(z1//CH)+1):
            c=g.intersection(box(i*CH,j*CH,(i+1)*CH,(j+1)*CH)); m=None
            for q in geoms(c):
                P=[p for t in tris(q) for p in t]; m=m or CHK.setdefault((i,j),{}).setdefault(cat,Mesh())
                m.tri([(p[0],y,p[1]) for p in P],np.arange(len(P)),col,layer,uvs=uvs)
def ring(poly):
    c=list(poly.exterior.coords)[:-1]; 
    return c if poly.exterior.is_ccw else c[::-1]
INST={}   # name -> [x,y,z,yaw,scale]
def inst(n,x,z,yaw=0,s=1.0,y=None): INST.setdefault(n,[]).append([round(x,2),round(CURB if y is None else y,2),round(z,2),round(yaw,3),round(s,3)])
COL=[]; LIGHTS=[]; GLOW=[]; POI={}; ROOFS=[]
def solid(poly,h,y=0): 
    c=ring(poly.convex_hull.simplify(.3)); COL.append(dict(p=[[round(a,2),round(b,2)] for a,b in c],h=round(h,2),y=y)); 
WAL=[(.88,.78,.58),(.86,.60,.38),(.62,.78,.70),(.86,.62,.56),(.52,.68,.80),(.90,.88,.82),(.80,.50,.34),(.72,.64,.50),(.58,.74,.54),(.90,.66,.28)]
PAL=dict(lantern=[(.95,.72,.42),(.55,.76,.74),(.92,.60,.50),(.95,.86,.62),(.62,.74,.88),(.88,.80,.70),(.85,.55,.60)],palm=[(.88,.76,.60),(.78,.62,.48),(.60,.74,.76),(.88,.66,.54),(.60,.70,.60),(.92,.90,.86),(.80,.52,.42),(.74,.72,.50)],glass=[(.80,.84,.88),(.72,.74,.76),(.90,.90,.90),(.62,.68,.74)],civic=[(.86,.72,.48),(.78,.58,.40),(.90,.84,.70),(.70,.56,.44)],mill=[(.76,.66,.56),(.66,.48,.38),(.82,.76,.66),(.52,.60,.64),(.74,.56,.36)],arc=[(.94,.88,.74),(.94,.72,.52),(.62,.84,.82),(.94,.70,.68),(.80,.86,.62),(.60,.72,.86)],harbour=[(.66,.72,.76),(.74,.60,.50),(.58,.68,.66)],park=[(.9,.88,.8)])
AWN=[(.75,.16,.10),(.10,.42,.40),(.85,.55,.10),(.16,.26,.50),(.30,.45,.16),(.85,.80,.70)]
SIGNN=48; BILLN=8
def signquad(m,o,u,v,i,seed=0,bill=False,flip=False):
    if not bill: c,r=i%4,i//4; a,b,w,h=c/4,r/16,1/4,1/16
    else: c,r=i%4,i//4; a,b,w,h=c/4,.75+r/8,1/4,1/8
    if flip: a,w=a+w,-w # plots run right to left as seen from the street
    e_=.004 if w>0 else -.004; o,u,v=map(np.asarray,(o,u,v)); m.quad(o,o+u,o+u+v,o+v,[(a+e_,b+h-.002),(a+w-e_,b+h-.002),(a+w-e_,b+.002),(a+e_,b+.002)],(1,1,1),0,seed)
def bays(n,main,alts,p):
    r=[main]*n
    for i in range(n):
        if alts and R.random()<p: r[i]=R.choice(alts)
    if n>3 and R.random()<.7: r=r[:(n+1)//2]+r[:n//2][::-1]
    return r
def wallrun(m,a,b,y0,y1,floors,mods,tint,seed):
    """facade cells between ground points a->b"""
    n=len(mods); i=0; a=np.array(a);b=np.array(b)
    while i<n:
        j=i
        while j+1<n and mods[j+1]==mods[i]: j+=1
        p=a+(b-a)*i/n; q=a+(b-a)*(j+1)/n
        m.quad((p[0],y0,p[1]),(q[0],y0,q[1]),(q[0],y1,q[1]),(p[0],y1,p[1]),[(i,0),(j+1,0),(j+1,floors),(i,floors)],tint,mods[i],seed); i=j+1
def building(poly,fl,st,tint,block=None,ground=True,roofcol=None,fh=3.3,arcf=False):
    poly=poly.simplify(1.0); c=poly.centroid; cx,cz=c.x,c.y; F=M('fac',cx,cz); D=M('det',cx,cz); S=M('sign',cx,cz); seed=R.randrange(1,900); g0=4.0 if ground else fh; H=g0+(fl-1)*fh; pts=ring(poly); trim=tuple(min(1,.45+.55*t) for t in tint)
    base=dict(lantern=(R.choice([1,4,0,15,4]),[0,12,1],.25),palm=(R.choice([0,1,6,6]),[12,1,0],.25),glass=(R.choice([2,2,3,6]),[],0),civic=(R.choice([4,7,14,15,3]),[12],.08),mill=(R.choice([11,3,0,14]),[12,0],.2),arc=(R.choice([7,7,6,1]),[1,7],.2),harbour=(5,[5],0),plain=(0,[12],.4))[st]
    if poly.boundary.is_ccw if hasattr(poly.boundary,'is_ccw') else False: pass
    n=len(pts); solid(poly,H+1); ROOFS.append((poly,tint,H))
    for i in range(n):
        # ring is counter-clockwise in (x,z); with z pointing south the outward side is on the right of a->b, so walk it reversed for left-to-right UVs
        b=np.array(pts[i]); a=np.array(pts[(i+1)%n]); d=b-a; ln=np.linalg.norm(d)
        if ln<.8: continue
        u=d/ln; o=np.array([-u[1],u[0]]); mid=(a+b)/2
        if poly.contains(Point(mid+o*.3)): o=-o; a,b=b,a; u=-u
        front=block is None or block.exterior.distance(Point(mid))<SW+4.5; nb=max(1,round(ln/3.6)); 
        up=bays(nb,base[0],base[1],base[2]) if (front or st in('glass','harbour','civic')) else bays(nb,12 if st not in('mill',) else 11,[0],.4)
        shop=ground and front and st in('lantern','arc','palm','mill','glass') and (st!='palm' or R.random()<.45) and ln>5
        if shop: gm=[R.choice([8,8,9,10,8] if st!='glass' else [13,8,13]) for _ in range(nb)]
        elif st=='glass': gm=[13]*nb
        elif st=='civic' and front: gm=[up[0]]*nb; gm[nb//2]=13
        else: gm=[0 if up[0] in(0,1,6,7,12) else up[0]]*nb
        wallrun(F,a,b,0,g0,1,gm,tint,seed); 
        if fl>1: wallrun(F,a,b,g0,H,fl-1,up,tint,seed+i)
        P3=lambda t,y,off=0:np.array([a[0]+u[0]*t+o[0]*off,y,a[1]+u[1]*t+o[1]*off]); U=np.array([u[0],0,u[1]]); O3=np.array([o[0],0,o[1]]); yaw=math.atan2(o[0],o[1]); up3=np.array([0,1.,0])
        # parapet, cornice
        if st not in('glass','harbour'):
            hp=.95; D.rect(P3(0,H),U*ln,up3*hp,trim,L['plaster']); D.rect(P3(ln,H,-.22),-U*ln,up3*hp,trim,L['plaster']); D.rect(P3(0,H+hp),U*ln,-O3*.22,trim,L['concrete'])
            D.box(P3(ln/2,H-.05,.12),(ln+.3,.28,.32),yaw,trim,L['concrete'],bottom=True)
            if ground: D.box(P3(ln/2,g0-.12,.1),(ln+.2,.24,.28),yaw,trim,L['concrete'],bottom=True)
        elif st=='glass':
            D.box(P3(ln/2,H+.6,.05),(ln+.2,1.3,.3),yaw,(.5,.52,.55),L['metal'])
            if R.random()<.5 and fl>8:
                for k in range(0,nb+1,2): D.box(P3(ln*k/nb,(g0+H)/2,.22),(.22,H-g0,.5),yaw,(.62,.64,.66),L['metal'])
            for f in range(5,fl,R.choice([6,8,11])): D.box(P3(ln/2,g0+f*fh,.1),(ln+.2,.5,.25),yaw,(.45,.47,.5),L['metal'])
        w=ln/nb
        for k in range(nb):
            t=(k+.5)*w
            if up[k] in(1,) and st!='plain':
                for f in range(1,fl):
                    if R.random()<.86:
                        y=g0+(f-1)*fh; D.box(P3(t,y-.06,.62),(w*.86,.14,1.25),yaw,trim,L['concrete'],bottom=True)
                        if seed%3: D.box(P3(t,y+.5,1.2),(w*.86,.95,.07),yaw,tint if seed%2 else trim,L['plaster'])
                        else:
                            D.box(P3(t,y+.98,1.2),(w*.86,.06,.06),yaw,(.12,.12,.13),L['metal'])
                            for q in range(7): D.box(P3(t-w*.4+q*w*.133,y+.5,1.2),(.03,.95,.03),yaw,(.12,.12,.13),L['metal'])
                        if R.random()<.35: # laundry
                            for q in range(3): D.rect(P3(t-w*.35+q*.8,y+.15,1.27),U*.6,up3*.75,R.choice(WAL),L['plaster'])
            if front and st in('palm','lantern','mill') and up[k] in(0,6,7) and R.random()<.22:
                f=R.randrange(1,max(2,fl)); D.box(P3(t+.9,g0+(f-1)*fh+.45,.28),(.85,.6,.5),yaw,(.82,.82,.80),L['metal'],bottom=True)
            if shop and gm[k] in(8,9,10):
                if st in('lantern','arc','mill','palm'):
                    s=R.randrange(15,SIGNN); signquad(S,P3(t-w*.44,2.95,.32),U*w*.88,up3*.82,s,seed); D.box(P3(t,3.36,.17),(w*.9,.86,.28),yaw,(.2,.2,.2),L['metal'],bottom=True)
                    if R.random()<.6 and gm[k]!=9:
                        ac=R.choice(AWN)
                        for q in range(6): x0=t-w*.45+q*w*.15; D.quad(P3(x0,2.42,1.55),P3(x0+w*.15,2.42,1.55),P3(x0+w*.15,2.95,.3),P3(x0,2.95,.3),[(0,0),(1,0),(1,1),(0,1)],ac if q%2 else (.9,.88,.82),L['plaster']); D.quad(P3(x0+w*.15,2.40,1.55),P3(x0,2.40,1.55),P3(x0,2.93,.3),P3(x0+w*.15,2.93,.3),[(0,0),(1,0),(1,1),(0,1)],tuple(.5*q2 for q2 in ac),L['plaster'])
                    if R.random()<.16 and fl>2:
                        s2=R.randrange(15,SIGNN); yy=g0+.6; q=P3(t+w*.4,yy,.25); signquad(S,q+O3*.0,up3*3.2*0+O3*1.0*0+np.array([0,0,0])+O3*2.6,up3*.65,s2,seed); signquad(S,q+O3*2.6+U*.12,-O3*2.6,up3*.65,s2,seed); D.box(q+O3*1.3+U*.06+up3*.33,(.1,.72,2.7),yaw,(.15,.15,.15),L['metal'],bottom=True)
                p=P3(t,0,2.2); GLOW.append((p[0],p[2],R.choice([(1,.75,.42),(1,.85,.62),(.7,.9,1)]),.75 if gm[k]!=9 else .15))
    # roof
    rc=roofcol or R.choice([(.62,.60,.57),(.42,.42,.44),(.66,.40,.30),(.30,.42,.40),(.50,.30,.24),(.80,.78,.74),(.36,.40,.46)])
    if st in('house',) or (st=='lantern' and fl<=3 and len(pts)==4 and R.random()<.45) : hip(D,F,poly,H,1.9)
    else:
        for t in tris(poly): D.tri([(p[0],H,p[1]) for p in t],[0,1,2],rc,L['roof'])
        rr=poly.buffer(-2.2)
        if rr.area>20:
            def rp():
                for _ in range(20):
                    x0,z0,x1,z1=rr.bounds; p=Point(R.uniform(x0,x1),R.uniform(z0,z1))
                    if rr.contains(p): return p.x,p.y
                return rr.centroid.x,rr.centroid.y
            yaw=math.atan2(pts[1][0]-pts[0][0],pts[1][1]-pts[0][1])
            if st in('lantern','palm','mill','arc','civic'):
                for _ in range(R.randint(1,3)): x,z=rp(); D.lathe((x,H,z),[(.75,0),(.75,1.2),(.6,1.4),(.2,1.5),(.0,1.5)],10,(.06,.06,.065),L['metal'])
                x,z=rp(); D.box((x,H+1.3,z),(3.4,2.6,3),yaw,tint,L['plaster'])
                if R.random()<.4: x,z=rp(); D.cyl((x,H,z),(x,H+4.5,z),.04,.02,5,(.4,.4,.4)); 
                if R.random()<.3 and front is not None:
                    x,z=rp()
                    for q in range(4): D.box((x+math.sin(yaw)*q*1.1,H+.7,z+math.cos(yaw)*q*1.1),(1.9,.06,1.0),yaw,(.04,.06,.13),L['glass'],pitch=-.35)
            if st=='glass':
                x,z=c.x,c.y; s=math.sqrt(poly.area)*.45; D.box((x,H+1.8,z),(s,3.6,s),yaw,(.55,.57,.6),L['corr'])
                for _ in range(4): x,z=rp(); D.box((x,H+.8,z),(2.2,1.6,1.6),yaw,(.7,.72,.72),L['corr'])
                if fl>18: D.cyl((c.x,H+3.6,c.y),(c.x,H+16,c.y),.25,.05,6,(.7,.2,.15)); LIGHTS.append((c.x,H+16,c.y))
    return H
def hip(D,F,poly,H,rise,ov=.7,layer='tiles',col=(1,1,1)):
    q=poly.minimum_rotated_rectangle.buffer(ov,join_style='mitre'); c=ring(q)[:4]; 
    if math.dist(c[0],c[1])<math.dist(c[1],c[2]): c=c[1:]+c[:1]
    a,b,d,e=[np.array(p) for p in c]; w=math.dist(b,d)/2; u=(b-a)/np.linalg.norm(b-a); m0=(a+e)/2+u*w; m1=(b+d)/2-u*w; V=lambda p,y:(p[0],y,p[1]); y0=H-.15; y1=H+rise+w*.12; cen=q.centroid
    for P in((a,b,m1,m0),(d,e,m0,m1),(b,d,m1),(e,a,m0)):
        A=np.array([V(p,y0 if i<2 else y1) for i,p in enumerate(P)]); n=np.cross(A[1]-A[0],A[2]-A[0]); n/=np.linalg.norm(n); n=n if n[1]>0 else -n; ud=(A[1]-A[0])/np.linalg.norm(A[1]-A[0]); vd=np.cross(n,ud); uv=[(np.dot(p-A[0],ud),abs(np.dot(p-A[0],vd))) for p in A]
        D.add(A,n,uv,col,(L[layer],0),[0,1,2,0,2,3] if len(P)==4 else [0,1,2])
        D.add(A[:2].tolist()+[(A[1]-(0,.25,0)).tolist(),(A[0]-(0,.25,0)).tolist()],(n[0],0,n[2]),[(0,0)]*4,(.5,.42,.36),(L['wood'],0),[0,1,2,0,2,3])
# ------------------------------------------------ reserved plots
RES=[]
def reserve(name,road,t,side,w,d,setback=.4,face=True):
    es=[e for e in EDGES if e['name']==road]; e=min(es,key=lambda e:abs((e['line'].centroid.x if abs(e['pts'][0][0]-e['pts'][-1][0])>abs(e['pts'][0][1]-e['pts'][-1][1]) else e['line'].centroid.y)-t)); p=np.array(e['line'].interpolate(.5,normalized=True).coords[0]); q=np.array(e['line'].interpolate(.52,normalized=True).coords[0]); u=(q-p)/np.linalg.norm(q-p); inn=np.array([-u[1],u[0]])*side
    o=p+inn*(e['hw']+SW+setback); rgt=np.array([inn[1],-inn[0]]); yaw=math.atan2(-inn[0],-inn[1]); poly=Polygon([o-rgt*w/2,o+rgt*w/2,o+rgt*w/2+inn*d,o-rgt*w/2+inn*d]); RES.append(poly.buffer(.6))
    f=dict(o=o,r=rgt,i=inn,yaw=yaw,poly=poly,w=w,d=d,road=p); f['at']=lambda x,y,z,f=f:(f['o'][0]+f['r'][0]*x+f['i'][0]*z,y,f['o'][1]+f['r'][1]*x+f['i'][1]*z); dr=p+inn*(e['hw']-2.0); POI[name]=dict(x=round(float(dr[0]),2),z=round(float(dr[1]),2),yaw=round(yaw,3),dx=round(float(o[0]),2),dz=round(float(o[1]),2)); return f
def sub(f,x0,x1,z0,z1): a=f['at']; return Polygon([(a(x,0,z)[0],a(x,0,z)[2]) for x,z in((x0,z0),(x1,z0),(x1,z1),(x0,z1))])
gar=reserve('garage','Lantern Road',160,1,30,26); mkt=reserve('market','Bazaar Street',-270,-1,74,52); hos=reserve('hospital','Court Street',-125,1,52,34); pol=reserve('police','Court Street',10,1,44,30); led=reserve('ledger','Ledger Street',-90,-1,26,24); mal=reserve('malhar','Glass Avenue',35,1,40,40); bus=reserve('busstation','Mill Road',-225,1,62,34); fu1=reserve('fuel_mill','Mill Road',165,-1,34,24); fu2=reserve('fuel_palm','Fern Avenue',-225,-1,34,24); caf=reserve('cafe','Clocktower Road',330,-1,22,18); flat_=reserve('home','Tamarind Avenue',330,-1,22,20)
def pave(f,layer='paving',col=(.9,.88,.84)): flat(f['poly'],CURB+.015,'ground',L[layer],col)
def canopy(f,x0,x1,z0,z1,y,col,pil=3):
    D=M('det',*f['o']); a=f['at']; c=a((x0+x1)/2,y,(z0+z1)/2); D.box(c,(x1-x0,.55,z1-z0),f['yaw'],col,L['metal'],bottom=True)
    for k in range(pil):
        for z in(z0+1.2,z1-1.2): x=x0+1+(x1-x0-2)*k/(pil-1); p=a(x,0,z); D.cyl(p,(p[0],y,p[2]),.18,None,8,(.8,.8,.8)); solid(Point(p[0],p[2]).buffer(.3,quad_segs=1),y)
def bigsign(f,x,y,z,w,i): a=f['at']; o=np.array(a(x-w/2,y,z)); u=np.array(a(x+w/2,y,z))-o; signquad(M('sign',*f['o']),o,u,(0,w/4.25,0),i,1,flip=True); M('det',*f['o']).box(np.array(a(x,y+w/8.5,z+.12)),(w+.2,w/4.25+.2,.2),f['yaw'],(.15,.15,.15),L['metal'])
# garage: open workshop, office, yard
pave(gar,'concrete',(.62,.6,.58)); D=M('det',*gar['o']); a=gar['at']
for x0,x1,z0,z1 in((-15,-14.5,10,26),(14.5,15,10,26),(-15,15,25.5,26),(-15,-9.6,10,10.5),(9.4,15,10,10.5),(-.3,.3,10,10.5)):
    p=sub(gar,x0,x1,z0,z1); c=p.centroid; D.box((c.x,2.6,c.y),(x1-x0,5.2,z1-z0),gar['yaw'],(.92,.62,.30),L['plaster']); solid(p,5)
D.box(a(0,5.0,10.2),(30,1.4,.7),gar['yaw'],(.16,.34,.36),L['corr'],bottom=True); 
for s in(-1,1):
    A=[a(-15.6,5.2 if s<0 else 5.2,18+s*8.6),a(15.6,5.2,18+s*8.6),a(15.6,7.6,18),a(-15.6,7.6,18)]; A=np.array(A); n=np.cross(A[1]-A[0],A[2]-A[0]); n=n/np.linalg.norm(n); n=n if n[1]>0 else -n; D.add(A,n,[(0,0),(15,0),(15,4),(0,4)],(.75,.8,.8),(L['corr'],0),[0,1,2,0,2,3]); D.add(A-(0,.06,0),-n,[(0,0),(15,0),(15,4),(0,4)],(.35,.36,.36),(L['corr'],0),[0,1,2,0,2,3])
for x in(-6,4,11): D.box(a(x,1.0,24.4),(3.2,2,.7),gar['yaw'],R.choice(AWN),L['metal'])
for k in range(5): 
    for j in range(R.randint(2,4)): p=a(-13+k*.9,.13+j*.24,12); D.cyl(p,(p[0],p[1]+.22,p[2]),.36,None,10,(.05,.05,.05),L['metal'])
D.box(a(5,.05,17),(3,.08,5.5),gar['yaw'],(.25,.25,.27),L['metal']); bigsign(gar,0,4.45,9.7,9,0); POI['garage_in']=dict(zip('xyz',a(-5,0,18)));
# market plaza with clock tower and stalls
pave(mkt,'paving',(1,.86,.70)); c=a=mkt['at']; D=M('det',*mkt['o']); F=M('fac',*mkt['o']); p=mkt['at'](0,0,27); y=mkt['yaw']
D.box((p[0],.5,p[2]),(11,1,11),y,(.8,.7,.55),L['concrete']); solid(Point(p[0],p[2]).buffer(5.5,quad_segs=2),30)
sq=lambda s:affinity.rotate(box(p[0]-s,p[2]-s,p[0]+s,p[2]+s),-math.degrees(y),origin=(p[0],p[2]))
for s,y0,y1,md in((3.4,1,7.4,4),(2.9,7.4,13.8,15),(2.5,13.8,20.2,4)):
    c=ring(sq(s)); 
    for i in range(4):
        q,b=np.array(c[i]),np.array(c[(i+1)%4]); m=(q+b)/2; o=m-np.array([p[0],p[2]]); 
        if np.cross(np.append(b-q,0),np.append(o,0))[2]>0: q,b=b,q
        wallrun(F,q,b,y0,y1,2,[md]*2,(.98,.84,.62),7)
    D.box((p[0],y1,p[2]),(2*s+.9,.5,2*s+.9),y,(.8,.68,.5),L['concrete'],bottom=True)
D.box((p[0],22.4,p[2]),(4.6,4.2,4.6),y,(.98,.86,.66),L['plaster'])
for k in range(4): q=y+k*math.pi/2; n=(math.sin(q),0,math.cos(q)); o=np.array(p)+np.array(n)*2.32+(0,22.5,0); D.cyl(o,o+np.array(n)*.1,1.65,None,24,(1,.95,.8),L['glow']); D.cyl(o,o+np.array(n)*.06,1.85,None,24,(.25,.2,.15),L['metal']); r=np.cross((0,1,0),n); D.box(o+np.array(n)*.13+np.array((0,.55,0)),(.13,1.1,.03),q,(.05,.05,.05)); D.box(o+np.array(n)*.13+r*.35,(.75,.12,.03),q,(.05,.05,.05))
D.lathe((p[0],24.5,p[2]),[(3.4,0),(3.1,.5),(2.2,2.2),(1.0,3.6),(.25,4.4),(.12,6.4),(0,6.5)],12,(.20,.42,.38),L['metal']); POI['clocktower']=dict(x=p[0],y=0,z=p[2])
for i in range(9):
    for j,z in enumerate((6,14,40,47)):
        x=-32+i*8
        if abs(x)<9 and j in(1,2): continue
        q=mkt['at'](x+R.uniform(-.6,.6),0,z); inst('stall%d'%R.randrange(3),q[0],q[2],y+(0 if j%2==0 else math.pi)); solid(Point(q[0],q[2]).buffer(1.35,quad_segs=1),2)
# hospital, police, ledger, cafe, home
def civic(f,fl,st,tint,sg,x0,x1,z0,z1,cat=None): building(sub(f,x0,x1,z0,z1),fl,st,tint); bigsign(f,(x0+x1)/2,4.3,z0-.35,min(12,(x1-x0)*.7),sg)
pave(hos); civic(hos,5,'civic',(.93,.95,.95),1,-24,24,9,33); canopy(hos,-6,6,2,9,3.8,(.85,.2,.15),2); D=M('det',*hos['o']); o=np.array(hos['at'](-20,17.6,8.6)); D.box(o,(3.6,1.1,.3),hos['yaw'],(.9,.08,.06),L['glow']); D.box(o,(1.1,3.6,.3),hos['yaw'],(.9,.08,.06),L['glow'])
pave(pol); civic(pol,4,'civic',(.80,.74,.62),2,-20,20,9,29); pave(led); civic(led,7,'civic',(.88,.66,.48),3,-12.6,12.6,1,23.5); pave(caf); civic(caf,2,'arc',(.96,.80,.60),4,-10.5,10.5,1.5,17.5); pave(flat_); civic(flat_,4,'palm',(.80,.88,.84),5,-10.6,10.6,1,19.5)
pave(mal,'paving',(.5,.5,.54)); building(sub(mal,-19,19,3,39),4,'glass',(.42,.46,.52)); building(sub(mal,-14,14,8,34),40,'glass',(.36,.42,.5),ground=False); bigsign(mal,0,15.6,2.6,16,6)
pave(bus,'concrete',(.7,.68,.66)); canopy(bus,-28,28,3,12,5.2,(.85,.52,.12),6); canopy(bus,-28,28,16,25,5.2,(.85,.52,.12),6); building(sub(bus,-30,30,28,33.8),2,'civic',(.9,.8,.6)); bigsign(bus,0,5.6,2.9,12,7)
for f in(fu1,fu2):
    pave(f,'concrete',(.6,.6,.6)); canopy(f,-9,9,4,14,5.0,(.1,.45,.5),2); building(sub(f,-14,14,18,23.5),1,'mill',(.92,.92,.9)); D=M('det',*f['o']); bigsign(f,0,5.35,3.9,9,8)
    for x in(-4.5,4.5): q=f['at'](x,.9,9); D.box(q,(.7,1.7,.5),f['yaw'],(.85,.85,.82)); D.box((q[0],q[1]+.55,q[2]),(.55,.4,.54),f['yaw'],(.1,.45,.5),L['glow']); solid(Point(q[0],q[2]).buffer(.5,quad_segs=1),1.8)
RESU=unary_union(RES)
# ------------------------------------------------ blocks
def split(p,lo,hi):
    r=p.minimum_rotated_rectangle
    if r.geom_type!='Polygon': return []
    c=list(r.exterior.coords); a,b,d=map(np.array,c[:3]); l1,l2=math.dist(a,b),math.dist(b,d)
    if l1<l2: a,b,d=b,d,np.array(c[3]); l1,l2=l2,l1
    if l1<R.uniform(lo,hi): return [p]
    t=R.uniform(.42,.58); m=a+(b-a)*t; v=(d-b)/l2; cut=LineString([m-v*500,m+v*500]); return [q for g in geoms(shapely.ops.split(p,cut) if False else unary_union(shapely_split(p,cut))) for q in split(g,lo,hi)] if False else [q for g in shapely_split(p,cut) for q in split(g,lo,hi)]
import shapely.ops
def shapely_split(p,cut): return [g for g in shapely.ops.split(p,cut).geoms if g.area>30]
BLOCKED=[]
for bi,b in enumerate(BL):
    d=district(b.centroid.x,b.centroid.y)
    if d=='harbour': continue
    fr=arcfront(b); 
    # kerb + pavement
    top=b.buffer(-.14); inner=b.buffer(-SW-.2)
    if inner.is_empty: continue
    for g in geoms(b):
        c=list(g.exterior.coords)
        for p,q in zip(c,c[1:]):
            p,q=np.array(p),np.array(q); dd=q-p; ln=np.linalg.norm(dd)
            if ln<.05: continue
            n=np.array([dd[1],-dd[0]])/ln; n=n if not g.contains(Point((p+q)/2+n*.3)) else -n
            for s in range(max(1,int(ln//40))):
                k=max(1,int(ln//40)); A=p+dd*s/k; B=p+dd*(s+1)/k; m=M('ground',*(A+B)/2); P=[(A[0],0,A[1]),(B[0],0,B[1]),(B[0]-n[0]*.16,CURB,B[1]-n[1]*.16),(A[0]-n[0]*.16,CURB,A[1]-n[1]*.16)]; m.add(P,(n[0]*.7,.7,n[1]*.7),[(0,0),(ln/k,0),(ln/k,.2),(0,.2)],(.95,.93,.88),(L['concrete'],0),[0,1,2,0,2,3])
    flat(top.difference(inner),CURB,'ground',L['paving'],dict(lantern=(.95,.82,.70),glass=(.85,.87,.9),park=(.9,.86,.8)).get(d,(.92,.90,.87)))
    if d=='park':
        cx,cz=b.centroid.x,b.centroid.y; lake=affinity.scale(Point(cx+22,cz).buffer(1,quad_segs=12),44,24).intersection(inner.buffer(-12)); path=unary_union([LineString([(inner.bounds[0],cz-30),(cx-40,cz-10),(cx-24,cz+34),(cx+30,cz+38),(cx+78,cz+20),(inner.bounds[2],cz+25)]).buffer(2),LineString([(cx-24,cz+34),(cx-30,cz+70)]).buffer(2),LineString([(cx-40,cz-10),(cx-10,cz-36),(cx+50,cz-37),(cx+78,cz+20)]).buffer(1.8)]).intersection(inner)
        flat(inner.difference(lake).difference(path),CURB-.01,'ground',L['grass'],(1,1,1)); flat(path.difference(lake),CURB,'ground',L['dirt'],(1.35,1.2,1.0)); POI['park']=dict(x=cx-24,y=0,z=cz+34); POI['lake']=dict(x=lake.centroid.x,y=CURB-.35,z=lake.centroid.y,rx=44,rz=24)
        flat(lake,-1.6,'ground',L['sand'],(.55,.6,.5)); c=list(lake.exterior.coords)
        for p,q in zip(c,c[1:]): m=M('det',*p); m.quad((p[0],CURB+.35,p[1]),(q[0],CURB+.35,q[1]),(q[0],-1.6,q[1]),(p[0],-1.6,p[1]),[(0,0),(2,0),(2,1),(0,1)],(.8,.76,.7),L['concrete']); m.box(((p[0]+q[0])/2,CURB+.2,(p[1]+q[1])/2),(math.dist(p,q)+.3,.5,.5),math.atan2(-(q[1]-p[1]),q[0]-p[0]),(.85,.8,.74),L['concrete']); COL.append(dict(p=[[round(v,2) for v in z] for z in (p,q,(q[0]*.998+lake.centroid.x*.002+.01,q[1]*.998+lake.centroid.y*.002+.01))],h=1.3,y=0))
        BLOCKED.append(lake.buffer(3)); BLOCKED.append(path)
        for _ in range(170):
            x,z=R.uniform(*inner.bounds[::2]),R.uniform(*inner.bounds[1::2])
            if inner.buffer(-2).contains(Point(x,z)) and not lake.buffer(3).contains(Point(x,z)) and not path.buffer(1.2).contains(Point(x,z)): inst(R.choice(['raintree','raintree','palm','gulmohar','bush','bush','bush']),x,z,R.uniform(0,6),R.uniform(.8,1.25))
        for i in range(12): q=path.exterior.interpolate(i/12,normalized=True) if path.geom_type=='Polygon' else Point(cx,cz); inst('bench',q.x,q.y,R.uniform(0,6))
        continue
    gl=dict(lantern=('paving',(.82,.72,.62)),palm=('grass',(1,1,1)),glass=('paving',(.8,.82,.86)),civic=('concrete',(.8,.78,.72)),mill=('concrete',(.6,.58,.55)))[d]; flat(inner,CURB-.005,'ground',L[gl[0]],gl[1])
    lo,hi=dict(lantern=(15,22),palm=(24,34),glass=(38,60),civic=(26,40),mill=(24,40))[d]
    if fr: lo,hi=22,34
    for lot in split(inner,lo,hi):
        edge=b.exterior.distance(lot)<SW+1.2; gap=dict(lantern=.12,palm=1.9,glass=2.6,civic=1.6,mill=1.0)[d]; gap=.8 if fr else gap; q=lot.buffer(-gap,join_style='mitre')
        if q.is_empty or q.geom_type!='Polygon': continue
        if q.intersects(RESU):
            q=q.difference(RESU.buffer(.4)); q=max(geoms(q),key=lambda g:g.area,default=None)
            if q is None or q.area<70 or q.area/q.convex_hull.area<.92: continue
        if q.area<45: continue
        if not edge and R.random()<(.75 if d!='glass' else .4):
            for _ in range(int(q.area/90)+1):
                x0,z0,x1,z1=q.bounds; p=Point(R.uniform(x0,x1),R.uniform(z0,z1))
                if q.buffer(-1.5).contains(p): inst(R.choice(['palm','raintree','bush','bush','gulmohar']) if d!='mill' else 'bush',p.x,p.y,R.uniform(0,6),R.uniform(.7,1.05))
            continue
        q2=q.simplify(1.2); q2=q2 if q2.is_valid and q2.geom_type=='Polygon' else q.convex_hull
        if q2.area/q2.convex_hull.area<.9: q2=q2.convex_hull.intersection(lot)
        if fr: building(q2,R.randint(4,8),'arc',R.choice(PAL['arc']),b)
        elif d=='glass':
            f=R.choice([9,12,14,18,22,26,30]); t=R.choice(PAL['glass'])
            if q2.area>500 and f>12: building(q2,R.randint(2,4),'glass',t,b); building(q2.buffer(-3.5,join_style='mitre'),f,'glass',t,ground=False)
            else: building(q2,min(f,14),'glass',t,b)
        else: building(q2,dict(lantern=R.choice([2,3,3,4,4,5]),palm=R.choice([3,4,5,6,7,9]),civic=R.choice([3,4,5,6]),mill=R.choice([2,3,4,5,6]))[d],d,R.choice(PAL[d]),b)
# ------------------------------------------------ roads, paint, street furniture
fr_=ROAD.intersection(FLAT); flat(fr_,0,'ground',L['asphalt'],(1,1,1)); BU=unary_union([b for b in BL if district(b.centroid.x,b.centroid.y)!='harbour'])
flat(prom.difference(BU),CURB,'ground',L['mosaic'],(1,1,1)); W=(.86,.85,.80); Y=(.9,.62,.12)
def ribbon(pts,off,w,col,y=.012,cat='paint',dash=None):
    l=LineString(pts); 
    if dash: seg=[(s,min(l.length,s+dash[0])) for s in np.arange(dash[1]/2,l.length-dash[0]/2,dash[0]+dash[1])]
    else: k=max(1,int(l.length/9)); seg=[(l.length*i/k,l.length*(i+1)/k) for i in range(k)]
    for s0,s1 in seg:
        p,q=np.array(l.interpolate(s0).coords[0]),np.array(l.interpolate(s1).coords[0]); p2,q2=np.array(l.interpolate(s0+.1).coords[0]),np.array(l.interpolate(max(0,s1-.1)).coords[0]); d1,d2=p2-p,q-q2; d1/=np.linalg.norm(d1)+1e-9; d2/=np.linalg.norm(d2)+1e-9; n1,n2=np.array([-d1[1],d1[0]]),np.array([-d2[1],d2[0]]); h=(lambda z:y) if not callable(y) else y
        A,B,C,E=p+n1*(off-w/2),q+n2*(off-w/2),q+n2*(off+w/2),p+n1*(off+w/2); M(cat,*p).add([(v[0],h(v),v[1]) for v in(A,B,C,E)],(0,1,0),[(0,0),(s1-s0,0),(s1-s0,w),(0,w)],col,(L['asphalt'],0),[0,1,2,0,2,3])
deg={}
for e in EDGES: deg.setdefault(e['a'],[]).append(e); deg.setdefault(e['b'],[]).append(e)
SIG=[]
for i,e in enumerate(EDGES):
    ta=max([o['hw'] for o in deg[e['a']] if o is not e],default=0)+5.5; tb=max([o['hw'] for o in deg[e['b']] if o is not e],default=0)+5.5; e['ta'],e['tb']=ta,tb
    if e['cls']=='ghat': continue
    if e['len']<ta+tb+4: continue
    l=e['line']; mid=substring(l,ta,e['len']-tb); P=mid.coords; hw=e['hw']
    if e['cls'] in('avenue','arc'): ribbon(P,-.14,.12,Y); ribbon(P,.14,.12,Y); [ribbon(P,s*hw*.5,.12,W,dash=(3,5)) for s in(-1,1)]
    else: ribbon(P,0,.13,W,dash=(3,4))
    if e['cls']!='dock': [ribbon(P,s*(hw-.3),.10,W) for s in(-1,1)]
    for end,t,k in((e['a'],ta,1),(e['b'],e['len']-tb,-1)):
        if len(deg[end])<3: continue
        p=np.array(l.interpolate(t-k*1.0).coords[0]); q=np.array(l.interpolate(t+k*1.0).coords[0]); u=(q-p)/np.linalg.norm(q-p); n=np.array([-u[1],u[0]])
        for s in np.arange(-hw+.7,hw-.4,1.0): A=p+n*s-u*1.4; B=p+n*(s+.5)-u*1.4; C=p+n*(s+.5)+u*1.4; E=p+n*s+u*1.4; M('paint',*p).add([(v[0],.012,v[1]) for v in(A,B,C,E)],(0,1,0),[(0,0),(1,0),(1,1),(0,1)],W,(L['asphalt'],0),[0,1,2,0,2,3])
        # vehicles keep left: incoming lane towards node 'end' is on its left side
        inc=n*(1 if False else -1)*(-1); c=p+u*2.3; lft=np.array([-u[1],u[0]])*1.0
        side=np.array([u[1],-u[0]]); # heading is -u, left of heading (y up, z south)
        hd=-u; left=np.array([hd[1],-hd[0]]); A=c+left*.25; B=c+left*(hw-.35); v=u*.35; M('paint',*p).add([(A[0],.012,A[1]),(B[0],.012,B[1]),(B[0]+v[0],.012,B[1]+v[1]),(A[0]+v[0],.012,A[1]+v[1])],(0,1,0),[(0,0),(1,0),(1,1),(0,1)],W,(L['asphalt'],0),[0,1,2,0,2,3])
        if len(deg[end])>=4 or e['cls'] in('avenue','arc'): s=c+left*(hw+.7); inst('signal',s[0],s[1],math.atan2(u[0],u[1])); SIG.append([i,0 if k==1 else 1,len(INST['signal'])-1]); solid(Point(*s).buffer(.15,quad_segs=1),4)
    ds=district(*np.array(mid.interpolate(.5,normalized=True).coords[0])); step=27 if e['cls']!='street' else 31; n=int(mid.length//step)
    prev=None
    for k in range(n+1):
        t=(mid.length-n*step)/2+k*step; p=np.array(mid.interpolate(t).coords[0]); q=np.array(mid.interpolate(t+.5 if t+.5<mid.length else t-.5).coords[0]); u=(q-p)/np.linalg.norm(q-p)*(1 if t+.5<mid.length else -1); nn=np.array([-u[1],u[0]])
        for s in((1,-1) if e['cls'] in('avenue','arc') else ((1,) if k%2 else (-1,))):
            o=p+nn*s*(hw+.65); yaw=math.atan2(-nn[0]*s,-nn[1]*s); inst('lamp',o[0],o[1],yaw); h=o-nn*s*2.3; LIGHTS.append((h[0],7.6,h[1])); solid(Point(*o).buffer(.14,quad_segs=1),7)
        if e['cls']=='street' and ds in('lantern','palm','mill'):
            o=p+nn*(hw+1.0)*(-1 if k%2 else 1)*0+nn*(hw+1.05); m=M('det',*o); m.cyl((o[0],0,o[1]),(o[0],8.6,o[1]),.13,.09,6,(.55,.52,.48),L['concrete']); m.box((o[0],8.1,o[1]),(1.8,.1,.1),math.atan2(nn[0],nn[1])+math.pi/2,(.3,.25,.2),L['wood'])
            if k%3==1: m.box((o[0]+nn[0]*.35,6.2,o[1]+nn[1]*.35),(.7,1.0,.6),math.atan2(nn[0],nn[1]),(.5,.55,.52),L['metal'],bottom=True)
            if prev is not None:
                for w_ in(-.8,0,.8):
                    A=np.array([prev[0]+nn[0]*w_,8.15,prev[1]+nn[1]*w_]); B=np.array([o[0]+nn[0]*w_,8.15,o[1]+nn[1]*w_])
                    for z in range(4): f=lambda t:A+(B-A)*t-np.array([0,2.6*t*(1-t),0]); a_,b_=f(z/4),f((z+1)/4); m.quad(a_-(0,.025,0),b_-(0,.025,0),b_+(0,.025,0),a_+(0,.025,0),[(0,0)]*4,(.03,.03,.03),L['metal']); m.quad(b_-(0,.025,0),a_-(0,.025,0),a_+(0,.025,0),b_+(0,.025,0),[(0,0)]*4,(.03,.03,.03),L['metal'])
            prev=o
        for s in(1,-1):
            if e['cls']=='dock': continue
            r=R.random(); o=p+u*step*.5+nn*s*(hw+1.0)
            if k==n or RESU.distance(Point(*o))<3.5: continue
            if r<dict(palm=.75,glass=.6,civic=.5,lantern=.22,mill=.25,park=.7).get(ds,.4): inst(dict(palm=R.choice(['raintree','gulmohar','raintree']),glass='palm',civic=R.choice(['raintree','palm'])).get(ds,R.choice(['raintree','palm'])) if e['cls']!='arc' else 'palm',o[0],o[1],R.uniform(0,6),R.uniform(.72,.98)); solid(Point(*o).buffer(.22,quad_segs=1),4)
            elif r<.86: inst(R.choice(['bin','bench','box','bin','planter']),o[0],o[1],math.atan2(-nn[0]*s,-nn[1]*s))
PARK=[]
for e in EDGES:
    if e['cls']!='street': continue
    l=e['line']
    for s in(1,-1):
        t=e['ta']+7
        while t<e['len']-e['tb']-8:
            if R.random()<.36: p=np.array(l.interpolate(t).coords[0]); q=np.array(l.interpolate(t+.5).coords[0]); u=(q-p)/np.linalg.norm(q-p); left=np.array([u[1],-u[0]]); o=p+left*s*(e['hw']-1.15); h=u*s; PARK.append([round(float(o[0]),2),round(float(o[1]),2),round(math.atan2(h[0],h[1]),3)])
            t+=6.4
# promenade: sea wall, lamps, palms, benches, tetrapods
pe=prom.exterior if prom.geom_type=='Polygon' else max(prom.geoms,key=lambda g:g.area).exterior; al=arcl
for k in range(int(al.length//9)):
    t=k*9+4; p=np.array(al.interpolate(t).coords[0]); q=np.array(al.interpolate(t+.5).coords[0]); u=(q-p)/np.linalg.norm(q-p); n=np.array([-u[1],u[0]]); n=n if not CITY.contains(Point(*(p+n*14))) else -n; e=p+n*24.6
    if not LAND.contains(Point(*(p+n*18))) or DOCKS.buffer(6).contains(Point(*e)) or p[0]>470: continue
    yaw=math.atan2(-n[0],-n[1]); m=M('det',*e)
    if ROAD.distance(Point(*e))>3: m.box((e[0],.42,e[1]),(9.4,.95,.7),yaw,(.92,.88,.80),L['concrete']); solid(affinity.rotate(box(e[0]-4.6,e[1]-.35,e[0]+4.6,e[1]+.35),-math.degrees(yaw)),1); m.box((e[0]+n[0]*.6,-1.3,e[1]+n[1]*.6),(9.4,2.8,.8),yaw,(.6,.58,.54),L['concrete'])
    if k%3==0: o=p+n*12; inst('palm',o[0],o[1],R.uniform(0,6),R.uniform(.9,1.2)); solid(Point(*o).buffer(.22,quad_segs=1),4)
    if k%3==1: o=p+n*22.6; inst('bench',o[0],o[1],yaw+math.pi)
    if k%3==2: o=p+n*20; inst('promlamp',o[0],o[1],yaw); LIGHTS.append((o[0],4.2,o[1]))
    for j in range(5):
        o=e+n*R.uniform(2.2,7)+u*R.uniform(-4.5,4.5); 
        if p[0]<330: inst('tetrapod',o[0],o[1],R.uniform(0,6),R.uniform(.8,1.15),y=float(height(o[0],o[1])[0])+.35)
flat(FLAT.difference(ROAD).difference(BU).difference(prom).difference(DOCKS),-.02,'ground',L['grass'],(1,1,1))
# ------------------------------------------------ harbour
dk=DOCKS.difference(ROAD).difference(CITY.buffer(SW)); flat(dk,0,'ground',L['concrete'],(.62,.60,.57)); q=list(Polygon([(800,-60),(800,330),(556,330),(556,300)]).exterior.coords)
for A,B in(((800,330),(556,330)),((800,-90),(800,330)),((556,330),(556,366))):
    A,B=np.array(A,float),np.array(B,float); k=int(math.dist(A,B)//12)
    for i in range(k): p,r=A+(B-A)*i/k,A+(B-A)*(i+1)/k; m=M('det',*p); n=np.array([(B-A)[1],-(B-A)[0]])/math.dist(A,B); n=-n if DOCKS.contains(Point(*((p+r)/2+n))) else n; c=(p+r)/2; m.box((c[0]+n[0]*.1,-2.4,c[1]+n[1]*.1),(math.dist(p,r)+.05,4.9,.6),math.atan2(n[0],n[1]),(.55,.53,.5),L['concrete']); m.box((p[0]-n[0]*.6,.35,p[1]-n[1]*.6),(.5,.7,.5),0,(.85,.6,.1)); m.cyl((p[0]+n[0]*.45,-1.8,p[1]+n[1]*.45),(p[0]+n[0]*.45,-.2,p[1]+n[1]*.45),.45,None,8,(.05,.05,.05),L['metal'])
CC=[(.62,.16,.10),(.10,.28,.46),(.12,.40,.30),(.80,.46,.10),(.55,.56,.58),(.36,.12,.16),(.72,.68,.60)]
def container(x,y,z,yaw,c):
    m=M('det',x,z); m.box((x,y+1.3,z),(12.0,2.6,2.44),yaw,c,L['corr'])
for i,x in enumerate((640,656,672,696,712,728)):
    for j,z in enumerate(np.arange(4,210,13.4)):
        if R.random()<.14 or 96<z<118: continue
        h=R.choice([1,2,2,3,3,4]); [container(x+R.uniform(-.2,.2),k*2.6,z,math.pi/2,R.choice(CC)) for k in range(h)]; [container(x+3+R.uniform(-.2,.2),k*2.6,z,math.pi/2,R.choice(CC)) for k in range(max(1,h-1))]; solid(box(x-1.3,z-6.05,x+4.3,z+6.05),h*2.6)
def shed(x0,z0,x1,z1,h,tint,sg):
    p=box(x0,z0,x1,z1); c=p.centroid; F=M('fac',c.x,c.y); D=M('det',c.x,c.y); solid(p,h+2); ROOFS.append((p,tint,h))
    for a,b in(((x0,z1),(x1,z1)),((x1,z1),(x1,z0)),((x1,z0),(x0,z0)),((x0,z0),(x0,z1))): n=max(1,round(math.dist(a,b)/5)); wallrun(F,a,b,0,h,1,[9 if (i%4==1) else 5 for i in range(n)],tint,3)
    xm=(x0+x1)/2
    for s,xa in((-1,x0-.6),(1,x1+.6)): n=np.array([s*3.,abs(xm-xa),0]); n/=np.linalg.norm(n); D.add([(xa,h-.1,z0-.6),(xa,h-.1,z1+.6),(xm,h+3,z1+.6),(xm,h+3,z0-.6)],n,[(0,0),((z1-z0)*.5,0),((z1-z0)*.5,5),(0,5)],tint,(L['corr'],0),[0,1,2,0,2,3])
    for z,n in((z1,1),(z0,-1)): D.add([(x0,h,z),(x1,h,z),(xm,h+3,z)],(0,0,n),[(0,0),(10,0),(5,2)],tint,(L['corr'],0),[0,1,2])
for i,(z,t) in enumerate(((-10,(.55,.68,.70)),(38,(.80,.55,.40)),(86,(.62,.66,.60)),(134,(.55,.60,.72)),(182,(.78,.72,.58)))): shed(530,z,590,z+36,8.5,t,9+i); D=M('sign',560,z); signquad(D,(545,6.0,z+36.15),(17,0,0),(0,4,0),9 if i==2 else 10+i,3)
POI['dock9']=dict(x=600,y=0,z=104,dx=597,dz=104); POI['dock_yard']=dict(x=684,y=0,z=106)
def crane(x,z):
    m=M('det',x,z); c=(.80,.34,.10)
    for dx in(-9,9):
        for dz in(-7,7): m.box((x+dx,17,z+dz),(1.1,34,1.1),0,c,L['metal']); solid(box(x+dx-.7,z+dz-.7,x+dx+.7,z+dz+.7),30)
        m.box((x+dx,12,z),(1,1.2,14),0,c); m.box((x+dx,33,z),(1,1.4,14),0,c)
    for dz in(-3,3): m.box((x,35,z+dz+0),(20,1.6,.9),0,c); m.box((x+30,36,z+dz),(76,1.5,.8),0,c,bottom=True)
    m.cyl((x-9,34,z),(x-2,52,z),.4,None,6,c); m.cyl((x-2,52,z),(x+60,37,z),.12,None,4,(.2,.2,.2)); m.cyl((x-2,52,z),(x+28,37,z),.12,None,4,(.2,.2,.2)); m.box((x+24,33.4,z),(4,3,4),0,(.85,.85,.82)); m.box((x-12,37.5,z),(9,4,6),0,(.85,.82,.75),L['corr']); LIGHTS.append((x+8,12,z))
crane(782,60); crane(782,170)
def hull(m,x,z,ln,w,h,yaw,c1,c2,y=-4.0):
    n=14; Rm=rot(yaw); prev=None
    for i in range(n+1):
        t=i/n; s=ln*(t-.5); ww=w/2*min(1,(1-t)*4.5+.02 if t>.72 else 1)*(1 if t>.06 else .86); sh=h+(1.6*max(0,(t-.75)/.25)**2)
        row=[np.array((-ww*.7,0,s*.97)),np.array((-ww,h*.45,s)),np.array((-ww,sh,s*1.02)),np.array((ww,sh,s*1.02)),np.array((ww,h*.45,s)),np.array((ww*.7,0,s*.97))]; row=[Rm@p+np.array((x,y,z)) for p in row]
        if prev:
            for k in range(5): m.quad(prev[k+1],row[k+1],row[k],prev[k],[(0,0),(ln/n/3,0),(ln/n/3,1),(0,1)],(.5,.45,.4) if k==2 else (c1 if k in(1,3) else c2),L['wood'] if k==2 else L['metal'])
        else: m.quad(row[0],row[5],row[3],row[2],[(0,0),(1,0),(1,1),(0,1)],c1,L['metal'])
        prev=row
s=M('det',826,120); hull(s,824,110,150,23,14,0,(.10,.16,.26),(.45,.12,.08))
for zz in(48,62): s.box((824,14,zz),(18,10+(zz<55)*6,10),0,(.88,.86,.80),L['metal'])
s.box((824,24,50),(24,3.2,6),0,(.88,.86,.8)); s.cyl((824,20,44),(824,32,44),2,1.8,10,(.75,.3,.1))
for z in range(5): [s.box((824-7.4+x*2.5+1.2,11+k*2.6,86+z*13),(2.44,2.6,12),0,R.choice(CC),L['corr']) for x in range(6) for k in range(R.choice([2,3,4]))]
# ------------------------------------------------ lighthouse, tide gate, hill houses, viewpoint
hx,hz=-806,62; hy=float(height(hx,hz)[0]); m=M('det',hx,hz); W1,R1=(.95,.94,.90),(.72,.14,.10); pr=[(4.2,0),(3.9,4),(3.55,8),(3.2,12),(2.9,16),(2.6,20),(2.35,24)]; m.lathe((hx,hy-1,hz),pr,20,cols=[R1 if k%2 else W1 for k in range(6)],layer=L['plaster']); m.cyl((hx,hy+23,hz),(hx,hy+23.4,hz),3.6,None,20,(.3,.3,.3)); m.lathe((hx,hy+23.4,hz),[(1.7,0),(1.7,3)],10,(.7,.85,.9),L['glass']); m.lathe((hx,hy+26.4,hz),[(2.3,0),(1.6,1),(.3,2),(.08,3.4),(0,3.4)],14,R1,L['metal']); m.cyl((hx,hy+24,hz),(hx,hy+25.8,hz),.6,None,10,(1,.95,.8),L['glow']); solid(Point(hx,hz).buffer(4.2,quad_segs=2),30,hy-2); POI['lighthouse']=dict(x=-778,y=float(height(-778,64)[0]),z=64); POI['lamp']=dict(x=hx,y=hy+25,z=hz)
hs=box(-822,34,-808,46); yy=float(height(-815,40)[0])
gx,gz=-592,238; gy=0; al_=arcl.project(Point(gx,gz)); p=np.array(al.interpolate(al_).coords[0]); q=np.array(al.interpolate(al_+1).coords[0]); u=q-p; n=np.array([-u[1],u[0]]); n=n if not CITY.contains(Point(*(p+n*14))) else -n; g=p+n*31; yaw=math.atan2(n[0],n[1]); m=M('det',*g)
for s in(-13,-4.4,4.4,13): o=g+u*s; m.box((o[0],2.5,o[1]),(2.4,13,8),yaw,(.62,.60,.55),L['concrete'])
m.box((g[0],9.6,g[1]),(31,1.6,8.6),yaw,(.55,.53,.5),L['concrete'],bottom=True); m.box((g[0],12.6,g[1]),(24,4.6,6),yaw,(.55,.24,.16),L['brick']); 
for s in(-8.7,0,8.7): o=g+u*s; INST.setdefault('_gate',[]).append([float(o[0]),0,float(o[1]),yaw,1]); 
c=affinity.rotate(box(g[0]-15,g[1]-4,g[0]+15,g[1]+4),-math.degrees(yaw)); solid(c,16); POI['tidegate']=dict(x=float(p[0]+n[0]*18),y=0,z=float(p[1]+n[1]*18),yaw=yaw); POI['tidegate_road']=dict(x=float(p[0]+n[0]*4),y=0,z=float(p[1]+n[1]*4))
hip(M('det',*g),None,affinity.rotate(box(g[0]-12,g[1]-3,g[0]+12,g[1]+3),-math.degrees(yaw)),14.9,1.6)
gr=[e for e in EDGES if e['name']=='Ghat Road'][0]; HB=[]
for k in range(16):
    t=.05+.9*k/15; p=np.array(gr['line'].interpolate(t,normalized=True).coords[0]); q=np.array(gr['line'].interpolate(t+.003,normalized=True).coords[0]); u=(q-p)/np.linalg.norm(q-p); s=1 if k%2 else -1; o=p+np.array([-u[1],u[0]])*s*17; y=float(height(o[0],o[1])[0])
    if k==8: POI['viewpoint']=dict(x=float(p[0]),y=float(height(p[0],p[1])[0]),z=float(p[1])); continue
    yaw=math.atan2(-u[1],u[0]); poly=affinity.rotate(box(o[0]-6,o[1]-4.6,o[0]+6,o[1]+4.6),-math.degrees(yaw),origin=tuple(o)); hb=min(float(height(a,b)[0]) for a,b in ring(poly)); 
    F=M('fac',*o); D=M('det',*o); t_=R.choice(WAL); c=ring(poly)
    for i in range(4):
        b_,a_=np.array(c[i]),np.array(c[(i+1)%4]); mi=(a_+b_)/2; uu=b_-a_; oo=np.array([-uu[1],uu[0]]); 
        if poly.contains(Point(*(mi+oo*.02))): a_,b_=b_,a_
        wallrun(F,a_,b_,y+.4,y+3.8,1,[R.choice([1,7,0]) for _ in range(3 if math.dist(a_,b_)>10 else 2)],t_,k*7+1)
    D.box((o[0],y-1.2,o[1]),(12.3,3.3,9.5),yaw,(.55,.5,.45),L['rock']); hip(D,F,poly,y+3.8,2.0); solid(poly,8,y-2); GLOW.append((o[0]-s*0,o[1],(1,.8,.5),.5))
# ------------------------------------------------ ghat strips + terrain
for e in EDGES:
    if e['cls']!='ghat': continue
    l=e['line']; n=int(e['len']/5); Hc=lambda v:float(height(v[0],v[1])[0])+.09; prev=None
    for i in range(n+1):
        p=np.array(l.interpolate(i/n,normalized=True).coords[0]); a=np.array(l.interpolate(max(0,i/n-.002),normalized=True).coords[0]); b=np.array(l.interpolate(min(1,i/n+.002),normalized=True).coords[0]); u=(b-a)/np.linalg.norm(b-a); nn=np.array([-u[1],u[0]]); y=Hc(p) if FLAT.distance(Point(*p))>1 else .01; row=[p+nn*s for s in(-e['hw']-.8,-e['hw'],e['hw'],e['hw']+.8)]; ys=[y-.5,y,y,y-.5]
        if prev:
            for k in range(3): m=M('ground',*p); A,B,C,E=(prev[0][k],prev[1][k]),(prev[0][k+1],prev[1][k+1]),(row[k+1],ys[k+1]),(row[k],ys[k]); m.add([(v[0][0],v[1],v[0][1]) for v in(A,B,C,E)],(0,1,0),[(0,0),(3,0),(3,2),(0,2)],(1,1,1) if k==1 else (.9,.8,.65),(L['asphalt'] if k==1 else L['dirt'],0),[0,1,2,0,2,3])
            if i%1==0 and not FLAT.buffer(10).contains(Point(*p)):
                m=M('det',*p)
                for s in(-1,1):
                    v=p+nn*s*(e['hw']+.7); w=np.array(prev[2])+prev[3]*s*(e['hw']+.7); yw=math.atan2(-(v-w)[1],(v-w)[0]); mm=(v+w)/2
                    if i%2==0: m.box((mm[0],(y+prev[4])/2+.55,mm[1]),(math.dist(v,w)*2+.1,.32,.08),yw,(.85,.85,.82),L['metal']); m.box((mm[0],(y+prev[4])/2+.2,mm[1]),(.14,.8,.14),yw,(.4,.4,.4)); COL.append(dict(p=[[round(float(q[0]),2),round(float(q[1]),2)] for q in ring(affinity.rotate(box(mm[0]-5,mm[1]-.12,mm[0]+5,mm[1]+.12),-math.degrees(yw)))],h=1.0,y=round((y+prev[4])/2-.2,2)))
        prev=(row,ys,p,nn,y)
    if not FLAT.contains(Point(*l.interpolate(.5,normalized=True).coords[0])): ribbon([l.interpolate(i/n,normalized=True).coords[0] for i in range(2,n-1)],0,.13,Y,y=lambda v:Hc(v)+.015,dash=(3,4))
G=10; X0,X1,Z0,Z1=-1100,1100,-1000,760; xs=np.arange(X0,X1+1,G); zs=np.arange(Z0,Z1+1,G); gx_,gz_=np.meshgrid(xs,zs); HG=height(gx_.ravel(),gz_.ravel()).reshape(gx_.shape); Pc=shapely.points(gx_.ravel(),gz_.ravel()); DC=shapely.distance(Pc,coastline).reshape(gx_.shape); IN=shapely.contains(LAND,Pc).reshape(gx_.shape); FL=FLAT.buffer(-.05); shapely.prepare(FL)
gyy,gxx=np.gradient(HG,G); SL=np.hypot(gxx,gyy); NR=np.stack([-gxx,np.ones_like(gxx),-gyy],-1); NR/=np.linalg.norm(NR,axis=-1)[...,None]
def wts(h,s,dc,inl,x,z):
    nn=plan.noise(x*3,z*3); sand=np.where(inl,smooth(30,12,dc+6*nn)*smooth(5,1.5,h),1.0); rock=smooth(.62,1.0,s+.12*nn)*np.where(inl,1,.5); dirt=smooth(.55,1.1,nn)*.45; g=np.clip(1-sand-rock-dirt,0,1); W=np.stack([g,sand,rock,dirt],-1); return W/W.sum(-1,keepdims=True)
WG=wts(HG,SL,DC,IN,gx_,gz_)
cells=[(i,j) for j in range(len(zs)-1) for i in range(len(xs)-1)]; B=shapely.box([xs[i] for i,j in cells],[zs[j] for i,j in cells],[xs[i]+G for i,j in cells],[zs[j]+G for i,j in cells]); inter=shapely.intersects(B,FL); cont=shapely.contains(FL,B)
byc={}
for (i,j),a,b in zip(cells,inter,cont):
    if b: continue
    if not a: byc.setdefault(ck(xs[i]+1,zs[j]+1),[]).append((i,j)); continue
    r=box(xs[i],zs[j],xs[i]+G,zs[j]+G).difference(FL); m=M('terr',xs[i]+1,zs[j]+1)
    for g in geoms(r):
        P=np.array([p for t in tris(g) for p in t]); h=height(P[:,0],P[:,1]); h=np.where(shapely.distance(shapely.points(P[:,0],P[:,1]),FL)<.02,np.where((P[:,0]>520)|False,np.minimum(h,-.02),-.02),h); inl=shapely.contains(LAND,shapely.points(P[:,0],P[:,1])); m.add(np.stack([P[:,0],h,P[:,1]],1),(0,1,0),P,wts(h,np.zeros(len(P)),shapely.distance(shapely.points(P[:,0],P[:,1]),coastline),inl,P[:,0],P[:,1]),(0,0),np.arange(len(P)))
for c,lst in byc.items():
    m=CHK.setdefault(c,{}).setdefault('terr',Mesh()); idx={}; P=[];I=[]
    for i,j in lst:
        q=[idx.setdefault(v,len(idx)) for v in((i,j),(i+1,j),(i+1,j+1),(i,j+1))]; I+=[q[0],q[1],q[2],q[0],q[2],q[3]] if (i+j)%2 else [q[0],q[1],q[3],q[1],q[2],q[3]]
    k=np.array(list(idx.keys())); a,b=k[:,1],k[:,0]; m.add(np.stack([gx_[a,b],HG[a,b],gz_[a,b]],1),NR[a,b],np.stack([gx_[a,b],gz_[a,b]],1),WG[a,b],(0,0),I)
# scatter plants and rocks on natural land
rs=np.random.default_rng(3); n=5200; x=rs.uniform(X0+20,X1-20,n); z=rs.uniform(Z0+20,620,n); P=shapely.points(x,z); ok=shapely.contains(LAND,P)&(shapely.distance(P,FLAT)>7)&(shapely.distance(P,coastline)>14)&(shapely.distance(P,ROAD)>7); HH=height(x,z); dn=plan.noise(x*2,z*2); solids=STRtree([Polygon(c['p']).buffer(3) for c in COL])
for a,b,h,k,d_ in zip(x[ok],z[ok],HH[ok],P[ok],dn[ok]):
    if len(solids.query(k,predicate='intersects')): continue
    r=R.random(); 
    if d_>-.1 and r<.62: inst(R.choice(['raintree','raintree','gulmohar','palm','bush']),a,b,R.uniform(0,6),R.uniform(.8,1.5),y=float(h)-.15)
    elif r<.8: inst('bush',a,b,R.uniform(0,6),R.uniform(.8,1.6),y=float(h)-.05)
    elif r<.88: inst('rock',a,b,R.uniform(0,6),R.uniform(.6,2.6),y=float(h)-.2)
for k in range(110):
    t=R.random(); p=np.array(coastline.interpolate(t,normalized=True).coords[0]); 
    if p[1]>-420 and abs(p[0])<900 and not(p[0]>520): a,b=p[0]+R.uniform(-9,9),p[1]+R.uniform(-9,9); inst('rock',a,b,R.uniform(0,6),R.uniform(.8,3.2),y=float(height(a,b)[0])-.3)
for k in range(26): t=R.random(); p=np.array(arcl.interpolate(t,normalized=True).coords[0]); d=p-np.array([0,120]); d/=np.linalg.norm(d); o=p+d*R.uniform(60,150); inst('boat',o[0],o[1],R.uniform(0,6),1,y=-1.6) if not LAND.buffer(6).contains(Point(*o)) else None
for x,z in((610,344),(640,346),(690,345),(730,347)): inst('boat',x,z,1.5,1,y=-1.6)
# billboards
for i,(rd,t,s) in enumerate((('Central Avenue',-400,1),('Central Avenue',140,1),('Harbour Road',-90,-1),('Tamarind Avenue',-350,1),('Glass Avenue',-225,-1),('Palm Terrace',280,1),('Tamarind Avenue',165,1),('Harbour Road',165,1))):
    es=[e for e in EDGES if e['name']==rd]; e=min(es,key=lambda e:abs((e['line'].centroid.x if rd in('Central Avenue','Palm Terrace') else e['line'].centroid.y)-t)); p=np.array(e['line'].interpolate(.33,normalized=True).coords[0]); q=np.array(e['line'].interpolate(.34,normalized=True).coords[0]); u=(q-p)/np.linalg.norm(q-p); nn=np.array([-u[1],u[0]])*s; o=p+nn*(e['hw']+1.6); D=M('det',*o); yaw=math.atan2(u[0],u[1]); D.cyl((o[0],0,o[1]),(o[0],7.6,o[1]),.3,.25,8,(.3,.31,.33)); D.box((o[0]+nn[0]*2.4,9.6,o[1]+nn[1]*2.4),(8.4,4.5,.35),yaw,(.2,.2,.21),L['metal'],bottom=True); solid(Point(*o).buffer(.35,quad_segs=1),8)
    for sg in(1,-1): uu=np.array([u[1],-u[0]])*sg; c=np.array([o[0]+nn[0]*2.4,7.5,o[1]+nn[1]*2.4])+np.array([u[0],0,u[1]])*.2*sg; w=np.array([uu[0],0,uu[1]]); signquad(M('sign',*o),c-w*4.05,w*8.1,(0,4.05,0),i,2,bill=True)
# ------------------------------------------------ export
print('verts',{k:sum(c[k].nv for c in CHK.values() if k in c) for k in('ground','paint','fac','det','sign','terr')},'chunks',len(CHK),'solids',len(COL),'inst',{k:len(v) for k,v in INST.items()},'parked',len(PARK),round(time.time()-T0,1),'s')
AX0,AZ0,AW,AH=-660,-470,1500,990
def topdown():
    im=Image.new('RGB',(AW,AH),(90,100,60)); d=ImageDraw.Draw(im); T=lambda p:(p[0]-AX0,p[1]-AZ0)
    def pg(g,c): [d.polygon([T(p) for p in q.exterior.coords],fill=tuple(int(255*v) for v in c)) for q in geoms(g)]
    pg(ROAD,(.2,.2,.21)); pg(prom,(.6,.58,.5)); pg(DOCKS.difference(ROAD),(.42,.41,.39))
    for b in BL: pg(b,(.35,.40,.22) if district(b.centroid.x,b.centroid.y) in('park','palm') else (.45,.42,.38))
    for p,t,h in ROOFS: pg(p,t)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(9)),np.float32)/255
gi=topdown(); lm=np.zeros((AH,AW,3),np.float32); yy_,xx_=np.mgrid[-26:27,-26:27]
def splat(x,z,c,i,r):
    a,b=int(round(x-AX0)),int(round(z-AZ0)); fxx,fzz=x-AX0-a,z-AZ0-b
    if a<27 or b<27 or a>AW-28 or b>AH-28: return
    k=(1+((xx_-fxx)**2+(yy_-fzz)**2)/r**2)**-2.0; k=np.clip(k-.004,0,None); lm[b-26:b+27,a-26:a+27]+=k[...,None]*np.array(c)*i
for l in LIGHTS:
    if l[1]<13: splat(l[0],l[2],(1,.70,.36),1.0,6.5)
for x,z,c,i in GLOW: splat(x,z,c,i*.55,3.2)
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.world=bpy.data.worlds.new('w'); sc.world.light_settings.distance=28; sc.cycles.use_denoising=False
obs=[]
for c,cats in CHK.items():
    for k in('fac','det'):
        if k in cats: o=mb.to_blender('%s_%d_%d'%(k,*c),cats[k]); obs.append((o,cats[k]))
gp=Mesh(); gp.quad((AX0,.06,AZ0+AH),(AX0+AW,.06,AZ0+AH),(AX0+AW,.06,AZ0),(AX0,.06,AZ0),[(0,0),(1,0),(1,1),(0,1)],(1,1,1),0); go=mb.to_blender('gp',gp,False); uvl=go.data.uv_layers.new(name='u'); 
for lp in go.data.loops: v=go.data.vertices[lp.vertex_index].co; uvl.data[lp.index].uv=((v.x-AX0)/AW,(v.y+AZ0+AH)/AH)
mt=bpy.data.materials.new('m'); mt.use_nodes=True; im=bpy.data.images.new('ao',AW,AH,float_buffer=True); nd=mt.node_tree.nodes.new('ShaderNodeTexImage'); nd.image=im; mt.node_tree.nodes.active=nd; go.data.materials.append(mt); m2=bpy.data.materials.new('m2'); m2.use_nodes=True
for o,_ in obs: o.data.materials.append(m2)
t=time.time(); bpy.context.view_layer.objects.active=go; go.select_set(True); bpy.ops.object.bake(type='AO',margin=0); a=np.empty(AW*AH*4,np.float32); im.pixels.foreach_get(a); ao=a.reshape(AH,AW,4)[::-1,:,0]; print('ground AO',round(time.time()-t,1)); go.select_set(False)
ins=Image.new('L',(AW,AH),0); d=ImageDraw.Draw(ins); [d.polygon([(p[0]-AX0,p[1]-AZ0) for p in q.exterior.coords],fill=255) for q,_,_ in ROOFS]; ins=np.asarray(ins)>0
for _ in range(6):
    A=np.where(ins,0,ao); W_=np.where(ins,0,1.0); s=lambda v:sum(np.roll(np.roll(v,i,0),j,1) for i in(-1,0,1) for j in(-1,0,1)); w=s(W_); f=ins&(w>0); ao=np.where(f,s(A)/np.maximum(w,1e-6),ao); ins=ins&~f
t=time.time(); sc.render.bake.target='VERTEX_COLORS'; sc.cycles.samples=20
if '--noao' not in sys.argv:
    for o,_ in obs: o.select_set(True); o.data.color_attributes.new('AO','FLOAT_COLOR','POINT'); o.data.color_attributes.active_color_index=1; o.data.attributes.active_color_name='AO'
    bpy.context.view_layer.objects.active=obs[0][0]; bpy.ops.object.bake(type='AO')
    for o,m in obs: v=np.empty(len(o.data.vertices)*4,np.float32); o.data.color_attributes['AO'].data.foreach_get('color',v); C=np.concatenate(m.c).copy(); C[:,3]=np.clip(v.reshape(-1,4)[:,0]*1.02,.12,1); m.c=[C.astype(np.float32)]
print('vertex AO',round(time.time()-t,1))
g8=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8)
Image.fromarray(np.dstack([g8(gi),g8(ao)]),'RGBA').save(OUT+'/city/gi.png'); Image.fromarray(g8(1-np.exp(-lm*1.1)),'RGB').save(OUT+'/city/lamps.png')
for c,cats in CHK.items(): mb.write(OUT+'/city/c_%d_%d.bin'%c,[(k,cats[k]) for k in('ground','paint','fac','det','sign','terr') if k in cats])
rd=lambda v:round(float(v),2); jl=lambda d:{k:(rd(v) if not isinstance(v,str) else v) for k,v in d.items()}
city=dict(nodes=[[rd(a),rd(b)] for a,b in NODES],edges=[dict(a=e['a'],b=e['b'],name=e['name'],cls=e['cls'],hw=e['hw'],lanes=e['lanes'],pts=[[rd(a),rd(b)] for a,b in e['line'].simplify(.15).coords] if e['cls']!='ghat' else [[rd(a),rd(b),rd(max(.01,height(a,b)[0]+.09))] for a,b in shapely.segmentize(e['line'],8).coords]) for e in EDGES],signals=SIG,solids=COL,inst=INST,parked=PARK,poi={k:jl(v) for k,v in POI.items()},lights=[[rd(v) for v in l] for l in LIGHTS],ao=[AX0,AZ0,AW,AH],chunks=[list(c) for c in CHK],chunk=CH,coast=[[rd(a),rd(b)] for a,b in LAND.simplify(1).exterior.coords],blocks=[dict(d=district(b.centroid.x,b.centroid.y),p=[[rd(x),rd(z)] for x,z in b.simplify(.8).exterior.coords]) for b in BL],park=[[rd(a) ,rd(b)] for a,b in prom.simplify(1).exterior.coords] if prom.geom_type=='Polygon' else [])
json.dump(city,open(OUT+'/city/city.json','w'),separators=(',',':')); HF=height(*[v.ravel() for v in np.meshgrid(np.arange(-1100,1101,8),np.arange(-1000,761,8))]).astype(np.float32); HF.tofile(OUT+'/city/height.bin'); print('done',round(time.time()-T0,1),'s')
if '--view' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/s/131544729742/scratchpad/city.blend')

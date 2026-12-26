"""City plan of Varsha Bay: coast, terrain, roads, blocks, districts. Pure layout, no meshes."""
import numpy as np, math, random
from shapely.geometry import *
from shapely.ops import unary_union, polygonize, linemerge, substring
from shapely import affinity, STRtree
import shapely
R=random.Random(77)
def cr(pts,step=8,closed=False):
    P=np.array(pts,float); P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); out=[]
    for i in range(1,len(P)-2):
        a,b,c,d=P[i-1:i+3]; n=max(2,int(np.linalg.norm(c-b)/step))
        for t in np.linspace(0,1,n,endpoint=False): out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    out.append(P[-2]); return [tuple(p) for p in out]
COAST=cr([(-1100,-330),(-900,-300),(-760,-250),(-660,-150),(-690,-50),(-790,-10),(-850,60),(-800,130),(-700,130),(-640,190),(-560,300),(-400,400),(-200,450),(0,460),(200,440),(370,405),(500,372)],14)
LAND=Polygon(COAST+[(556,366),(556,330),(800,330),(800,-90),(860,-140),(1100,-200),(1100,-1100),(-1100,-1100)]).buffer(0)
def wx(x,z): return (x+16*math.sin(z/150+.6)+5*math.sin(z/47),z+13*math.sin(x/185+1.1)+4*math.sin(x/61))
ROADS=[] # name,class,pts   class: (half width, lanes per direction)
CLS={'avenue':(7.0,2),'street':(5.6,1),'arc':(7.6,2),'ghat':(4.4,1),'lane':(3.4,1),'dock':(6.0,1)}
AV=[(-480,'Fern Avenue'),(-330,'Lantern Road'),(-190,'Tamarind Avenue'),(-60,'Clocktower Road'),(70,'Ledger Street'),(210,'Glass Avenue'),(350,'Mill Road'),(490,'Harbour Road')]
ST=[(-420,'Ghat Foot Road'),(-290,'Palm Terrace'),(-160,'Rani Park Road'),(-30,'Central Avenue'),(100,'Court Street'),(230,'Bazaar Street')]
arc=cr([(-480,-130),(-545,-60),(-585,60),(-575,170),(-505,280),(-370,368),(-190,418),(0,427),(200,406),(350,374),(440,330),(490,250)],14)
def line(a,b,n): return [(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n+1)]
for x,nm in AV:
    zend={-480:320,-330:420,-190:450,-60:450,70:450,210:430,350:400,490:252}[x]; pts=[wx(*p) for p in line((x,-420),(x,zend),44)]
    if x in(-60,): # gap for Rani Park
        ROADS+= [(nm,'street',pts[:14]),(nm,'street',pts[20:])]; continue
    ROADS.append((nm,'avenue' if x in(-190,210,490) else 'street',pts))
for z,nm in ST:
    x0={-420:-480,-290:-480,-160:-480,-30:-600,100:-620,230:-580}[z]; ROADS.append((nm,'avenue' if z in(-30,-290) else 'street',[wx(*p) for p in line((x0,z),(490,z),56)]))
ROADS.append(('Marine Arc','arc',arc))
ROADS.append(('Lighthouse Road','ghat',cr([wx(-600,-30),(-650,-10),(-700,20),(-745,55),(-770,66)],10)))
ROADS.append(('Harbour Gate','dock',cr([wx(490,-30),(560,-24),(600,-22),(690,-22),(760,-22)],12))); ROADS.append(('Dock Road','dock',cr([wx(490,230),(560,232),(620,232),(690,232),(760,232)],12)))
ROADS.append(('Quay East','dock',line((760,-22),(760,232),16))); ROADS.append(('Container Row','dock',line((610,-22),(610,232),16)))
ROADS.append(('Ghat Road','ghat',cr([wx(-190,-420),(-190,-470),(-245,-520),(-330,-560),(-352,-630),(-270,-690),(-150,-700),(-40,-735),(60,-790),(170,-772),(240,-700),(300,-640),(290,-560),(330,-490),wx(350,-420)],10)))
# --- node the network
lines=[(LineString(p),n,c) for n,c,p in ROADS]; arcl=LineString(arc)
seaside=Polygon(arc+[(490,900),(-1000,900),(-1000,-130)]).buffer(-1.5)
L2=[]
for g,n,c in lines:
    if n in [a[1] for a in AV] : g=g.difference(seaside)
    if n in('Court Street','Bazaar Street'): 
        g=g.difference(Polygon(arc[:60]+[(-1000,400),(-1000,-130)]).buffer(-1.5)) if False else g.difference(seaside)
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.length>25: L2.append((q,n,c))
pts=[]
def addn(p):
    for i,q in enumerate(pts):
        if math.hypot(p[0]-q[0],p[1]-q[1])<13: return i
    pts.append(p); return len(pts)-1
cuts=[[] for _ in L2]
for i,(a,_,_) in enumerate(L2):
    for e in(a.coords[0],a.coords[-1]):
        # snap loose ends to nearby roads
        best=min(((b.distance(Point(e)),j) for j,(b,_,_) in enumerate(L2) if j!=i),default=(99,0)); 
        if best[0]<14: p=L2[best[1]][0]; q=p.interpolate(p.project(Point(e))); k=addn((q.x,q.y)); cuts[i].append((a.project(Point(e)),k)); cuts[best[1]].append((p.project(q),k))
        else: cuts[i].append((a.project(Point(e)),addn(e)))
    for j in range(i+1,len(L2)):
        X=a.intersection(L2[j][0])
        for p in ([X] if X.geom_type=='Point' else [g for g in getattr(X,'geoms',[]) if g.geom_type=='Point']):
            k=addn((p.x,p.y)); cuts[i].append((a.project(p),k)); cuts[j].append((L2[j][0].project(p),k))
EDGES=[];seen=set()
for (g,n,c),cu in zip(L2,cuts):
    cu=sorted(cu); m=[]
    for d,k in cu:
        if not m or m[-1][1]!=k: m.append((d,k))
    for (d0,a),(d1,b) in zip(m,m[1:]):
        if a==b or d1-d0<6: continue
        co=[pts[a]]+[tuple(p) for p in substring(g,d0+2,d1-2).simplify(.12).coords]+[pts[b]] if d1-d0>12 else [pts[a],pts[b]]
        if (min(a,b),max(a,b),n) in seen: continue
        seen.add((min(a,b),max(a,b),n)); EDGES.append(dict(a=a,b=b,name=n,cls=c,hw=CLS[c][0],lanes=CLS[c][1],pts=co))
NODES=pts
# prune dangling stubs shorter than 30 m
while True:
    deg=[0]*len(NODES)
    for e in EDGES: deg[e['a']]+=1; deg[e['b']]+=1
    k=[e for e in EDGES if not((deg[e['a']]==1 or deg[e['b']]==1) and LineString(e['pts']).length<45)]
    if len(k)==len(EDGES): break
    EDGES=k
for e in EDGES: e['line']=LineString(e['pts']); e['len']=e['line'].length
# --- polygons
city_edges=[e for e in EDGES if e['cls']!='ghat']
def fill(gs,r): return unary_union(gs).buffer(r,quad_segs=5).buffer(-2*r,quad_segs=5).buffer(r,quad_segs=5)
ROAD=unary_union([e['line'].buffer(e['hw'],cap_style='round',quad_segs=6) for e in EDGES]); ROAD=ROAD.buffer(6,quad_segs=5).buffer(-6,quad_segs=5)
tip=Point(-770,66).buffer(15); ROAD=ROAD.union(tip); CURB=.13; SW=3.4
CITY=unary_union([Polygon([wx(*p) for p in line((-480,-420),(490,-420),30)+line((490,-420),(490,230),20)+line((490,230),(-480,230),30)+line((-480,230),(-480,-420),20)]),Polygon(arc+[wx(490,230),wx(-480,230),wx(-480,-130)]).buffer(0)]).buffer(0)
DOCKS=box(520,-60,800,330) if False else Polygon([(505,-44),(800,-44),(800,330),(556,330),(556,300),(505,262)])
FLAT=unary_union([CITY.buffer(12),DOCKS,unary_union([e['line'].buffer(14) for e in city_edges])]).buffer(8).buffer(-8)
PROM=Polygon(COAST[60:]).buffer(0)
prom=arcl.buffer(26,single_sided=False,cap_style='flat').intersection(LAND).difference(CITY).difference(ROAD.buffer(.01))
prom=prom.intersection(seaside.buffer(4)).buffer(-.5).buffer(.5)
FLAT=unary_union([FLAT,prom]).buffer(3).buffer(-3).intersection(LAND)
BLOCKS=[p for p in polygonize(unary_union([e['line'] for e in EDGES]))]
BL=[]
for b in BLOCKS:
    q=b.difference(ROAD)
    for g in (q.geoms if hasattr(q,'geoms') else [q]):
        if g.area>500 and g.centroid.y>-440 : BL.append(g)
def district(x,z):
    if x>505: return 'harbour'
    if x<-175 and z>70: return 'lantern'
    if 60<x<360 and -175<z<110: return 'glass'
    if z>70 : return 'civic' if x<215 else 'mill'
    if x>200: return 'mill'
    if -200<x<75 and -170<z<-25: return 'park'
    return 'palm'
def arcfront(g): return g.distance(arcl)<12
# --- terrain height
rng=np.random.default_rng(5); _oct=[(1/f,a,rng.random(2)*6.28,rng.random()*6.28) for f,a in((420,1),(210,.55),(110,.3),(60,.16),(31,.09))]
def noise(x,z):
    h=0
    for k,a,ph,r in _oct:
        c,s=math.cos(r),math.sin(r); u,v=(x*c+z*s)*k*6.28,(z*c-x*s)*k*6.28; h=h+a*np.sin(u+ph[0]+1.3*np.sin(v*.7))*np.cos(v+ph[1]+1.1*np.sin(u*.6))
    return h
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
shapely.prepare(FLAT); shapely.prepare(LAND); coastline=LAND.boundary
head=Point(-800,60)
def raw_height(x,z):
    P=shapely.points(x,z); df=shapely.distance(P,FLAT); inl=shapely.contains(LAND,P); dc=shapely.distance(P,coastline); n=noise(x,z)
    hill=smooth(-430,-820,z)*(74+34*n)+smooth(30,220,df)*(14+16*n)*smooth(0,90,dc)+smooth(520,900,x)*smooth(-60,-300,z)*40*(1+.6*n)
    hd=np.hypot(x+800,z-60); hill=hill+17*smooth(95,30,hd)
    land=hill*smooth(4,60,df)*smooth(0,34,dc)+.0
    sea=-.2-3.4*smooth(0,15,dc)-7.0*smooth(10,120,dc)+.5*n*smooth(20,80,dc)
    quay=(x>540)&(z>-120)|(df<14)&(x>-560)&(z>250); sea=np.where(quay,-4.2,sea)
    return np.where(inl,land,sea)
ghat=[e for e in EDGES if e['cls']=='ghat']; GP=[]
for e in ghat:
    n=max(4,int(e['len']/6)); q=np.array([e['line'].interpolate(i/n,normalized=True).coords[0] for i in range(n+1)]); h=raw_height(q[:,0],q[:,1]); h=np.maximum(h,0)
    k=np.ones(15)/15
    for _ in range(4): h=np.convolve(np.pad(h,7,'edge'),k,'valid')
    ends=np.minimum(np.arange(n+1),n-np.arange(n+1) if e['name']=='Ghat Road' else 9999)*6.0; h=h*smooth(0,70,ends); g=np.diff(h)
    e['h']=h; e['hp']=q; GP.append((q,h))
GQ=np.vstack([q for q,h in GP]); GH=np.concatenate([h for q,h in GP]); 
GL=[(LineString(q),np.linspace(0,1,len(q)),h) for q,h in GP]
def height(x,z):
    x=np.atleast_1d(np.asarray(x,float)); z=np.atleast_1d(np.asarray(z,float)); h=raw_height(x,z); P=shapely.points(x,z); land=shapely.contains(LAND,P)
    for l,s,g in GL:
        d=shapely.distance(P,l); t=shapely.line_locate_point(l,P,normalized=True); w=smooth(40,16,d)*land; h=h*(1-w)+np.interp(t,s,g)*w
    return h
if __name__=='__main__':
    print('nodes',len(NODES),'edges',len(EDGES),'km',round(sum(e['len'] for e in EDGES)/1000,1),'blocks',len(BL)); 
    from PIL import Image,ImageDraw
    S=.8; im=Image.new('RGB',(1500,1300),(40,90,120)); d=ImageDraw.Draw(im); T=lambda p:((p[0]+950)*S,(p[1]+930)*S)
    def pg(g,c):
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.geom_type=='Polygon': d.polygon([T(p) for p in q.exterior.coords],fill=c)
    pg(LAND,(120,140,90)); pg(FLAT,(170,165,150)); pg(prom,(230,210,120)); C=dict(harbour=(120,120,150),lantern=(200,120,60),glass=(90,160,200),civic=(200,190,150),mill=(150,100,80),park=(70,150,70),palm=(210,170,140))
    for b in BL: pg(b.buffer(-SW),C[district(b.centroid.x,b.centroid.y)])
    for e in EDGES: d.line([T(p) for p in e['pts']],fill=(50,50,55),width=int(e['hw']*2*S))
    for i,p in enumerate(NODES): x,y=T(p); d.ellipse([x-4,y-4,x+4,y+4],fill=(255,60,60)); d.text((x+4,y),str(i),fill=(0,0,0))
    im.save('/tmp/claude-0/s/131544729742/scratchpad/plan.png')

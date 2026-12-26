"""Instanced props and plants. blender -b -P props.py"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, math, random, mb
from mb import Mesh,L,rot
from PIL import Image,ImageDraw,ImageFilter
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game','assets'); R=random.Random(9)
# ---------------- leaf atlas: broadleaf sprig, palm frond, gulmohar in bloom, dense bush
def leafshape(d,x,y,a,ln,w,c,vein):
    ca,sa=math.cos(a),math.sin(a); P=[]
    for t in np.linspace(0,1,9): k=math.sin(math.pi*t**.8)*w; P.append((x+ca*ln*t-sa*k,y+sa*ln*t+ca*k))
    for t in np.linspace(1,0,9): k=-math.sin(math.pi*t**.8)*w; P.append((x+ca*ln*t-sa*k,y+sa*ln*t+ca*k))
    d.polygon(P,fill=c); d.line([(x,y),(x+ca*ln*.92,y+sa*ln*.92)],fill=vein,width=3)
S=1024; atlas=Image.new('RGBA',(S*2,S*2),(60,80,30,0))
def tile(i,bg,fn):
    t=Image.new('RGBA',(S,S),bg+(0,)); d=ImageDraw.Draw(t); fn(d); atlas.paste(t,(i%2*S,i//2*S))
def g(b,s=26): k=R.uniform(-s,s); return tuple(int(max(0,min(255,v+k*(1 if j<2 else .4)))) for j,v in enumerate(b))+(255,)
def sprig(base,n,ln,w,stems=9):
    def fn(d):
        for s in range(stems):
            a=2*math.pi*s/stems+R.uniform(-.25,.25); r=R.uniform(.30,.44)*S; x0=y0=S/2; x1,y1=x0+math.cos(a)*r,y0+math.sin(a)*r; d.line([(x0,y0),(x1,y1)],fill=(74,58,36,255),width=7)
            for k in range(n):
                t=.12+.88*k/n; x,y=x0+(x1-x0)*t,y0+(y1-y0)*t
                for sd in(-1,1): leafshape(d,x,y,a+sd*R.uniform(.55,1.1),ln*R.uniform(.7,1.15)*(1.1-.35*t),w*R.uniform(.8,1.1),g(base),g(tuple(min(255,int(v*1.25)) for v in base),5))
            leafshape(d,x1,y1,a,ln,w,g(base),g(base,5))
    return fn
tile(0,(56,84,30),sprig((72,104,36),7,92,22,11))
def frond(d):
    d.line([(S*.5,S),(S*.5,8)],fill=(120,112,52,255),width=14)
    for k in range(64):
        t=k/63; y=S*(.985-.96*t); ln=S*.47*math.sin(math.pi*min(1,(.16+.80*t)))**.7
        for sd in(-1,1): a=-math.pi/2+sd*(1.12-.55*t+R.uniform(-.06,.06)); leafshape(d,S*.5,y,a,ln*R.uniform(.88,1.05),9.5,g((84,112,40),22),(150,156,80,255))
tile(1,(70,96,36),frond)
def gul(d):
    sprig((84,112,44),9,46,9,13)(d)
    for _ in range(120): a=R.uniform(0,6.28); r=R.uniform(.05,.42)*S; x,y=S/2+math.cos(a)*r,S/2+math.sin(a)*r; [d.ellipse([x+math.cos(q)*15-13,y+math.sin(q)*15-13,x+math.cos(q)*15+13,y+math.sin(q)*15+13],fill=g((214,62,24),24)) for q in np.arange(0,6.28,1.26)]; d.ellipse([x-6,y-6,x+6,y+6],fill=(250,190,70,255))
tile(2,(96,80,36),gul); tile(3,(48,74,30),sprig((58,92,38),9,74,19,17))
al=atlas.resize((1024,1024),Image.LANCZOS); rgb=np.asarray(al)[...,:3].astype(float); a=np.asarray(al)[...,3]/255.; b=rgb*a[...,None]; w=a.copy()
def bblur(v,r):
    for ax in(0,1):
        k=2*r+1; pad=[(0,0)]*v.ndim; pad[ax]=(r+1,r); c=np.cumsum(np.pad(v,pad,mode='edge'),axis=ax); v=(np.take(c,range(k,c.shape[ax]),axis=ax)-np.take(c,range(0,c.shape[ax]-k),axis=ax))/k
    return v
for r in(2,4,8,16): # bleed colour under the cut-out edges
    B=bblur(b,r); W=bblur(w,r); k=(W>1e-3)[...,None]; f=np.where(a[...,None]>.5,rgb,B/np.maximum(W[...,None],1e-3)); rgb=np.where(k,f,rgb); w=np.maximum(a,k[...,0]*1.); b=rgb*w[...,None]
Image.fromarray(np.dstack([np.clip(rgb,0,255).astype(np.uint8),(np.clip(a,0,1)*255).astype(np.uint8)]),'RGBA').save(OUT+'/tex/leaves.png')
P={}
def new(n): P[n]=(Mesh(),Mesh()); return P[n]
def card(m,c,x,y,t,tint,cen,wind,ao):
    """leaf card with puffed normals so the crown shades like a volume"""
    u0,v0=(t%2)*.5,(t//2)*.5; c,x,y=map(np.asarray,(c,x,y)); V=[c-x-y,c+x-y,c+x+y,c-x+y]; N=[]
    for v in V: n=v-np.asarray(cen); n=n/(np.linalg.norm(n)+1e-6)+np.array([0,.35,0]); N.append(n/np.linalg.norm(n))
    e=.004; s=m.nv; m.p.append(np.array(V,np.float32)); m.n.append(np.array(N,np.float32)); m.uv.append(np.array([(u0+e,v0+.5-e),(u0+.5-e,v0+.5-e),(u0+.5-e,v0+e),(u0+e,v0+e)],np.float32)); m.c.append(np.tile(np.array([*tint,ao],np.float32),(4,1))); m.k.append(np.tile(np.array([L['leaf'],wind],np.float32),(4,1))); m.i.append(np.array([0,1,2,0,2,3],np.uint32)+s); m.nv+=4
def rnd_unit():
    v=np.array([R.gauss(0,1) for _ in range(3)]); return v/np.linalg.norm(v)
def tree(name,h,spread,levels,t,tint,flat=.45,cards=1.0,trunk=.3,size=1.5):
    S0,F=new(name); S1,F1=new(name+'_far'); tips=[]
    def grow(p,d,ln,r,lv):
        q=p; seg=3 if lv==0 else 2; dd=d
        for i in range(seg):
            dd=dd+rnd_unit()*.13; dd/=np.linalg.norm(dd); n=q+dd*ln/seg; S0.cyl(q-dd*.02,n,r*(1-.28*i/seg),r*(1-.28*(i+1)/seg),7 if lv<2 else 4,(1,1,1),L['bark'],cap=False)
            if lv==0: S1.cyl(q,n,r*(1-.28*i/seg),r*(1-.28*(i+1)/seg),4,(1,1,1),L['bark'],cap=False)
            q=n
        if lv>=levels: tips.append(q); return
        k=R.choice([3,4]) if lv<2 else R.choice([2,3]); ph=R.uniform(0,6.28)
        for i in range(k):
            a=ph+6.283*i/k+R.uniform(-.4,.4); s=np.cross(dd,(0,1,.01)); s=s/(np.linalg.norm(s)+1e-6) if np.linalg.norm(s)>.05 else np.array([1.,0,0]); b=np.cross(dd,s); o=s*math.cos(a)+b*math.sin(a); nd=dd*.62+o*spread; nd[1]=nd[1]*(1-flat*(lv/levels))+.16; nd/=np.linalg.norm(nd); grow(q,nd,ln*R.uniform(.64,.82),r*.62,lv+1)
    grow(np.array([0,-.2,0]),np.array([0,1.,0]),h*.36,trunk,0); T=np.array(tips); cen=T.mean(0)-(0,h*.16,0)
    for q in tips:
        for _ in range(max(1,int(cards*2+R.random()))):
            c=q+rnd_unit()*size*.35; n=c-cen; n=n/np.linalg.norm(n)+rnd_unit()*.75; n/=np.linalg.norm(n); x=np.cross(n,rnd_unit()); x/=np.linalg.norm(x); y=np.cross(n,x); s=size*R.uniform(.75,1.2); r=np.linalg.norm(c-cen)/np.max(np.linalg.norm(T-cen,axis=1)); card(F,c,x*s,y*s,t,tuple(v*R.uniform(.82,1.18) for v in tint),cen,min(1,c[1]/h),.45+.55*min(1,r))
    for q in R.sample(tips,min(len(tips),16)): n=q-cen; n=n/np.linalg.norm(n)+rnd_unit()*.4; n/=np.linalg.norm(n); x=np.cross(n,rnd_unit()); x/=np.linalg.norm(x); y=np.cross(n,x); s=size*2.1; card(F1,cen+(q-cen)*.85,x*s,y*s,t,tint,cen,min(1,q[1]/h),.85)
tree('raintree',9.5,1.02,3,0,(1.0,1.0,.95),.55,1.25,.34,1.45); tree('gulmohar',8,1.05,3,2,(1.05,1,.95),.6,1.0,.25,1.35)
def palm():
    S0,F=new('palm'); S1,F1=new('palm_far'); p=np.array([0.,-.2,0]); d=np.array([.10,1,.04]); h=8.6
    for i in range(8):
        d=d+np.array([-.022,0,.006]); d/=np.linalg.norm(d); q=p+d*h/8; S0.cyl(p,q+d*.03,.21-.012*i,.185-.012*i,8,(1.15,1.05,.95),L['bark'],cap=False); 
        if i%2==0: S1.cyl(p,q+d*h/8,.21-.012*i,.18-.012*i,4,(1.15,1.05,.95),L['bark'],cap=False)
        p=q
    for k in range(5): a=k*1.26; S0.cyl(p+np.array([math.cos(a)*.2,-.42,math.sin(a)*.2]),p+np.array([math.cos(a)*.22,-.12,math.sin(a)*.22]),.12,.10,6,(.36,.34,.10),L['plaster'])
    for M_,n,sg in((F,17,5),(F1,9,2)):
        for k in range(n):
            a=k*2.399; el=.95-1.25*(k/n); w=1.05; ln=R.uniform(3.3,4.0); o=np.array([math.cos(a),0,math.sin(a)]); s=np.array([-o[2],0,o[0]]); q=p.copy(); e=el; tn=tuple(v*R.uniform(.85,1.15) for v in ((1,1,.9) if k<n-3 else (1.25,1.0,.55)))
            for i in range(sg):
                e2=e-(1.75/sg)*(.45+.25*i/sg); d1=o*math.cos(e)+np.array([0,math.sin(e),0]); q2=q+d1*ln/sg; up=np.cross(s,d1); up*=np.sign(up[1]+1e-6); v0,v1=.5-.5*i/sg,.5-.5*(i+1)/sg
                for sd in(-1,1):
                    dr=up*-.34; A,B,C,D_=q,q+s*sd*w+dr*w,q2+s*sd*w+dr*w,q2; nn=(up+s*sd*.35); nn/=np.linalg.norm(nn); st=M_.nv; M_.p.append(np.array([A,B,C,D_],np.float32)); M_.n.append(np.tile(nn.astype(np.float32),(4,1))); u=.75; M_.uv.append(np.array([(u,v0),(u+sd*.247,v0),(u+sd*.247,v1),(u,v1)],np.float32)); M_.c.append(np.array([[*tn,.6+.4*i/sg]]*2+[[*tn,.6+.4*(i+1)/sg]]*2,np.float32)); M_.k.append(np.tile(np.array([L['leaf'],1.0],np.float32),(4,1))); M_.i.append(np.array([0,1,2,0,2,3],np.uint32)+st); M_.nv+=4
                q=q2; e=e2
palm()
def bush():
    S0,F=new('bush'); _,F1=new('bush_far'); cen=np.array([0,.1,0])
    for i in range(20): v=rnd_unit(); v[1]=abs(v[1])*.8; c=v*np.array([.85,.8,.85])*R.uniform(.55,1)+(0,.15,0); n=v+rnd_unit()*.5; n/=np.linalg.norm(n); x=np.cross(n,rnd_unit()); x/=np.linalg.norm(x); y=np.cross(n,x); card(F,c,x*.62,y*.62,3,tuple(q*R.uniform(.8,1.2) for q in(1,1,.95)),cen,.35,.45+.55*c[1]); 
    for i in range(5): v=rnd_unit(); v[1]=abs(v[1]); c=v*.4+(0,.35,0); x=np.cross(v,rnd_unit()); x/=np.linalg.norm(x); card(F1,c,x*1.0,np.cross(v,x)*1.0,3,(1,1,1),cen,.3,.8)
bush()
MT=L['metal']; CN=L['concrete']; WD=L['wood']
def lamp():
    m,_=new('lamp'); c=(.20,.26,.27); m.cyl((0,-.1,0),(0,.7,0),.17,.13,8,c); m.cyl((0,.7,0),(0,7.4,0),.085,.06,8,c); 
    for i in range(5): a,b=i/5*1.35,(i+1)/5*1.35; m.cyl((0,7.3+math.sin(a)*.7,(1-math.cos(a))*3.0*.95),(0,7.3+math.sin(b)*.7,(1-math.cos(b))*3.0*.95),.05,.045,6,c,cap=False)
    m.box((0,7.98,2.45),(.34,.14,.95),0,c,MT,bottom=True); m.box((0,7.89,2.5),(.24,.05,.7),0,(1,.80,.52),L['glow'],bottom=True); m,_=new('promlamp'); c=(.12,.16,.17); m.lathe((0,0,0),[(.26,-.05),(.24,.2),(.12,.5),(.07,.9),(.06,3.3),(.13,3.5),(.06,3.6)],10,c); 
    for s in(-1,1): m.cyl((0,3.4,0),(s*.5,3.75,0),.03,None,6,c); m.lathe((s*.5,3.7,0),[(.05,0),(.19,.1),(.23,.28),(.17,.46),(0,.52)],10,(1,.86,.62),L['glow']); m.cyl((s*.5,4.2,0),(s*.5,4.32,0),.1,.02,8,c)
lamp()
def signal():
    m,_=new('signal'); c=(.86,.72,.18); 
    for i in range(6): m.cyl((0,i*.55,0),(0,(i+1)*.55,0),.075,None,8,c if i%2 else (.08,.08,.08),cap=False)
    m.box((0,3.7,.06),(.38,1.12,.24),0,(.06,.06,.065),MT,bottom=True)
    for y in(4.05,3.7,3.35): m.cyl((0,y,.17),(0,y,.2),.125,None,12,(.03,.03,.03)); m.cyl((0,y+.05,.17),(0,y+.05,.34),.15,.15,8,(.05,.05,.05),cap=False)
signal()
def furniture():
    m,_=new('bench'); 
    for i in range(4): m.box((0,.46,-.18+i*.13),(1.8,.045,.1),0,(1,.9,.8),WD,bottom=True)
    for i in range(3): m.box((0,.62+i*.14,-.27-i*.03),(1.8,.1,.04),0,(1,.9,.8),WD)
    for x in(-.75,.75): m.box((x,.22,0),(.07,.44,.46),0,(.12,.13,.13)); m.box((x,.7,-.3),(.06,.6,.05),0,(.12,.13,.13))
    m,_=new('bin'); m.lathe((0,0,0),[(.24,0),(.29,.1),(.31,.78),(.34,.8),(.34,.86),(.2,.98),(0,1.0)],12,(.16,.40,.30)); m.box((0,.7,.29),(.3,.16,.06),0,(.03,.03,.03))
    m,_=new('box'); m.box((0,.65,0),(.85,1.3,.5),0,(.52,.60,.55)); m.box((0,1.33,0),(.95,.08,.6),0,(.42,.5,.46)); m.box((-.2,.7,.26),(.36,1.05,.02),0,(.47,.55,.5)); m.box((.2,.7,.26),(.36,1.05,.02),0,(.47,.55,.5)); m.box((0,.05,0),(.95,.12,.6),0,(.7,.7,.7),CN)
    m,f=new('planter'); m.box((0,.3,0),(1.5,.6,.7),0,(.85,.80,.72),CN); m.box((0,.58,0),(1.36,.06,.56),0,(.5,.4,.3),L['dirt']); 
    for i in range(9): c=np.array([R.uniform(-.55,.55),.85,R.uniform(-.15,.15)]); n=rnd_unit(); n[1]=.4; n/=np.linalg.norm(n); x=np.cross(n,rnd_unit()); x/=np.linalg.norm(x); card(f,c,x*.42,np.cross(n,x)*.42,R.choice([3,3,2]),(1,1,1),(0,.3,0),.2,.8)
    for k in range(3):
        m,_=new('stall%d'%k); c1=[(.78,.18,.12),(.12,.42,.44),(.90,.60,.14)][k]
        for x in(-1.15,1.15):
            for z in(-.75,.75): m.cyl((x,0,z),(x,2.35 if z<0 else 2.1,z),.035,None,6,(.5,.38,.24),WD)
        m.box((0,.75,.15),(2.3,.08,1.3),0,(1,.9,.8),WD,bottom=True); m.box((0,.4,.78),(2.3,.7,.04),0,c1,L['plaster'])
        for i in range(8): x0=-1.4+i*.35; col=c1 if i%2 else (.93,.90,.82); m.quad((x0,2.02,1.15),(x0+.35,2.02,1.15),(x0+.35,2.52,-1.0),(x0,2.52,-1.0),[(0,0),(1,0),(1,2),(0,2)],col,L['plaster']); m.quad((x0+.35,2.0,1.15),(x0,2.0,1.15),(x0,2.50,-1.0),(x0+.35,2.50,-1.0),[(0,0),(1,0),(1,2),(0,2)],tuple(v*.6 for v in col),L['plaster']); m.quad((x0,1.85,1.16),(x0+.35,1.85,1.16),(x0+.35,2.02,1.15),(x0,2.02,1.15),[(0,0),(1,0),(1,1),(0,1)],col,L['plaster'])
        if k==0: # fruit
            for i in range(5):
                m.box((-.92+i*.46,.86,.2),(.42,.16,1.1),0,(.7,.5,.3),WD); c=[(.85,.42,.05),(.75,.12,.07),(.45,.6,.12),(.9,.7,.12),(.5,.12,.25)][i]
                for a in range(3):
                    for b in range(6): m.lathe((-1.05+i*.46+a*.13,.92+R.uniform(0,.05),-.25+b*.17),[(0,-.02),(.07,.05),(.045,.12),(0,.13)],6,c,L['plaster'])
        elif k==1: # tea
            m.lathe((-.6,.79,.1),[(.24,0),(.28,.15),(.26,.4),(.1,.52),(0,.54)],12,(.78,.72,.62)); m.lathe((.05,.79,.1),[(.16,0),(.2,.1),(.15,.25),(.04,.3),(0,.31)],10,(.7,.42,.2)); m.box((.75,1.0,0),(.7,.42,.6),0,(.6,.75,.78),L['glass'])
            for i in range(8): m.cyl((-.9+i*.13,.79,.55),(-.9+i*.13,.9,.55),.04,.045,6,(.85,.6,.35),L['plaster'])
        else: # flowers and cloth
            for i in range(10): c=R.choice([(.95,.55,.05),(.9,.75,.1),(.85,.15,.2),(.95,.9,.85)]); x=-1+i*.22; [m.lathe((x,2.0-j*.12,1.0),[(0,-.06),(.06,0),(0,.06)],6,c,L['plaster']) for j in range(7)]
            for i in range(6): m.box((-.85+i*.34,.87,.2),(.3,.16,.9),0,R.choice([(.95,.55,.05),(.85,.15,.2),(.9,.75,.1),(.6,.2,.5)]),L['plaster'])
        m.lathe((0,1.72,.6),[(.02,.2),(.09,.16),(.10,0),(0,-.02)],8,(1,.8,.5),L['glow'])
furniture()
def tetra():
    m,_=new('tetrapod')
    for d in((0,1,0),(.94,-.33,0),(-.47,-.33,.82),(-.47,-.33,-.82)): d=np.array(d); m.cyl(np.zeros(3),d*1.35,.52,.36,9,(.86,.84,.80),CN)
tetra()
def rock():
    m,_=new('rock'); rs=np.random.default_rng(2); import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1); o=bpy.context.object; V=np.array([v.co[:] for v in o.data.vertices]); ds=rs.standard_normal((16,3)); ds/=np.linalg.norm(ds,axis=1)[:,None]; of=rs.uniform(.55,.95,16)
    for d,k in zip(ds,of): s=V@d-k; V-=np.where(s>0,s,0)[:,None]*d*.92   # planar cuts
    V+=.045*np.sin(V*7+1.3)[:,[1,2,0]]; V*=(1.15,.95,.8); T=np.array([p.vertices[:] for p in o.data.polygons]); N=np.zeros_like(V); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(N,T[:,k],fn) for k in range(3)]; N/=np.linalg.norm(N,axis=1)[:,None]; Q=V[:,[0,2,1]]; NN=N[:,[0,2,1]]; m.add(Q,(0,1,0),np.stack([Q[:,0]+Q[:,2],Q[:,1]*1.4],1),(1,.95,.9),(L['rock'],0),T); m.n[-1]=NN.astype(np.float32)
rock()
def boat():
    m,_=new('boat'); n=12; prev=None; cs=[(.10,.42,.50),(.92,.88,.76),(.78,.22,.12)]
    for i in range(n+1):
        t=i/n; z=-4+8*t; w=1.15*math.sin(math.pi*min(1,.18+.82*t))**.6 if t<.98 else .05; h=.75+.75*(max(0,t-.55)/.45)**2+.3*(max(0,.2-t)/.2)**2; row=[(-w*.35,-.45,z*.9),(-w*.9,.1,z*.96),(-w,h-.16,z),(-w*1.04,h,z)]; row=[np.array(p) for p in row]; full=row+[p*np.array((-1,1,1)) for p in row[::-1]]
        if prev:
            for k in range(7):
                if k==3: continue
                c=cs[min(k,6-k)]; m.quad(full[k],prev[k],prev[k+1],full[k+1],[(0,0),(.7,0),(.7,.6),(0,.6)],c,WD); m.quad(full[k+1],prev[k+1],prev[k],full[k],[(0,0),(.7,0),(.7,.6),(0,.6)],(.55,.42,.3),WD)
        prev=full
    m.box((0,.28,0),(1.7,.06,5.6),0,(.8,.65,.5),WD); m.box((0,1.25,-1.9),(1.3,1.5,1.5),0,(.94,.92,.85),L['plaster']); m.box((0,2.05,-1.9),(1.6,.1,1.9),0,cs[2]); m.cyl((0,.3,.6),(0,4.6,.6),.05,.03,6,(.6,.45,.3),WD); m.quad((0,3.9,.6),(0,4.5,.6),(.9,4.3,.3),(.9,3.8,.3),[(0,0),(1,0),(1,1),(0,1)],(.95,.6,.1),L['plaster']); m.quad((.9,3.8,.3),(.9,4.3,.3),(0,4.5,.6),(0,3.9,.6),[(0,0),(1,0),(1,1),(0,1)],(.95,.6,.1),L['plaster'])
    for x in(-.85,.85): [m.lathe((x*1.32,.55,z),[(0,-.3),(.2,-.2),(.24,0),(.2,.2),(0,.3)],8,(.05,.05,.05),MT) for z in(-1.5,.2,1.6)]
boat()
m,_=new('gate'); m.box((0,0,0),(6.4,7,.6),0,(.34,.42,.42),L['corr'],bottom=True); [m.box((0,y,.4),(6.4,.35,.4),0,(.45,.20,.12)) for y in(-2.5,-.8,.9,2.6)]
m,_=new('cone'); m.box((0,.03,0),(.42,.06,.42),0,(.08,.08,.08)); m.cyl((0,.05,0),(0,.3,0),.16,.105,10,(.92,.32,.06),cap=False); m.cyl((0,.3,0),(0,.44,0),.105,.075,10,(.95,.95,.95),cap=False); m.cyl((0,.44,0),(0,.7,0),.075,.025,10,(.92,.32,.06))
m,_=new('crate'); m.box((0,.4,0),(.8,.8,.8),0,(1.1,.95,.75),WD,bottom=True); [m.box((0,.4+y,0),(.86,.08,.86),0,(.8,.65,.5),WD,bottom=True) for y in(-.34,.34)]
m,_=new('barrel'); m.lathe((0,0,0),[(.28,0),(.29,.02),(.29,.28),(.305,.3),(.29,.32),(.29,.58),(.305,.6),(.29,.62),(.29,.88),(0,.88)],14,(.16,.36,.55))
m,_=new('shelter'); [m.cyl((x,0,-.6),(x,2.6,-.6),.05,None,8,(.2,.22,.24)) for x in(-2.2,0,2.2)]; m.box((0,2.65,.1),(5,.12,1.9),0,(.85,.52,.12),MT,bottom=True); m.box((0,1.45,-.62),(4.4,1.9,.04),0,(.5,.7,.75),L['glass']); m.box((0,.48,-.35),(3.6,.06,.42),0,(1,.9,.8),WD,bottom=True); [m.box((x,.23,-.35),(.06,.46,.4),0,(.2,.2,.2)) for x in(-1.5,1.5)]; m.box((0,2.9,.98),(3,.42,.06),0,(1,.72,.25),L['glow'])
mb.write(OUT+'/models/props.bin',[(k+':surf',v[0]) for k,v in P.items()]+[(k+':leaf',v[1]) for k,v in P.items()])
print({k:(v[0].nv,v[1].nv) for k,v in P.items()})

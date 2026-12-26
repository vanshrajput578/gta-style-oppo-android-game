# Retargets CMU motion capture (free for commercial use, mocap.cs.cmu.edu) to the game skeleton. Usage: python3 mocap.py <bvh dir> [sheet out.png clip...]
import sys,os,json,struct,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); DIR=sys.argv[1] if len(sys.argv)>1 else '.'
BN=["pelvis","spine_01","spine_02","spine_03","neck_01","head","clavicle_l","upperarm_l","lowerarm_l","hand_l","fingers_l","thigh_l","calf_l","foot_l","ball_l","clavicle_r","upperarm_r","lowerarm_r","hand_r","fingers_r","thigh_r","calf_r","foot_r","ball_r"]
SRC=dict(pelvis='Hips',spine_01='LowerBack',spine_02='Spine',spine_03='Spine1',neck_01='Neck1',head='Head')
for s,L in(('_l','Left'),('_r','Right')): SRC.update({'clavicle'+s:L+'Shoulder','upperarm'+s:L+'Arm','lowerarm'+s:L+'ForeArm','hand'+s:L+'Hand','thigh'+s:L+'UpLeg','calf'+s:L+'Leg','foot'+s:L+'Foot','ball'+s:L+'ToeBase'})
CHILD={'upperarm':'lowerarm','lowerarm':'hand','thigh':'calf','calf':'foot'}
def rig(n='kabir'):
    b=open(HERE+'/../game/assets/chars/%s.bin'%n,'rb').read(); nb,ns=struct.unpack_from('<II',b,0); P={};par={}
    for i in range(nb): p,x,y,z=struct.unpack_from('<i3f',b,8+i*16); P[BN[i]]=np.array([x,y,z]); par[BN[i]]=BN[p] if p>=0 else None
    return P,par
REST,PAR=rig()
def q_mul(a,b): aw,ax,ay,az=np.moveaxis(a,-1,0); bw,bx,by,bz=np.moveaxis(b,-1,0); return np.stack([aw*bw-ax*bx-ay*by-az*bz,aw*bx+ax*bw+ay*bz-az*by,aw*by-ax*bz+ay*bw+az*bx,aw*bz+ax*by-ay*bx+az*bw],-1)
def q_inv(a): return a*np.array([1,-1,-1,-1])
def q_rot(q,v): v=np.broadcast_to(v,q.shape[:-1]+(3,)); u=q[...,1:]; t=2*np.cross(u,v); return v+q[...,:1]*t+np.cross(u,t)
def q_ax(ax,ang): ang=np.asarray(ang)/2; r=np.zeros(ang.shape+(4,)); r[...,0]=np.cos(ang); r[...,1+ax]=np.sin(ang); return r
def q_from(a,b): a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); q=np.concatenate([[1+a@b],np.cross(a,b)]); return q/np.linalg.norm(q)
def norm(q): return q/np.linalg.norm(q,axis=-1,keepdims=True)
def slerp(a,b,t):
    t=np.asarray(t)[...,None]; d=(a*b).sum(-1,keepdims=True); b=np.where(d<0,-b,b); d=np.clip(np.abs(d),0,1); th=np.arccos(d); s=np.sin(th); w=s<1e-4; s=np.where(w,1,s); return norm(np.where(w,a*(1-t)+b*t,(np.sin((1-t)*th)*a+np.sin(t*th)*b)/s))
_c={}
def bvh(name):
    if name in _c: return _c[name]
    J=[];st=[];L=open(DIR+'/%s.bvh'%name).read().split('\n'); i=0; end=False
    while not L[i].startswith('MOTION'):
        t=L[i].split(); i+=1
        if not t: continue
        if t[0] in('ROOT','JOINT'): J.append(dict(n=t[1],p=st[-1] if st else -1)); st.append(len(J)-1); end=False
        elif t[0]=='End': end=True; st.append(-2)
        elif t[0]=='OFFSET' and not end: J[st[-1]]['o']=np.array(list(map(float,t[1:4])))
        elif t[0]=='CHANNELS': J[st[-1]]['c']=t[2:]
        elif t[0]=='}': end=False; st.pop()
    n=int(L[i+1].split()[1]); ft=float(L[i+2].split()[2]); D=np.array([list(map(float,l.split())) for l in L[i+3:i+3+n] if l.strip()]); k=0; Q={};P={}; root=None
    D=D[1:] # the first frame is a T-pose
    step=max(1,round(1/60/ft)); D=D[::step]
    for j in J:
        q=np.tile([1.,0,0,0],(len(D),1)); pos=None
        for c in j['c']:
            v=D[:,k]; k+=1
            if c.endswith('position'): pos=np.zeros((len(D),3)) if pos is None else pos; pos[:,'XYZ'.index(c[0])]=v
            else: q=q_mul(q,q_ax('XYZ'.index(c[0]),np.radians(v)))
        if j['p']<0: Q[j['n']]=q; P[j['n']]=pos
        else: pn=J[j['p']]['n']; Q[j['n']]=q_mul(Q[pn],q); P[j['n']]=P[pn]+q_rot(Q[pn],j['o'])
    off={j['n']:j['o'] for j in J}; leg=np.linalg.norm(off['LeftLeg'])+np.linalg.norm(off['LeftFoot']); tl=np.linalg.norm(REST['calf_l']-REST['thigh_l'])+np.linalg.norm(REST['foot_l']-REST['calf_l'])
    _c[name]=(Q,P,off,tl/leg); return _c[name]
def retarget(name,a=0,b=None):
    """world rotations per target bone, pelvis position; 60 fps, frames a..b"""
    Q,P,off,k=bvh(name); G={}; sl=slice(a,b)
    for t in BN:
        base,s=(t[:-2],t[-2:]) if t[-2:] in('_l','_r') else (t,'')
        if base=='fingers': continue
        q=Q[SRC[t]][sl]
        if base in CHILD:
            src_child=SRC[CHILD[base]+s]; q=q_mul(q,q_from(REST[CHILD[base]+s]-REST[t],off[src_child]))
        elif base=='hand': q=q_mul(q,q_from(REST['hand'+s]-REST['lowerarm'+s],off[SRC['hand'+s]]))
        G[t]=q.copy()
    G['fingers_l']=G['hand_l'].copy(); G['fingers_r']=G['hand_r'].copy()
    return G,P['Hips'][sl]*k
def yaw_turn(G,p,ang):
    q=q_ax(1,np.full(len(p),ang)); return {b:q_mul(q,g) for b,g in G.items()},q_rot(q,p)
def fk(G,p):
    W={'pelvis':p}
    for b in BN[1:]: W[b]=W[PAR[b]]+q_rot(G[PAR[b]],REST[b]-REST[PAR[b]])
    for s in('_l','_r'): W['tip'+s]=W['ball'+s]+q_rot(G['ball'+s],np.array([0,-REST['ball'+s][1]*.6,.07])); W['heel'+s]=W['foot'+s]+q_rot(G['foot'+s],np.array([0,-REST['foot'+s][1]*.9,-.05])); W['fist'+s]=W['hand'+s]+q_rot(G['hand'+s],REST['fingers'+s]-REST['hand'+s])
    W['top']=W['head']+q_rot(G['head'],np.array([0,.2,0])); return W
def feat(G,p): W=fk(G,p); return np.concatenate([W[b]-p for b in('hand_l','hand_r','foot_l','foot_r','calf_l','calf_r','head','lowerarm_l','lowerarm_r')],1)
def ground(G,p):
    """drop the body so that the lowest contact point rests on the floor"""
    W=fk(G,p); y=np.min([W[b+s][:,1] for b in('tip','heel') for s in('_l','_r')]+[W[b][:,1]-.10 for b in('pelvis','spine_03','hand_l','hand_r','head')],0); return y
def face(G,p,mode='move'):
    if mode=='move': v=p[-1]-p[0]
    else: v=q_rot(G['pelvis'],np.array([0,0,1.])).mean(0)
    a=np.arctan2(v[0],v[2]); return yaw_turn(G,p,-a)
def loop(name,lo,hi,a=0,b=None,mode='move',blend=8):
    """best repeating stretch of lo..hi seconds, seam cross-faded, travel removed"""
    G,p=retarget(name,a,b); F=feat(G,p); V=np.gradient(F,axis=0); X=np.concatenate([F,V*8],1); n=len(X); best=None
    for L in range(int(lo*60),int(hi*60)+1):
        if n-L-blend<2: break
        d=((X[L:n-blend]-X[:n-L-blend])**2).sum(1)
        v=p[L:n-blend,[0,2]]-p[:n-L-blend,[0,2]]; i=int(d.argmin())
        if best is None or d[i]<best[0]: best=(d[i],i,L)
    e,i,L=best; G={k:g[i:i+L+blend] for k,g in G.items()}; p=p[i:i+L+blend]; G,p=face(G,p,mode); vel=(p[L]-p[0])/(L/60); t=np.arange(len(p))/60; p=p-vel*t[:,None]*np.array([1,0,1]); p[:,[0,2]]-=p[:L,[0,2]].mean(0)
    dy=(p[L,1]-p[0,1]); p[:,1]-=dy*np.arange(len(p))/L; w=np.arange(blend)/blend # first frames fade in from the frames after the end
    for k in G: G[k][:blend]=slerp(G[k][L:L+blend],G[k][:blend],w)
    p[:blend]=p[L:L+blend]*(1-w[:,None])+p[:blend]*w[:,None]; G={k:np.concatenate([g[:L],g[:1]]) for k,g in G.items()}; p=np.concatenate([p[:L],p[:1]]); y=ground(G,p); p[:,1]-=np.percentile(y,10) ; print('%-10s %-7s start %.2f len %.2fs err %.4f speed %.2f'%('loop',name,(a+i)/60,L/60,e,np.hypot(vel[0],vel[2]))); return dict(G=G,p=p,loop=True,speed=float(np.hypot(vel[0],vel[2])))
def cut(name,a,b,mode='face',rate=1.0,fix=True,hold=0.0):
    """seconds a..b, faced to +z by its first frames, floor corrected, horizontal travel removed as a trend"""
    G,p=retarget(name,int(a*60),int(b*60)); q={k:g[:6] for k,g in G.items()}; v=q_rot(q['pelvis'],np.array([0,0,1.])).mean(0); G,p=yaw_turn(G,p,-np.arctan2(v[0],v[2])); p=p.copy(); p[:,[0,2]]-=p[0,[0,2]]
    if fix: p[:,[0,2]]-=np.linspace(0,1,len(p))[:,None]*p[-1,[0,2]]
    y=ground(G,p); p[:,1]-=np.percentile(y,20)
    return dict(G=G,p=p,loop=False,rate=rate)
def ease(c,ref,i0,i1):
    """blend the first i0 and last i1 frames of a one-shot into pose 0 of a reference clip"""
    n=len(c['p']); 
    for k,g in c['G'].items():
        r=ref['G'][k][:1]
        if i0: g[:i0]=slerp(np.repeat(r,i0,0),g[:i0],smooth(np.arange(i0)/i0))
        if i1: g[n-i1:]=slerp(g[n-i1:],np.repeat(r,i1,0),smooth((np.arange(i1)+1)/i1))
    r=ref['p'][0]
    if i0: w=smooth(np.arange(i0)/i0)[:,None]; c['p'][:i0]=r*(1-w)+c['p'][:i0]*w
    if i1: w=smooth((np.arange(i1)+1)/i1)[:,None]; c['p'][n-i1:]=c['p'][n-i1:]*(1-w)+r*w
    return c
def smooth(t): return t*t*(3-2*t)
def mirror(c):
    M=np.array([1,1,-1,-1]); G={}
    for b,g in c['G'].items(): o=b[:-2]+('_r' if b.endswith('_l') else '_l') if b[-2:] in('_l','_r') else b; G[o]=g*M
    return {**c,'G':G,'p':c['p']*np.array([-1,1,1])}
def out(c,fps=30):
    n=len(c['p']); rate=c.get('rate',1.0); T=(n-1)/60/rate; m=max(2,round(T*fps)); ix=np.linspace(0,n-1,m+1); i0=np.floor(ix).astype(int); i1=np.minimum(i0+1,n-1); w=ix-i0; r={}
    for b in BN:
        g=c['G'][b]; l=g if PAR[b] is None else q_mul(q_inv(c['G'][PAR[b]]),g); q=slerp(l[i0],l[i1],w)
        for k in range(1,len(q)):
            if (q[k]*q[k-1]).sum()<0: q[k]=-q[k]
        r[b]=[[round(float(v),5) for v in (x[1],x[2],x[3],x[0])] for x in q]
    p=c['p'][i0]*(1-w[:,None])+c['p'][i1]*w[:,None]-REST['pelvis']; return dict(len=round(T,4),loop=c['loop'],speed=round(c.get('speed',0),3),q=r,pos=[[round(float(v),4) for v in x] for x in p])
def sheet(items,path,cols=12,yaw=.9):
    from PIL import Image,ImageDraw; W,H=130,190; im=Image.new('RGB',(W*cols,H*len(items)),(245,245,245)); d=ImageDraw.Draw(im); q=q_ax(1,np.array([yaw]))
    for r,(nm,c) in enumerate(items):
        X=fk(c['G'],c['p']); n=len(c['p'])
        for j in range(cols):
            i=round(j*(n-1)/(cols-1)); pt=lambda b:(lambda v:(j*W+W/2+v[0]*82,r*H+H-22-v[1]*82))(q_rot(q,X[b][i:i+1])[0]); d.line([(j*W,r*H+H-22),(j*W+W,r*H+H-22)],fill=(190,190,190))
            for a,b in[(PAR[b],b) for b in BN if PAR[b]]+[('head','top'),('ball_l','tip_l'),('ball_r','tip_r'),('foot_l','heel_l'),('foot_r','heel_r')]: d.line([pt(a),pt(b)],fill=(200,40,30) if b.endswith('_l') else((30,70,200) if b.endswith('_r') else(20,20,20)),width=3)
            d.text((j*W+3,r*H+2),'%.2f'%(i/60/c.get('rate',1)),fill=(90,90,90))
        d.text((3,r*H+14),nm,fill=(0,120,0))
    im.save(path)
# ---------------------------------------------------------------- the clip list
def e(x=0,y=0,z=0): x,y,z=np.radians([x,y,z]); return q_mul(q_mul(q_ax(1,y),q_ax(0,x)),q_ax(2,z)) # Godot's YXZ order
def level(c,tilt=5.0):
    """turn neck and head so that the head's average carriage is upright (marker offsets differ per actor)"""
    u=q_rot(c['G']['head'],np.array([0,1.,0])); f=np.degrees(np.arctan2(u[:,2],u[:,1])).mean(); d=tilt-f; c['G']['neck_01']=q_mul(q_ax(0,np.full(len(u),np.radians(d*.5))),c['G']['neck_01']); c['G']['head']=q_mul(q_ax(0,np.full(len(u),np.radians(d))),c['G']['head']); return c
def aimed(c,bone,at,target=0.0):
    """turn a strike so that the limb points forwards at its peak"""
    W=fk(c['G'],c['p']); i=int(at*60); v=W[bone][i]-W['pelvis'][i]; a=np.radians(target)-np.arctan2(v[0],v[2]); c['G'],c['p']=yaw_turn(c['G'],c['p'],a); return c
def pin(c,foot):
    """keep one foot where it stands"""
    W=fk(c['G'],c['p']); d=W[foot]-W[foot][:1]; c['p'][:,[0,2]]-=d[:,[0,2]]; return c
def place(c,ref,foot,i=0):
    W=fk(c['G'],c['p'])[foot][i]; R=fk(ref['G'],ref['p'])[foot][0]; c['p'][:,[0,2]]+=(R-W)[[0,2]]; return c
def local(c,b): return q_mul(q_inv(c['G'][PAR[b]]),c['G'][b])
def override(c,**loc):
    """replace local rotations of some bones, keeping world rotations consistent"""
    L={b:local(c,b) for b in BN[1:]}; n=len(c['p'])
    for b,v in loc.items(): v=np.asarray(v); L[b]=np.tile(v,(n,1)) if v.ndim==1 else v
    G={'pelvis':c['G']['pelvis']}
    for b in BN[1:]: G[b]=q_mul(G[PAR[b]],L[b])
    return {**c,'G':G}
def copy(c): return {**c,'G':{k:g.copy() for k,g in c['G'].items()},'p':c['p'].copy()}
def pose(c,i=0): return {**c,'G':{k:np.repeat(g[i:i+1] if i>=0 else g[i:][:1],2,0) for k,g in c['G'].items()},'p':np.repeat(c['p'][i:i+1] if i>=0 else c['p'][i:][:1],2,0),'loop':False}
def chain(keys,rate=1.0):
    """[(seconds, pose clip)] blended with smooth steps"""
    T=keys[-1][0]; n=round(T*60)+1; t=np.minimum(np.arange(n)/60,T); G={b:np.zeros((n,4)) for b in BN}; p=np.zeros((n,3))
    for (t0,a),(t1,b) in zip(keys,keys[1:]):
        m=(t>=t0-1e-6)&(t<=t1+1e-6); w=smooth(np.clip((t[m]-t0)/(t1-t0),0,1))
        for k in BN: G[k][m]=slerp(np.repeat(a['G'][k][:1],m.sum(),0),np.repeat(b['G'][k][:1],m.sum(),0),w)
        p[m]=a['p'][0]*(1-w[:,None])+b['p'][0]*w[:,None]
    return dict(G=G,p=p,loop=False,rate=rate)
def curl(c,l=35,r=35): return override(c,fingers_l=e(0,0,-l),fingers_r=e(0,0,r))
def build():
    C={}; hip=REST['pelvis'][1]
    C['idle']=level(loop('139_02',3.0,6.0,mode='face',blend=20),4); C['walk']=level(loop('07_01',.9,1.3),4); C['walk_b']=level(loop('35_01',.9,1.3),5); C['walk_c']=level(loop('07_12',.7,1.2),5)
    C['run']=level(loop('16_45',.55,.9),8); C['sprint']=level(loop('127_08',.5,.8,15,None,blend=5),12); C['panic']=level(loop('127_06',.5,.8,26,None,blend=5),6)
    up=dict(clavicle_l=e(),clavicle_r=e()); hold=dict(up,upperarm_l=e(-34,-0,2),lowerarm_l=e(-62,-8),hand_l=e(),upperarm_r=e(-34,0,-2),lowerarm_r=e(-62,8),hand_r=e())
    C['walk_carry']=override(copy(C['walk_b']),**hold); C['carry']=override(copy(C['idle']),**hold)
    # fighting stance and strikes, all from the same boxer so that they join up
    pass
    f=loop('14_01',.9,1.75,int(36*60),int(39*60),mode='face',blend=14); f['G'],f['p']=yaw_turn(f['G'],f['p'],np.radians(-14)); f['G']={k:slerp(np.repeat(g[:1],len(g),0),g,np.full(len(g),.5)) for k,g in f['G'].items()}; f['p']=f['p'][:1]*.5+f['p']*.5; C['fight']=f; W=fk(f['G'],f['p']); d=(W['foot_l']-W['foot_r'])[0]; print('stance left foot ahead',d.round(2))
    B=pose(f,0)
    def strike(src,a,b,peak,bone,foot,mir=False,tail=.22,lead=.08,rate=1.0,hit=None):
        c=aimed(cut(src,a,b,fix=False),bone,peak-a,0); c=mirror(c) if mir else c; c=pin(c,foot); c=place(c,B,foot); 
        ext=round(tail*60); c['G']={k:np.concatenate([g,np.repeat(g[-1:],ext,0)]) for k,g in c['G'].items()}; c['p']=np.concatenate([c['p'],np.repeat(c['p'][-1:],ext,0)]); c=ease(c,B,round(lead*60),ext+6); c['rate']=rate; print('strike',src,'hit at %.2f of %.2f'%((peak-a)/rate,(len(c['p'])-1)/60/rate)); return level(c,8) if False else c
    C['punch_l']=strike('14_02',23.04,23.36,23.25,'fist_l','foot_r'); C['punch_r']=strike('14_02',23.30,23.62,23.50,'fist_r','foot_l'); C['hook']=strike('14_01',6.52,6.98,6.77,'fist_r','foot_l')
    C['kick']=strike('135_04',6.42,6.98,6.77,'foot_r','foot_l',rate=1.2,tail=.3); C['kick_round']=strike('135_07',.60,1.28,.98,'foot_r','foot_l',rate=1.25,tail=.32); C['kick_side']=strike('135_11',2.52,3.20,2.90,'foot_r','foot_l',rate=1.25,tail=.32)
    # hit reactions: the upper body gives way from the stance
    def bend(x,y,back):
        q=copy(B)
        for b,k in(('spine_01',.5),('spine_02',.45),('spine_03',.3),('head',.9)): q=override(q,**{b:q_mul(e(-x*k,y*k),local(q,b)[0])})
        q['p'][:,2]-=back; q['p'][:,1]-=.03; return q
    C['hit']=chain([(0,B),(.11,bend(24,26,.09)),(.45,B)]); C['hit_b']=chain([(0,B),(.11,bend(-26,-24,.05)),(.48,B)])
    # falls and getting up
    def rise(src,a,b,rate):
        c=cut(src,a,b,fix=False); fz=q_rot(c['G']['pelvis'][-6:],np.array([0,0,1.])).mean(0); c['G'],c['p']=yaw_turn(c['G'],c['p'],-np.arctan2(fz[0],fz[2])); c['p'][:,[0,2]]-=c['p'][-1,[0,2]]; y=ground(c['G'],c['p']); c['p'][:,1]-=np.where(y<0,y,y*.8); c=ease(c,C['idle'],0,40); c['rate']=rate; return c
    C['getup']=rise('140_08',1.2,5.5,2.6); C['getup_f']=rise('140_01',1.5,5.1,2.3); L=pose(C['getup'],0); F=pose(C['getup_f'],0); F['p'][:,1]-=.045
    def mid(rx,y,z,**k):
        q=override(copy(B),**k); r=np.tile(e(rx),(2,1)); q['G']={b:q_mul(r,g) for b,g in q['G'].items()}; q['p']=np.tile(np.array([0,y,z]),(2,1)); return q
    fly=mid(-42,hip-.18,-.22,thigh_l=e(-50,8),calf_l=e(46),thigh_r=e(-30,-8),calf_r=e(56),upperarm_l=e(-60,0,46),upperarm_r=e(-50,0,-50),lowerarm_l=e(-34),lowerarm_r=e(-40),spine_01=e(12),spine_02=e(10),head=e(18)); land=copy(L); land['p'][:,1]+=.0; b1=copy(L); b1['p'][:,1]+=.05
    C['knock']=chain([(0,B),(.24,fly),(.56,land),(.66,b1),(.80,land),(.95,land)]); trip=mid(44,hip-.22,.25,thigh_l=e(20),calf_l=e(40),thigh_r=e(-10),calf_r=e(50),upperarm_l=e(-110,0,20),upperarm_r=e(-104,0,-20),lowerarm_l=e(-36),lowerarm_r=e(-36),head=e(-24)); C['faceplant']=chain([(0,pose(C['sprint'],0)),(.26,trip),(.55,F),(.9,F)])
    br=copy(L); br=override(br,spine_02=q_mul(e(-2.5),local(L,'spine_02')[0])); y=chain([(0,L),(1.1,br),(2.4,L)]); y['loop']=True; C['lying']=y; br=override(copy(F),spine_02=q_mul(e(2),local(F,'spine_02')[0])); y=chain([(0,F),(1.1,br),(2.4,F)]); y['loop']=True; C['lying_f']=y
    # jumping: the physics body supplies the height, so the pelvis stays level
    def air(src,a,b,rate=1.0,h=.97):
        c=cut(src,a,b); c['p'][:,[0,2]]=0; c['p'][:,1]=hip*h; c['rate']=rate; return c
    C['jump']=air('16_05',1.08,1.50,.8); C['jump_run']=air('127_26',.50,1.12,1.0)
    A=pose(C['jump'],-1); q=chain([(0,A),(.4,override(copy(A),upperarm_l=q_mul(local(A,'upperarm_l')[0],e(0,0,22)),upperarm_r=q_mul(local(A,'upperarm_r')[0],e(0,0,-22)),thigh_l=q_mul(local(A,'thigh_l')[0],e(-10)),calf_l=q_mul(local(A,'calf_l')[0],e(14)))),(.8,A)]); q['loop']=True; C['fall']=q
    c=cut('16_05',1.62,2.2); c['p'][:,[0,2]]*=.3; C['land']=ease(c,C['idle'],0,18); C['land']['rate']=1.35
    for k in C: C[k]=curl(C[k],*((105,105) if k in('fight','punch_l','punch_r','hook','kick','kick_round','kick_side','hit','hit_b') else (45,45) if k in('run','sprint','panic') else (28,28)))
    return C
if __name__=='__main__':
    C=build(); o=HERE+'/../game/tools/mocap.json'; json.dump({k:out(c) for k,c in C.items()},open(o,'w'),separators=(',',':')); print('wrote',len(C),'clips',os.path.getsize(o)//1024,'KB')
    if len(sys.argv)>2: sheet(list(C.items()),sys.argv[2],cols=12)

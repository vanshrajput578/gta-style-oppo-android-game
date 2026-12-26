"""Cast and citizens. Uses the CC0 MakeHuman base mesh, clothes and skins through MPFB; casting, faces, tones, hair cards, cloth folds, stance, atlas and rig are made here.
blender -b -P chars.py -- name [name...]     (blender -b -P chars.py -- details writes only the shared fabric detail strip)"""
import sys,os,math,json,struct,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(line_buffering=True)
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from PIL import Image,ImageDraw
import chartex as X,charhair as H
SYS=X.MH; PK=X.CP; HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','game','assets','chars'); os.makedirs(OUT,exist_ok=True)
MAIN=('kabir','tara','joss','meher','nandini','dev','bruno')
def ch(g,age,cloth,hair,shoes,skin,tone,muscle=.5,weight=.5,height=.5,race=(.35,.5,.15),hat=None,hc=(.088,.070,.060),keep=False,brow='07',tg={},beard=0,scalp=1.0,eye=(.105,.055,.032),lash='01',fab=('canvas','denim'),inner=None,shoe=None,folds=1.0,cut=None,hl=.064): return {k:v for k,v in locals().items()}
MY=('young_caucasian_male','young_african_male',.45); MY2=('young_asian_male','young_african_male',.55); FY=('young_caucasian_female','young_african_female',.40); FY2=('young_asian_female','young_african_female',.45); MM=('middleage_caucasian_male','middleage_african_male',.45); FM=('middleage_caucasian_female','middleage_african_female',.45); MO=('old_caucasian_male','old_african_male',.45); FO=('old_caucasian_female','old_african_female',.45)
MASC={'chin/chin-width-incr':.35,'chin/chin-prominent-incr':.30,'chin/chin-bones-incr':.45,'cheek/cheek-bones-incr':.30,'cheek/cheek-volume-decr':.35,'nose/nose-scale-vert-incr':.25,'nose/nose-hump-incr':.25,'eyebrows/eyebrows-trans-down':.35,'mouth/mouth-scale-horiz-incr':.20,'neck/neck-scale-horiz-incr':.25,'eyes/eye-height2-decr':.20}
CAST=dict(
 kabir=ch(1,.50,'male_casualsuit05','crop','shoes02',MY,(.60,.42,.31),.62,.48,.56,brow='07',beard=.85,tg=dict(MASC),inner='toigo_basic_tucked_t-shirt',shoe=(.30,.27,.24)),
 tara=ch(0,.52,'male_worksuit01','ponytail01','shoes03',FY,(.63,.44,.33),.6,.46,.62,brow='03'),
 joss=ch(1,.93,'male_casualsuit03','old','shoes01',MO,(.55,.385,.29),.4,.6,.5,hat='fedora01',hc=(.62,.61,.585),brow='05',beard=1.0,hl=.076),
 meher=ch(0,.55,'female_casualsuit01','bob02','shoes06',FY,(.67,.48,.365),.45,.42,.60,brow='11'),
 nandini=ch(0,.60,'male_casualsuit01','ponytail01','shoes03',FM,(.60,.42,.315),.62,.48,.58,hat='cap',brow='04'),
 dev=ch(1,.70,'male_elegantsuit01','sidepart','shoes04',MM,(.61,.43,.32),.5,.62,.6,hc=(.24,.225,.215),hl=.070,keep=True,brow='05',beard=.35),
 bruno=ch(1,.52,'male_casualsuit04','buzz','shoes05',MY2,(.50,.345,.26),.9,.62,.66,brow='07',beard=1.0),
 cop=ch(1,.58,'male_casualsuit01','buzz','shoes03',MM,(.56,.39,.29),.6,.56,.58,hat='cap',beard=.5),
 docker=ch(1,.55,'male_worksuit01','crop','shoes03',MY2,(.47,.32,.24),.75,.55,.52,hat='hard',beard=.7),
 vendor_m=ch(1,.72,'male_casualsuit03','sidepart','shoes01',MM,(.52,.36,.265),.42,.66,.42,hc=(.26,.25,.24),beard=.6),
 vendor_f=ch(0,.66,'female_elegantsuit01','braid01','shoes04',FM,(.55,.385,.29),.42,.64,.55),
 office_m=ch(1,.56,'male_elegantsuit01','sidepart','shoes04',MY,(.62,.44,.33),.5,.5,.52,keep=True,beard=.3),
 casual_f=ch(0,.56,'female_casualsuit01','long01','shoes05',FY2,(.60,.425,.32),.46,.47,.62),
 jogger_f=ch(0,.48,'female_sportsuit01','ponytail01','shoes06',FY,(.58,.405,.30),.62,.42,.62),
 casual_m=ch(1,.54,'male_casualsuit02','messy','shoes06',MY2,(.54,.375,.28),.48,.42,.54,beard=.4),
 elder_f=ch(0,.92,'female_elegantsuit01','bob02','shoes04',FO,(.57,.40,.30),.35,.58,.48,hc=(.62,.61,.59)),
 goon=ch(1,.55,'male_casualsuit06','buzz','shoes03',MM,(.50,.345,.255),.88,.64,.70,beard=1.0))
for k,v in CAST.items(): v['id']=k
B=['pelvis','spine_01','spine_02','spine_03','neck_01','head']+[b+s for s in('_l','_r') for b in('clavicle','upperarm','lowerarm','hand','fingers','thigh','calf','foot','ball')]
PAR={'pelvis':-1,'spine_01':'pelvis','spine_02':'spine_01','spine_03':'spine_02','neck_01':'spine_03','head':'neck_01'}
for s in('_l','_r'): PAR.update({'clavicle'+s:'spine_03','upperarm'+s:'clavicle'+s,'lowerarm'+s:'upperarm'+s,'hand'+s:'lowerarm'+s,'fingers'+s:'hand'+s,'thigh'+s:'pelvis','calf'+s:'thigh'+s,'foot'+s:'calf'+s,'ball'+s:'foot'+s})
FG=[f'{f}_0{i}{s}' for s in('_l','_r') for f in('thumb','index','middle','ring','pinky') for i in(1,2,3)]; BX=B+FG # finger joints exist only while the hands are posed
def fpar(b): s=b[-2:]; i=int(b[-3]); return 'hand'+s if i==1 else b[:-3]+str(i-1)+s
def bmap(n):
    if n in BX: return n
    if n=='Root': return 'pelvis'
    if 'breast' in n: return 'spine_03'
    return None
COLL=[BX.index(b) if b in B else B.index('hand'+b[-2:] if b.startswith('thumb') else 'fingers'+b[-2:]) for b in BX]
nzr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def between(a,b,k=1.0):
    a,b=nzr(a),nzr(b); b=nzr(a*(1-k)+b*k); v=np.cross(a,b); K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+a@b)
def rot(axis,a): x,y,z=nzr(np.array(axis,float)); K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def getco(me): a=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',a); return a.reshape(-1,3)
def setco(me,co): me.vertices.foreach_set('co',np.asarray(co,np.float64).ravel()); me.update()
def weights(o):
    gn={g.index:bmap(g.name) for g in o.vertex_groups}; W=np.zeros((len(o.data.vertices),len(BX)),np.float32)
    for v in o.data.vertices:
        for g in v.groups:
            b=gn.get(g.group)
            if b: W[v.index,BX.index(b)]+=g.weight
    s=W.sum(1); W[s<1e-4]=0; W[s<1e-4,BX.index('head')]=1; return W/W.sum(1)[:,None]
def comps(me): # connected pieces of a mesh
    n=len(me.vertices); e=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2); lab=np.arange(n)
    while True:
        m=np.minimum(lab[e[:,0]],lab[e[:,1]]); q=lab.copy(); np.minimum.at(q,e[:,0],m); np.minimum.at(q,e[:,1],m); q=q[q]
        if (q==lab).all(): return lab
        lab=q
def evaluated(o,name,sub=0,hide=()):
    for m in o.modifiers: m.show_viewport=not(m.type in('SUBSURF','ARMATURE') or m.name in hide)
    if sub: m=o.modifiers.new('sub_','SUBSURF'); m.levels=sub; m.render_levels=sub
    dg=bpy.context.evaluated_depsgraph_get(); dg.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); q=bpy.data.objects.new(name,me); [q.vertex_groups.new(name=v.name) for v in o.vertex_groups]; bpy.context.scene.collection.objects.link(q); me.transform(o.matrix_world); q.modifiers.clear(); return q
def simulate(q,collider,W,P0,strength):
    """drape: the garment is grown a few percent and dropped on the body, held near its cut by soft pins. Loose trims (pockets, collars) follow the cloth below them."""
    me=q.data; co=getco(me); lab=comps(me); ids,cnt=np.unique(lab,return_counts=True); big=[i for i,c in zip(ids,cnt) if c>max(350,.05*len(co))]; main=np.isin(lab,big); print('  cloth pieces',len(ids),'simulated',len(big),main.sum(),'verts')
    if not main.any(): return
    idx=np.nonzero(main)[0]; bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.nonzero(~main)[0]],context='VERTS'); m2=bpy.data.meshes.new('sim'); bm.to_mesh(m2); bm.free(); s=bpy.data.objects.new('sim',m2); bpy.context.scene.collection.objects.link(s); c0=getco(m2)
    # borders and tight zones (waist, shoulders, cuffs) are held firmly, the rest loosely
    ed={}; [ed.__setitem__(e.key,0) for e in m2.edges]; [ed.__setitem__(k,ed[k]+1) for p in m2.polygons for k in p.edge_keys]; bv=np.zeros(len(c0),bool); [bv.__setitem__(list(k),True) for k,v in ed.items() if v==1]; kd=KDTree(max(1,bv.sum())); [kd.insert(Vector(c0[i]),j) for j,i in enumerate(np.nonzero(bv)[0])]; kd.balance(); db=np.array([kd.find(Vector(v))[2] for v in c0]) if bv.any() else np.ones(len(c0)); w=.26+.74*np.exp(-(db/.022)**2); w=np.maximum(w,X.sst(.26,.15,c0[:,2])); wz=P0['spine_01'][2]-.05; w=np.maximum(w,.75*np.exp(-((c0[:,2]-wz)/.035)**2)*(np.abs(c0[:,0])<.2)); w=np.maximum(w,.5*X.sst(P0['neck_01'][2]-.10,P0['neck_01'][2]-.02,c0[:,2])); g=s.vertex_groups.new(name='pin'); [g.add([i],float(np.clip(v,0,1)),'REPLACE') for i,v in enumerate(w)]
    cm=collider.modifiers.new('c','COLLISION'); collider.collision.thickness_outer=.0025; collider.collision.cloth_friction=8
    m=s.modifiers.new('cl','CLOTH'); t=m.settings; t.quality=6; t.mass=.35; t.tension_stiffness=22; t.compression_stiffness=9; t.shear_stiffness=8; t.bending_stiffness=.35; t.tension_damping=8; t.compression_damping=8; t.shear_damping=8; t.air_damping=2; t.vertex_group_mass='pin'; t.pin_stiffness=.9; t.shrink_min=-.034*strength; t.shrink_max=-.034*strength; m.collision_settings.collision_quality=2; m.collision_settings.distance_min=.0025; m.collision_settings.use_self_collision=False; N=34; m.point_cache.frame_start=1; m.point_cache.frame_end=N; sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=N
    t0=time.time(); [sc.frame_set(f) for f in range(1,N+1)]; dg=bpy.context.evaluated_depsgraph_get(); c1=getco(s.evaluated_get(dg).data); d=c1-c0; l=np.linalg.norm(d,axis=1); print('  drape %.1fs mean %.1f mm max %.1f mm'%(time.time()-t0,l.mean()*1000,l.max()*1000)); d*=np.minimum(1,.030/np.maximum(l,1e-6))[:,None]; d[~np.isfinite(d)]=0; out=co.copy(); out[idx]+=d
    dd=out[idx]-co[idx]; m2.update(); nn=np.empty(len(c0)*3); m2.vertices.foreach_get('normal',nn); nn=nn.reshape(-1,3); q_=(dd*nn).sum(1); dd-=nn*(np.maximum(q_-.0015,0)*.9)[:,None]; out[idx]=co[idx]+dd; d=dd
    if (~main).any():
        kd=KDTree(len(c0)); [kd.insert(Vector(v),i) for i,v in enumerate(c0)]; kd.balance()
        for i in np.unique(lab[~main]):
            v=np.nonzero(lab==i)[0]
            for j in v: near=kd.find_n(Vector(co[j]),6); ww=np.array([1/(n[2]+.004) for n in near]); out[j]+=(np.array([d[n[1]] for n in near])*ww[:,None]).sum(0)/ww.sum()
    setco(me,out); bpy.data.objects.remove(s); collider.modifiers.clear(); sc.frame_set(1)
def tri(q): # triangle soup view with shared vertices
    bm=bmesh.new(); bm.from_mesh(q.data); bmesh.ops.triangulate(bm,faces=bm.faces); bm.to_mesh(q.data); bm.free(); me=q.data; vi=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); uv=np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',uv); return vi,uv.reshape(-1,2)
def decimate(q,n):
    k=sum(len(p.vertices)-2 for p in q.data.polygons)
    if k<=n: return
    d=q.modifiers.new('d','DECIMATE'); d.ratio=n/k; dg=bpy.context.evaluated_depsgraph_get(); q.data=bpy.data.meshes.new_from_object(q.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); q.modifiers.clear()
def lathe(prof,n,sq=None): # list of (r,z): closed surface of revolution with uv
    P=[];F=[];U=[]
    for j,(r,z) in enumerate(prof):
        for i in range(n+1): a=2*math.pi*i/n; P.append((math.sin(a)*r,-math.cos(a)*r,z)); U.append((i/n,j/(len(prof)-1)))
    for j in range(len(prof)-1):
        for i in range(n): a=j*(n+1)+i; F.append((a,a+1,a+n+2,a+n+1))
    return np.array(P),F,np.array(U)
def rawmesh(name,P,F,U,bone='head'):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P],[],F); l=me.uv_layers.new(name='UVMap'); [l.data.__getitem__(k).__setattr__('uv',tuple(U[v])) for p in me.polygons for k,v in zip(p.loop_indices,p.vertices)]; q=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(q); q.vertex_groups.new(name=bone).add(list(range(len(P))),1,'REPLACE'); return q
def flat(col,r,n=64,noise=0): a=np.ones((n,n,4),np.float32); a[...,:3]=col; return dict(alb=a,nrm=np.zeros((n,n,2),np.float32),rgh=np.full((n,n),r,np.float32))
def build(name,c):
    T0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb',default_set=True)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    hero=name=='kabir'; main=name in MAIN; A=4096 if hero else 2048; AN=A if main else 1024; SS=4096 if hero else (3072 if main else 2048)
    mac=TargetService.get_default_macro_info_dict(); mac.update(gender=float(c['g']),age=c['age'],muscle=c['muscle'],weight=c['weight'],height=c['height'],proportions=.62); mac['race']=dict(asian=c['race'][0],caucasian=c['race'][1],african=c['race'][2])
    if 'cupsize' in mac: mac['cupsize']=.45; mac['firmness']=.55
    bm_=HumanService.create_human(mask_helpers=True,detailed_helpers=True,extra_vertex_groups=True,feet_on_ground=True,scale=.1,macro_detail_dict=mac)
    for k,v in c['tg'].items():
        d,t=k.split('/'); paired=d in('eyes','cheek','ears')
        for n in (['l-'+t,'r-'+t] if paired else [t]):
            p=TargetService.target_full_path(n)
            if not p: print('  no target',n); continue
            TargetService.load_target(bm_,p,weight=v,name=n)
    rig=HumanService.add_builtin_rig(bm_,'game_engine'); obs={'body':bm_}
    def add(kind,path,typ):
        f=[q for q in os.listdir(path) if q.endswith('.mhclo')][0]; o=HumanService.add_mhclo_asset(path+'/'+f,bm_,asset_type=typ,subdiv_levels=0,material_type='MAKESKIN'); obs[kind]=o
        t=[path+'/'+q for q in sorted(os.listdir(path)) if q.endswith('.png')]; return t
    pick=lambda t,*k:next((p for p in t if any(s in os.path.basename(p).lower() for s in k)),None)
    maps={}; t=add('cloth',SYS+'clothes/'+c['cloth'],'Clothes'); k=X.load(pick(t,'diffuse')); cn=4096 if hero else 2048; nm=pick(t,'normal'); nml=X.rdn(nm,cn) if nm else np.zeros((64,64,2),np.float32)
    if c['cloth'] in('male_casualsuit02','male_casualsuit04','female_casualsuit01','female_casualsuit02','female_sportsuit01'): k=X.nologo(k)
    maps['cloth']=dict(alb=k,nrm=nml,rgh=None)
    if c['inner']: t=add('inner',PK+'shirts01/clothes/'+c['inner'],'Clothes'); maps['inner']=dict(alb=X.load(pick([p for p in t if 'bump' not in p.lower() and 'norm' not in p.lower()],'.png'),1024),nrm=None,rgh=None)
    t=add('shoes',SYS+'clothes/'+c['shoes'],'Clothes'); k=X.load(pick(t,'diffuse')); nm=pick(t,'normal'); g=X.lum(k); hh=g-X.blur(g,5); maps['shoes']=dict(alb=k,nrm=X.rdn(nm,1024) if nm else X.h2n(hh*2.2,1.0),rgh=np.clip(.62-.25*X.blur(g,2),.3,.7))
    sysh=c['hair'] not in H.STYLE
    if sysh: t=add('hair',SYS+'hair/'+c['hair'],'Hair'); hairt=X.load(pick(t,'diffuse'))
    t=add('lash',SYS+'eyelashes/eyelashes'+c['lash'],'Eyelashes'); lasht=X.load([p for p in t if 'thumb' not in p][0],1024)
    add('browgeo',PK+'eyebrows01/eyebrows/mindfront_eyebrows_'+c['brow'],'Eyebrows'); add('eyes',SYS+'eyes/high-poly','Eyes'); maps['eyes']=X.eyes(c['eye'])
    if c['hat']=='fedora01': t=add('hat',SYS+'clothes/fedora01','Clothes'); k=X.load(pick(t,'diffuse'),1024); k[...,:3]*=(.8,.68,.52); maps['hat']=dict(alb=k,nrm=X.rdn(pick(t,'normal'),1024),rgh=np.full((64,64),.85,np.float32))
    # joints
    J={b.name:np.array(rig.matrix_world@b.head_local) for b in rig.data.bones}; Jt={b.name:np.array(rig.matrix_world@b.tail_local) for b in rig.data.bones}; jt={b:J[b] if b in J else np.mean([J[q] for q in J if q.split('_')[0] in('index','middle','ring','pinky') and q.endswith('01'+b[-2:])],0) for b in BX}
    for m in list(bm_.modifiers): print('  mod',m.name,m.type) if hero else None
    masks=[m.name for m in bm_.modifiers if m.type=='MASK' and 'help' not in m.name.lower()]
    Q={}; Q['full']=evaluated(bm_,'full',0,masks); Q['body']=evaluated(bm_,'body')
    for kind,o in obs.items():
        if kind!='body': Q[kind]=evaluated(o,kind,1 if kind=='cloth' and len(o.data.polygons)<5200 else 0)
    # canonical stance: arms hang down, fingers relaxed
    G={}; P0={}
    for b in BX:
        s=1 if b.endswith('_l') else -1; S=b[-2:]
        if b in B:
            pr=PAR[b]; Rp=np.eye(3) if pr==-1 else G[pr]; P0[b]=jt[b] if pr==-1 else P0[pr]+Rp@(jt[b]-jt[pr]); R=Rp
            if b.startswith('upperarm'): R=between(jt['lowerarm'+S]-jt[b],np.array([s*.16,.03,-1]))
            elif b.startswith('lowerarm'): R=between(jt['hand'+S]-jt[b],np.array([s*.05,-.16,-1]))
            elif b.startswith('hand'): R=between(jt['fingers'+S]-jt[b],np.array([s*.0,-.12,-1]))
        else:
            pr=fpar(b); Rp=G[pr]; P0[b]=P0[pr]+Rp@(jt[b]-jt[pr]); f=b.split('_')[0]; i=int(b[-3]); k=('thumb','index','middle','ring','pinky').index(f); R=Rp
            if i==1 and k: d=Rp@(Jt[f+'_03'+S]-jt[b]); m=Rp@(Jt['middle_03'+S]-jt['middle_01'+S]); d2=d.copy(); d2[1]=d[1]*.45+m[1]*.55*np.linalg.norm(d)/np.linalg.norm(m); R=between(d,d2)@Rp # close the spread
            curl=((-.16,.04,.08),(.16,.26,.16),(.22,.31,.19),(.27,.35,.21),(.32,.37,.23))[k][i-1]
            if k: R=rot((0,1,0),curl*s)@R
            else: R=rot((.15*s,.8,.55*s),curl*s*1.3)@R if i==1 else rot((0,.7,.7*s),curl*s*.8)@R
        G[b]=R
    ref=os.path.join(HERE,'rest_pose.json'); RP=json.load(open(ref)); D={}
    def pose(co,W):
        q=np.zeros_like(co)
        for i,b in enumerate(BX):
            w=W[:,i:i+1]
            if w.any(): q+=w*((co-jt[b])@G[b].T+P0[b]+D.get(b,0))
        return q
    W={k:weights(q) for k,q in Q.items()}
    if hero and False: pass
    # the skeleton is shared with the animation set: every joint is moved onto the recorded rest pose
    want={b:np.array(v) for b,v in RP[name].items()}; raw=min(pose(getco(Q[k].data),W[k])[:,2].min() for k in('shoes',)); dz=raw
    for b in BX: r=b if b in B else ('hand' if b.startswith('thumb') else 'fingers')+b[-2:]; D[b]=want[r]-P0[r]
    print('  rest pose shift mm',{b:np.round((D[b]+(0,0,raw))*1000,1).tolist() for b in('pelvis','head','hand_l')})
    for k,q in Q.items(): setco(q.data,pose(getco(q.data),W[k]))
    P0={b:want[b] for b in B}; zf=min(getco(Q[k].data)[:,2].min() for k in('shoes',)); print('  sole at %.1f mm'%(zf*1000))
    fb=getco(Q['full'].data); hj=P0['head']; ec=getco(Q['eyes'].data); el=ec[ec[:,0]>0]; hv=fb[fb[:,2]>hj[2]-.04]; mid=hv[np.abs(hv[:,0])<.012]; band=mid[(mid[:,2]<el[:,2].mean()-.012)&(mid[:,2]>el[:,2].mean()-.06)]; nose=band[band[:,1].argmin()]; eh=hv[(hv[:,0]>.055)&(np.abs(hv[:,2]-el[:,2].mean()+.01)<.03)]; ear=eh[eh[:,0].argmax()]; lm=dict(head=hj,eye=(el.min(0)+el.max(0))/2,nose=nose,mouth=nose[2]-.030,ear=ear,earx=ear[0]-.018); print('  landmarks',{k:np.round(v,3).tolist() for k,v in lm.items()})
    # drape the clothes
    if c['folds']>0: simulate(Q['cloth'],Q['full'],W['cloth'],P0,c['folds'])
    if c['inner']: # the stock shirt front goes, a plain t-shirt sits under the jacket
        me=Q['cloth'].data; lab=comps(me); co=getco(me); im=maps['cloth']['alb']; uvv=np.zeros((len(co),2)); lv=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',lv); lu=np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',lu); uvv[lv]=lu.reshape(-1,2); px=im[np.clip(((1-uvv[:,1])*len(im)).astype(int),0,len(im)-1),np.clip((uvv[:,0]*len(im)).astype(int),0,len(im)-1)]; kill=np.zeros(len(co),bool)
        for i in np.unique(lab):
            m=lab==i; cc=np.median(px[m],0); print('   piece',m.sum(),np.round(cc[:3],2),np.round(co[m].min(0),2),np.round(co[m].max(0),2))
            if X.lum(cc[None,:3])[0]<.17: kill|=m
        print('  inner shirt verts removed',kill.sum()); drop(Q['cloth'],kill); W['cloth']=weights(Q['cloth']); co=getco(Q['cloth'].data); tr=BVHTree.FromObject(Q['cloth'],bpy.context.evaluated_depsgraph_get()); ico=getco(Q['inner'].data); zl=ico[:,2].min(); zc=P0['spine_03'][2]; tz=P0['pelvis'][2]+.035; kz=np.clip((zc-ico[:,2])/(zc-zl),0,1); ico[:,2]-=kz**1.5*max(0,zl-tz); setco(Q['inner'].data,ico); Q['inner'].data.update(); nn=np.array([v.normal[:] for v in Q['inner'].data.vertices]); ax=P0['spine_02']; push=np.zeros(len(ico)); hid=np.zeros(len(ico),bool)
        for i,(p,n) in enumerate(zip(ico,nn)):
            h=tr.ray_cast(Vector(p-n*.03),Vector(n),.08)
            if h[0] is not None: g_=h[3]-.03; push[i]=min(0,g_-.006); hid[i]=p[2]<P0['neck_01'][2]-.14 and abs(p[0])>.075
        ico+=nn*np.clip(push,-.02,0)[:,None]; bt=BVHTree.FromObject(Q['full'],bpy.context.evaluated_depsgraph_get())
        for i,p in enumerate(ico):
            l_,n_,_,d_=bt.find_nearest(Vector(p)); sd=(Vector(p)-l_).dot(n_)
            if sd<.004: ico[i]=np.array(l_)+np.array(n_)*.004
        setco(Q['inner'].data,ico); nb=hid.copy(); me=Q['inner'].data
        for e in me.edges: a,b=e.vertices; nb[a]&=hid[b]; nb[b]&=hid[a]
        it=BVHTree.FromObject(Q['inner'],bpy.context.evaluated_depsgraph_get()); bme=Q['body'].data; bme.update(); bh=np.array([it.ray_cast(v.co-v.normal*.004,v.normal,.03)[0] is not None and v.co.z<hj[2]-.06 for v in bme.vertices]); b2=bh.copy()
        for e in bme.edges: a,b=e.vertices; b2[a]&=bh[b]; b2[b]&=bh[a]
        print('  skin under shirt removed',b2.sum()); drop(Q['body'],b2)
        drop(Q['inner'],nb); W['inner']=weights(Q['inner'])
    # hats that are not in the library
    top=fb[:,2].max(); 
    if c['hat'] in('cap','hard'):
        hh=hv[hv[:,2]>hj[2]+.05]; fr,bk=hh[:,1].min(),hh[:,1].max(); w=np.abs(hh[hh[:,2]>top-.09][:,0]).max()+.007; d=(bk-fr)/2+.009; cy=(fr+bk)/2+.002; y0=top-.082
        if c['hat']=='cap':
            pr=[(.965,-.004),(1.0,.0),(1.012,.010),(1.012,.030),(1.03,.034),(1.16,.052),(1.235,.070),(1.22,.080),(1.12,.088),(.80,.098),(.40,.105),(0,.107)]; P,F,U=lathe(pr,40); P[:,0]*=w; P[:,1]=P[:,1]*d+cy; k=X.sst(cy,fr,P[:,1])*X.sst(.03,.075,P[:,2]); P[:,2]+=y0+k*.022; Q['hat']=rawmesh('hat',P,F,U)
            n=24; vp=[];vu=[];vf=[]
            for j in range(5):
                for i in range(n+1): a=-1.12+2.24*i/n; o=j/4; sh=max(0,math.cos(a*1.32))**.8; vp.append((math.sin(a)*w*(1.005+.02*o),cy-math.cos(a)*d*1.005-.058*o*sh,y0+.010-.030*o*o*sh-.006*o)); vu.append((i/n,o))
            nv=len(vp); vp+=[(x,y,z-.0022) for x,y,z in vp]; vu+=vu
            for j in range(4):
                for i in range(n): a=j*(n+1)+i; vf+=[(a,a+n+1,a+n+2,a+1),(a+nv,a+1+nv,a+n+2+nv,a+n+1+nv)]
            Q['peak']=rawmesh('peak',np.array(vp),vf,np.array(vu)); W['peak']=weights(Q['peak'])
            maps['hat']=flat((.62,.50,.28),.85,256); yy=np.arange(256)[:,None]/256; maps['hat']['alb'][:,:,:3]=np.where(((1-yy>.09)&(1-yy<.31))[...,None],(.045,.04,.04),(.60,.49,.28)); maps['peak']=flat((.03,.028,.028),.28)
        else:
            pr=[(1.30,-.020),(1.33,-.018),(1.31,-.010),(1.13,-.002),(1.10,.010),(1.09,.040),(1.02,.072),(.84,.100),(.52,.118),(.22,.124),(0,.125)]; P,F,U=lathe(pr,40); a=np.arctan2(P[:,0],-P[:,1]); rib=np.exp(-(P[:,0]/.10)**2)*X.sst(.03,.09,P[:,2])*.010+np.exp(-((np.abs(P[:,0])-.42)/.10)**2)*X.sst(.04,.09,P[:,2])*.005; br=X.sst(.0,-.02,P[:,2])*np.maximum(0,np.cos(a))*.22; P[:,0]*=w; P[:,1]=P[:,1]*d*(1+br)+cy; P[:,2]+=y0+rib; Q['hat']=rawmesh('hat',P,F,U); maps['hat']=flat((.93,.60,.07),.38,256); n=X.noise(256,6,5); maps['hat']['alb'][...,:3]*=(1-.05*np.clip(n,0,2))[...,None]
        W['hat']=weights(Q['hat'])
    # body: drop the mouth cavity
    me=Q['body'].data; tr=BVHTree.FromObject(Q['body'],bpy.context.evaluated_depsgraph_get()); bm=bmesh.new(); bm.from_mesh(me); bm.normal_update(); kill=[]
    for f in bm.faces:
        q=f.calc_center_median()
        if abs(q.x)<.034 and hj[2]-.045<q.z<hj[2]+.075 and q.y<hj[1]-.02 and all(tr.ray_cast(q+f.normal*.0015,Vector(v).normalized(),.25)[0] is not None for v in((0,-1,0),(.35,-1,0),(-.35,-1,0),(0,-1,.35),(0,-1,-.35))): kill.append(f)
    print('  mouth faces removed',len(kill),'of',len(bm.faces)); bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(me); bm.free(); W['body']=weights(Q['body'])
    # skin painting on the whole body mesh, then brows drawn hair by hair
    fv,fu=tri(Q['full']); FT=fv.reshape(-1,3); fuv=fu.reshape(-1,3,2); fco=getco(Q['full'].data); sk,scalp,Pm,cov=X.skin(c,fuv,fco[FT],lm,SS); paintbrow(sk,Q['browgeo'],fco,FT,fuv,c); maps['body']=sk; print('  skin painted %.0fs'%(time.time()-T0))
    # hair
    hair=None
    if not sysh: hair=H.grow(c['hair'],fco,FT,fuv,scalp,11,1.0 if main else .62,(top-.075 if c['hat']=='hard' else top-.070 if c['hat'] else None),lm['ear']); maps['hair']=hairmap(X.strands(1024 if main else 512),c['hc'],True)
    else: maps['hair']=hairmap(hairt,c['hc'],False)
    print('  hair %.0fs'%(time.time()-T0)); la=lasht[...,3]; maps['lash']=dict(alb=np.concatenate([np.full(lasht.shape[:2]+(3,),.012,np.float32),np.clip(la*(1.35 if c['g']==0 else .8),0,1)[...,None]],-1),nrm=None,rgh=np.full((64,64),.6,np.float32))
    return finish(name,c,Q,W,maps,hair,P0,lm,A,AN,hero,main,T0)
def drop(q,mask): bm=bmesh.new(); bm.from_mesh(q.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.nonzero(mask)[0]],context='VERTS'); bm.to_mesh(q.data); bm.free()
def hairmap(t,hc,own):
    if own: g=t[...,0]
    else: g=X.lum(t); m=t[...,3]>.5; g=np.clip(.62*(g/max(g[m].mean(),.01))**.8,0,1.3)
    a=np.zeros(g.shape+(4,),np.float32); a[...,:3]=np.clip(g[...,None]*np.array(hc,np.float32)*1.55,0,1); a[...,3]=t[...,3]; s=g-X.blur(g,2); return dict(alb=a,nrm=np.stack([-np.gradient(X.blur(g,1),axis=1)*3.0,np.zeros_like(g)],-1),rgh=np.clip(.5+s*.6,.2,.8))
def paintbrow(sk,bq,co,T,uv,c):
    n=sk['alb'].shape[0]; tr=BVHTree.FromPolygons([tuple(v) for v in co],[tuple(int(i) for i in t) for t in T]); bc=getco(bq.data); P=np.zeros((len(bc),2)); 
    for i,p in enumerate(bc):
        loc,_,f,_=tr.find_nearest(Vector(p)); a,b,d=co[T[f]]; v0,v1,v2=b-a,d-a,np.array(loc)-a; d00,d01,d11,d20,d21=v0@v0,v0@v1,v1@v1,v2@v0,v2@v1; q=d00*d11-d01*d01; v=(d11*d20-d01*d21)/q; w=(d00*d21-d01*d20)/q; u=np.array([1-v-w,v,w])@uv[f]; P[i]=u[0]*n,(1-u[1])*n
    lo=np.floor(P.min(0)).astype(int)-8; hi=np.ceil(P.max(0)).astype(int)+8; k=4; im=Image.new('L',tuple((hi-lo)*k),0); dr=ImageDraw.Draw(im)
    for f in bq.data.polygons:
        q=(P[list(f.vertices)]-lo)*k
        if np.ptp(q,0).max()<n*.05*k: dr.polygon([tuple(v) for v in q],fill=235)
    m=np.asarray(im.resize(tuple(hi-lo),Image.BOX),np.float32)/255; s=np.s_[lo[1]:hi[1],lo[0]:hi[0]]; m=m[:,:]; soft=X.blur(m,3.0*n/2048)*.45; k_=np.clip(np.maximum(m*1.05,soft),0,.96)[...,None]; hc=np.array(c['hc'],np.float32)*1.0+.006; sk['alb'][s][...,:3]=sk['alb'][s][...,:3]*(1-k_)+hc*k_; sk['nrm'][s]+=X.h2n(m*1.2,1.0); sk['rgh'][s]=sk['rgh'][s]*(1-k_[...,0])+.55*k_[...,0]
def finish(name,c,Q,W,maps,hair,P0,lm,A,AN,hero,main,T0):
    k=1.0 if hero else (.80 if main else .42); BUD=dict(body=15500*k,cloth=17000*k,inner=2600*k,shoes=3100*k if hero else 2600*k,hat=2600*k,peak=800,hair=9000*k,lash=700,eyes=2400 if main else 1100); parts=[]; waist=P0['spine_01'][2]-.055; armb=[i for i,b in enumerate(B) if any(t in b for t in('arm','hand','clav','finger'))]
    for kind in('body','cloth','inner','shoes','eyes','hat','peak','lash','hair'):
        if kind=='hair' and hair is not None:
            I=hair['I']; w=np.zeros((len(hair['P']),len(B)),np.float32); w[:,B.index('head')]=1; parts.append(dict(kind='hair',own=True,co=hair['P'],W=w,vi=I.ravel(),uv=hair['U'][I.ravel()],nv=hair['N'],tv=hair['T'],sh=hair['sh'],ao=hair['ao'],T=np.arange(I.size).reshape(-1,3))); continue
        if kind not in Q: continue
        q=Q[kind]; decimate(q,int(BUD[kind])); vi,uv=tri(q); w=weights(q); w2=np.zeros((len(w),len(B)),np.float32); [w2.__setitem__((slice(None),j),w2[:,j]+w[:,i]) for i,j in enumerate(COLL)]; parts.append(dict(kind=kind,own=False,co=getco(q.data),W=w2,vi=vi,uv=uv,T=np.arange(len(vi)).reshape(-1,3)))
    # cornea and eyeball: drop the clear shell, keep the recessed iris, light it with a bulged normal
    for p in parts:
        if p['kind']!='eyes': continue
        co,vi=p['co'],p['vi']; cu=p['uv'].reshape(-1,3,2).mean(1); keep=~((cu[:,0]>.86)&(cu[:,1]<.14)); fc=co[vi].reshape(-1,3,3); keep&=np.cross(fc[:,1]-fc[:,0],fc[:,2]-fc[:,0])[:,1]<0; vi=vi.reshape(-1,3)[keep].ravel(); p['uv']=p['uv'].reshape(-1,3,2)[keep].reshape(-1,2); p['vi']=vi; p['T']=np.arange(len(vi)).reshape(-1,3); nv=np.zeros_like(co)
        for s in(-1,1):
            m=(co[:,0]*s>0); us=np.unique(vi); mm=np.zeros(len(co),bool); mm[us]=True; mm&=m; e=co[mm]; ce=np.array([(e[:,0].min()+e[:,0].max())/2,0,(e[:,2].min()+e[:,2].max())/2]); r=(e[:,2].max()-e[:,2].min())/2; ce[1]=e[:,1].max()-r; d=co[mm]-ce; n=nzr(d); rr=np.hypot(d[:,0],d[:,2])/r; bul=(rr<.47); out=n.copy(); out[bul]=nzr(np.stack([d[bul,0],-np.sqrt(np.maximum((.62*r)**2-d[bul,0]**2-d[bul,2]**2,1e-9)),d[bul,2]],1)); nv[mm]=out
        p['nv']=nv
    # garment pieces: 1 jacket or shirt, 0 trousers
    nk=P0['neck_01'][2]
    for p in parts:
        if p['kind']!='cloth': continue
        p['top']=garment(p,p['co'],p['vi'][p['T']],waist,armb,P0,name); t=maps['cloth']; k=t['alb']; n=len(k); uv=p['uv'].reshape(-1,3,2); g=p['top'][p['vi']].reshape(-1,3,1); M=X.raster(uv,g,512); cv=M[...,1]; mt=X.rs(X.spread(M,30)[...,0],n,how=Image.BILINEAR)>.5; cv=X.rs(cv,n)>.6
        rg=np.full((n,n),.82,np.float32); det=k.copy()
        if not c['keep']:
            for tp in(True,False):
                m=(mt==tp)&cv
                if m.sum()<100: continue
                lin=k[...,:3]**2.2; mean=np.median(lin[m],0); L=X.lum(lin)/X.lum(mean); ch=lin/np.maximum(mean,.004); f=.55 if tp else .30; q=np.clip((ch*f+L[...,None]*(1-f)),0,2.2); lo=X.blur(X.lum(q)*cv,60)/np.maximum(X.blur(cv.astype(np.float32),60),.05); q=q if not tp else q/np.maximum(lo,.2)[...,None]**.5; q=np.clip(q*.45,0,1)**(1/2.2); s=(mt==tp); det[...,:3][s]=q[s]
        else: rg[:]=.72
        t['alb']=det; t['rgh']=rg
    # wear on shoes
    if c['shoe'] is not None: t=maps['shoes']; g=X.lum(t['alb']); g=g/max(.05,np.median(g)); t['alb']=t['alb'].copy(); sock=0; t['alb'][...,:3]=np.clip((.35+.65*g)[...,None]*np.array(c['shoe'])*(.75+.25*t['alb'][...,:3]/np.maximum(X.lum(t['alb']),.05)[...,None]),0,1)
    if 'inner' in maps: t=maps['inner']; g=X.lum(t['alb']); g=np.clip(g/np.median(g),.6,1.25); t['alb'][...,:3]=np.clip(g[...,None]*np.array((.62,.615,.60)),0,1); t['nrm']=X.h2n(X.blur(X.noise(1024,14,3)*.9+X.noise(1024,40,4)*2.2,1),1.0); t['rgh']=np.full((64,64),.86,np.float32)
    # atlas: UV island rectangles
    dens=dict(body=1.0,cloth=.62 if not hero else .66,inner=.35,shoes=.62,hair=.55 if hair is not None else .42,lash=.22,eyes=.42,hat=.35 if c['hat']=='fedora01' else .9,peak=.6); ref=dict(body=2048,cloth=2048,inner=1024,shoes=1024,hair=1024 if hair is not None else 2048,lash=1024,eyes=1024,hat=1024 if c['hat']=='fedora01' else 256,peak=64); rects=[]
    for p in parts:
        R=ref[p['kind']]; par={}
        def find(a):
            while par.setdefault(a,a)!=a: par[a]=par[par[a]]; a=par[a]
            return a
        key=[tuple(r) for r in np.round(p['uv']*8192).astype(int)]
        for f in p['T']: a=find(key[f[0]]); [par.__setitem__(find(key[f[i]]),a) for i in(1,2)]
        grp={}; [grp.setdefault(find(key[f[0]]),[]).append(i) for i,f in enumerate(p['T'])]; hz=p['co'][p['vi'],2]; bxs=[]
        if p['kind']=='hair' and hair is not None: bxs=[[0,0,1,1,list(range(len(p['uv']))),9]]
        else:
            for g in grp.values(): l=p['T'][g].ravel(); u=p['uv'][l]; bxs.append([u[:,0].min(),u[:,1].min(),u[:,0].max(),u[:,1].max(),list(l),hz[l].mean()])
        ar=lambda b:max(b[2]-b[0],.002)*max(b[3]-b[1],.002); go=True
        while go: # merge boxes when the union is not larger than the two apart
            go=False
            for i in range(len(bxs)):
                for j in range(i+1,len(bxs)):
                    a,b=bxs[i],bxs[j]; u=[min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])]
                    if ar(u)<=(ar(a)+ar(b))*1.02: bxs[i]=u+[a[4]+b[4],max(a[5],b[5])]; bxs.pop(j); go=True; break
                if go: break
        for b in bxs:
            s=dens[p['kind']]
            if p['kind']=='body': s*=1.55 if b[5]>nk-.02 else (.95 if b[5]<P0['spine_01'][2]+.05 else .60)
            rects.append(dict(p=p,b=b,w=(b[2]-b[0])*R,h=(b[3]-b[1])*R,s=s))
    lo,hi=.2,4.0; pad=6 if hero else 4
    def pack(sc_):
        sky=np.zeros(A//4,int)
        for r in sorted(rects,key=lambda r:-(r['h']*r['s'])):
            w=int(max(4,r['w']*r['s']*sc_))+pad*2; h=int(max(4,r['h']*r['s']*sc_))+pad*2; w4=-(-w//4)
            if w>A or h>A: return False
            v=np.lib.stride_tricks.sliding_window_view(sky,w4).max(1); x=int(v.argmin()); y=int(v[x])
            if y+h>A: return False
            r['px'],r['py'],r['pw'],r['ph']=x*4,y,w,h; sky[x:x+w4]=y+h
        return True
    for _ in range(13): m=(lo+hi)/2; lo,hi=(m,hi) if pack(m) else (lo,m)
    pack(lo); fill=sum(r['pw']*r['ph'] for r in rects)/A/A; alb=np.zeros((A,A,4),np.float32); alb[...,:3]=.3; nrm=np.zeros((A,A,2),np.float32); rgh=np.full((A,A),.8,np.float32)
    def warp(t,r):
        H_,Wd=t.shape[:2]; b=r['b']; iw,ih=r['pw']-2*pad,r['ph']-2*pad; sx,sy=max(1e-6,b[2]-b[0])*Wd/iw,max(1e-6,b[3]-b[1])*H_/ih; x0,x1=b[0]*Wd-pad*sx,b[2]*Wd+pad*sx; y0,y1=(1-b[3])*H_-pad*sy,(1-b[1])*H_+pad*sy; k=max(1,int(math.ceil(min(max(sx,sy),4)))); ch=t if t.ndim==3 else t[...,None]; return np.stack([np.asarray(Image.fromarray(ch[...,i].astype(np.float32),'F').transform((r['pw']*k,r['ph']*k),Image.QUAD,(x0,y0,x0,y1,x1,y1,x1,y0),Image.BICUBIC if k==1 else Image.BILINEAR).resize((r['pw'],r['ph']),Image.BOX),np.float32) for i in range(ch.shape[2])],-1)
    for r in rects:
        m=maps[r['p']['kind']]; s=np.s_[r['py']:r['py']+r['ph'],r['px']:r['px']+r['pw']]; alb[s]=warp(m['alb'],r)
        if m['nrm'] is not None: nrm[s]=warp(m['nrm'],r)
        if m['rgh'] is not None: rgh[s]=warp(m['rgh'],r)[...,0]
        b=r['b']; l=np.array(b[4]); u=r['p']['uv'][l]; r['p'].setdefault('nuv',np.zeros_like(r['p']['uv']))[l]=np.stack([(r['px']+pad+(u[:,0]-b[0])/max(1e-6,b[2]-b[0])*(r['pw']-2*pad))/A,(r['py']+pad+(b[3]-u[:,1])/max(1e-6,b[3]-b[1])*(r['ph']-2*pad))/A],1)
    # surfaces
    print('  atlas %.0fs'%(time.time()-T0))
    fabl=lambda s:X.DET.index(s); S=[]; solid=('body','cloth','inner','shoes','eyes','hat','peak')
    for p in parts:
        co,vi=p['co'],p['vi']; T=p['T']; e1=co[vi[T[:,1]]]-co[vi[T[:,0]]]; e2=co[vi[T[:,2]]]-co[vi[T[:,0]]]; fn=np.cross(e1,e2); key=np.unique(np.round(co*20000).astype(int),axis=0,return_inverse=True)[1].ravel(); acc=np.zeros((key.max()+1,3)); [np.add.at(acc,key[vi[T[:,i]]],fn) for i in range(3)]; vn=p.get('nv'); vn=nzr(acc[key]) if vn is None else vn
        u=p['nuv']; d1=u[T[:,1]]-u[T[:,0]]; d2=u[T[:,2]]-u[T[:,0]]; det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det=np.where(np.abs(det)<1e-12,1e-12,det); tu=(e1*d2[:,1:]-e2*d1[:,1:])/det[:,None]; tv=(e2*d1[:,:1]-e1*d2[:,:1])/det[:,None]; tu=nzr(tu); tv=nzr(tv)
        # metric detail coordinates: one repeat of a fabric tile covers 5.5 cm (skin 3 cm)
        a3=np.linalg.norm(fn,axis=1)/2; r_=p['uv']; q1=r_[T[:,1]]-r_[T[:,0]]; q2=r_[T[:,2]]-r_[T[:,0]]; au=np.abs(q1[:,0]*q2[:,1]-q2[:,0]*q1[:,1])/2; ok=au>1e-10; dk=math.sqrt(a3[ok].sum()/max(au[ok].sum(),1e-9)); tile=dict(body=.030,cloth=.052,inner=.060,shoes=.050,hat=.060).get(p['kind'],.05); duv=np.stack([p['uv'][:,0],1-p['uv'][:,1]],1)*dk/tile
        uk=np.concatenate([vi[:,None],np.round(p['nuv']*32768).astype(int)],1); _,ix,inv=np.unique(uk,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); v=vi[ix]; tan=np.zeros((len(ix),3)); bit=np.zeros((len(ix),3)); [np.add.at(tan,inv[T[:,i]],tu*a3[:,None]) for i in range(3)]; [np.add.at(bit,inv[T[:,i]],tv*a3[:,None]) for i in range(3)]; N=vn[v]
        if p['kind'] in('hair','lash'):
            tn=p['tv'][v] if 'tv' in p else -bit # strand direction, root to tip
            if p['kind']=='hair' and 'tv' not in p: cc=P0['head']+(0,.01,.09); nn=nzr(co-cc); N=nzr(vn*.45+nn*.55)[v]
            tn=nzr(tn-N*(tn*N).sum(1)[:,None]); sg=np.ones(len(tn))
        else: tn=nzr(tan-N*(tan*N).sum(1)[:,None]); sg=np.where((np.cross(N,tn)*(-bit)).sum(1)>=0,1.0,-1.0)
        pid=dict(body=0,eyes=.2,cloth=.4,inner=.4,shoes=.6,hat=.8,peak=.8,hair=1,lash=.5)[p['kind']]; n=len(v); tp=p['top'][v] if 'top' in p else np.zeros(n); lay=np.full(n,fabl({'body':'skin','inner':'jersey','shoes':'leather','eyes':'rubber','hat':'canvas' if c['hat']=='cap' else 'rubber','peak':'leather'}.get(p['kind'],'rubber')),float)
        if p['kind']=='cloth': lay=np.where(tp>.5,fabl(c['fab'][0]),fabl(c['fab'][1])).astype(float)
        if p['kind']=='hat' and c['hat']=='fedora01': lay[:]=fabl('wool')
        C=np.stack([np.full(n,pid),tp,np.full(n,1.0 if p['kind']=='cloth' and not c['keep'] else 0.0),lay/8],1)
        if p['kind']=='hair': C=np.stack([np.full(n,1.0),p['sh'][v]*.8 if 'sh' in p else np.full(n,.8),p['ao'][v] if 'ao' in p else np.ones(n),np.ones(n)],1)
        if p['kind']=='lash': C=np.stack([np.full(n,.5),np.full(n,.8),np.ones(n),np.ones(n)],1)
        w=p['W'][v]; o4=np.argsort(-w,1)[:,:4]; w4=np.take_along_axis(w,o4,1); w4/=w4.sum(1)[:,None]; S.append(dict(kind=p['kind'],P=co[v],N=N,TG=np.concatenate([tn,sg[:,None]],1),U=p['nuv'][ix],U2=duv[ix],C=C,BI=o4,BW=w4,I=inv.reshape(-1,3)))
    cf='/tmp/claude-0/s/131544729742/scratchpad/people/ao_%s.npy'%name; ao=np.load(cf) if os.environ.get('FAST') and os.path.exists(cf) else bakeao([s for s in S if s['kind'] in solid],1536 if hero else 1024,32); ao=ao.astype(np.float32)
    np.save(cf,ao.astype(np.float16)) if not os.environ.get('FAST') else 0; print('  ao baked %.0fs'%(time.time()-T0)); nx=np.clip(nrm*.5+.5,0,1); ao=np.clip(X.rs(ao,A) if len(ao)!=A else ao,0,1); N4=np.concatenate([nx,rgh[...,None],ao[...,None]],-1); fin=1 if hero else 0
    alb[...,:3]+=np.random.default_rng(1).normal(0,.004,(A,A,1)); Image.fromarray((np.clip(alb,0,1)*255+.5).astype(np.uint8),'RGBA').save(OUT+'/%s.png'%name,compress_level=2); (lambda im:im if AN==A else im.resize((AN,AN),Image.BOX))(Image.fromarray((np.clip(N4,0,1)*255+.5).astype(np.uint8),'RGBA')).save(OUT+'/%s_n.png'%name,compress_level=2)
    cv=lambda a:np.stack([a[:,0],a[:,2],-a[:,1]]+([a[:,3]] if a.shape[1]==4 else []),1) # y up, facing +z
    with open(OUT+'/%s.bin'%name,'wb') as f:
        f.write(struct.pack('<II',len(B),2))
        for b in B: q=P0[b]; f.write(struct.pack('<i3f',-1 if PAR[b]==-1 else B.index(PAR[b]),q[0],q[2],-q[1]))
        for grp in(solid,('hair','lash')):
            o=0; M={k:[] for k in('P','N','TG','U','U2','C','BI','BW','I')}
            for s in S:
                if s['kind'] in grp: [M[k].append(s[k]+(o if k=='I' else 0)) for k in M]; o+=len(s['P'])
            M={k:np.concatenate(v) for k,v in M.items()}; f.write(struct.pack('<II',len(M['P']),M['I'].size)); [f.write(a.astype(t).tobytes()) for a,t in((cv(M['P']),np.float32),(cv(M['N']),np.float32),(cv(M['TG']),np.float32),(M['U'],np.float32),(M['U2'],np.float32),(M['C'],np.float32),(M['BI'],np.int32),(M['BW'],np.float32),(M['I'][:,::-1],np.int32))]
    print('CHAR',name,'height %.2f'%max(s['P'][:,2].max() for s in S),{s['kind']:len(s['I']) for s in S},'total',sum(len(s['I']) for s in S),'atlas',A,'scale %.2f fill %.2f'%(lo,fill),'%.0fs'%(time.time()-T0))
def bakeao(S,n,spp):
    P=np.concatenate([s['P'] for s in S]); o=np.cumsum([0]+[len(s['P']) for s in S]); I=np.concatenate([s['I']+k for s,k in zip(S,o)]); U=np.concatenate([s['U'] for s in S]); me=bpy.data.meshes.new('ao'); me.from_pydata([tuple(p) for p in P],[],[tuple(int(k) for k in t) for t in I]); [setattr(p,'use_smooth',True) for p in me.polygons]; l=me.uv_layers.new(name='u'); lv=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',lv); uv=U[lv].copy(); uv[:,1]=1-uv[:,1]; l.data.foreach_set('uv',uv.ravel()); q=bpy.data.objects.new('ao',me); sc=bpy.context.scene; [bpy.data.objects.remove(x) for x in list(bpy.data.objects) if x is not q]; sc.collection.objects.link(q); g=bpy.data.meshes.new('g'); g.from_pydata([(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[],[(0,1,2,3)]); sc.collection.objects.link(bpy.data.objects.new('g',g))
    im=bpy.data.images.new('ao',n,n,float_buffer=True); im.generated_color=(1,1,1,1); m=bpy.data.materials.new('m'); m.use_nodes=True; nd=m.node_tree.nodes.new('ShaderNodeTexImage'); nd.image=im; m.node_tree.nodes.active=nd; me.materials.append(m); sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=spp; sc.render.threads_mode='FIXED'; sc.render.threads=2; w=bpy.data.worlds.new('w'); sc.world=w; w.light_settings.distance=.35; bpy.context.view_layer.objects.active=q; [x.select_set(x is q) for x in bpy.data.objects]; bpy.ops.object.bake(type='AO',margin=6,use_clear=False); a=np.empty(n*n*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(n,n,4)[::-1,:,0]; return X.blur(a,.8)
def garment(p,co,F,waist,armb,P0,name): # 1 for jacket or shirt, 0 for trousers: decided per sewn piece, by height only where one piece covers both
    lab=np.arange(len(co))
    while True:
        m=lab[F].min(1); n=lab.copy(); [np.minimum.at(n,F[:,i],m) for i in range(3)]; n=n[n]
        if (n==lab).all(): break
        lab=n
    by=((co[:,2]>waist)|(p['W'][:,armb].sum(1)>.4)).astype(float); out=by.copy(); used=np.unique(F); ks=[]
    for k in np.unique(lab[used]):
        q=used[lab[used]==k]; lo,hi=co[q,2].min(),co[q,2].max()
        if hi<P0['spine_02'][2]+.02: out[q]=0.0; ks.append('trousers')
        elif lo>P0['thigh_l'][2]-.28: out[q]=1.0; ks.append('top')
        else: ks.append('one-piece')
    print('  garment',name,{k:ks.count(k) for k in set(ks)}); return out
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['details']+list(CAST)
    for n in args:
        if n=='details': X.details(OUT+'/detail.png'); continue
        build(n,CAST[n])

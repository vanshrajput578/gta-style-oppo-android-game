"""16 facade modules (3.6 x 3.2 m) modelled in 3D and baked with Cycles. blender -b -P facades.py"""
import bpy, math, random, os, numpy as np
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game','assets','tex'); W,H=3.6,3.2; R=1024; SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'src_tex')
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.pixel_filter_type="BLACKMAN_HARRIS"; sc.cycles.use_denoising=False
rnd=random.Random(5); MATS={}
WALL,DET,GLASS=1.0,.5,0.0
def mat(name,c,rough=.8,kind=DET,noise=.12,scale=3,streak=0):
    if name in MATS: return name
    m=bpy.data.materials.new(name); MATS[name]=(m,c,rough,kind,noise,scale,streak); return name
ox=oz=0
def box(x0,x1,z0,z1,d,m,y=0,bev=.012):
    """d = how far it sticks out of the wall (negative = recess floor)"""
    y1=-(y+d); y0=y1+max(.02,abs(d))+.02; me=bpy.data.meshes.new('b')
    v=[(ox+x,y_,oz+z) for x in(x0,x1) for y_ in(y1,y0) for z in(z0,z1)]
    me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4)]); o=bpy.data.objects.new('b',me); sc.collection.objects.link(o)
    me.materials.append(MATS[m][0])
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=min(bev,.4*min(x1-x0,z1-z0)); b.segments=2
    return o
def poly(pts,d,m,depth=.05):
    me=bpy.data.meshes.new('p'); n=len(pts); v=[(ox+x,-d,oz+z) for x,z in pts]+[(ox+x,-d+depth,oz+z) for x,z in pts]
    f=[tuple(range(n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]; me.from_pydata(v,[],f); me.update(); o=bpy.data.objects.new('p',me); sc.collection.objects.link(o); me.materials.append(MATS[m][0]); return o
def cyl(x,z,r,d,m,l=.1,ax='y',n=16):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=l,vertices=n,location=(ox+x,-d,oz+z),rotation=(math.pi/2,0,0) if ax=='y' else ((0,0,0) if ax=='z' else (0,math.pi/2,0))); bpy.context.object.data.materials.append(MATS[m][0])
def wall(m,hx0=None,hx1=None,hz0=None,hz1=None):
    if hx0 is None: return box(0,W,0,H,0,m,bev=0)
    for a in((0,W,0,hz0),(0,W,hz1,H),(0,hx0,hz0,hz1),(hx1,W,hz0,hz1)):
        if a[1]>a[0] and a[3]>a[2]: box(*a,0,m,bev=0).scale=(1,1,1)
def glass(x0,x1,z0,z1,d=-.22,m='glass',cur=True):
    box(x0,x1,z0,z1,d,m,bev=0)
    if cur: box(x0,x0+(x1-x0)*.22,z0,z1,d+.004,'curtain',bev=0); box(x1-(x1-x0)*.2,x1,z0,z1,d+.004,'curtain',bev=0)
def frame(x0,x1,z0,z1,nx=2,nz=1,m='frame',d=-.12,t=.05):
    for i in range(nx+1): x=x0+(x1-x0)*i/nx; box(max(x0,x-t/2),min(x1,x+t/2),z0,z1,d,m)
    for i in range(nz+1): z=z0+(z1-z0)*i/nz; box(x0,x1,max(z0,z-t/2),min(z1,z+t/2),d,m)
mat('plaster',(.80,.78,.74),.88,WALL,.16,2,.25); mat('trim',(.78,.76,.72),.8,DET,.12,4,.15); mat('conc',(.46,.45,.43),.85,DET,.2,3,.3); mat('concw',(.62,.61,.58),.85,WALL,.18,3,.3)
mat('glass',(.045,.06,.07),.07,GLASS,.05,1); mat('glassb',(.05,.09,.12),.05,GLASS,.05,1); mat('curtain',(.40,.33,.25),.3,GLASS,.10,14,.12); mat('frame',(.16,.15,.14),.45); mat('white',(.74,.73,.70),.5); mat('alu',(.50,.52,.54),.32)
mat('wood',(.26,.15,.08),.6,DET,.4,14); mat('green',(.07,.20,.16),.6,DET,.25,10); mat('iron',(.06,.06,.065),.5); mat('shutter',(.10,.24,.36),.45,DET,.3,5,.35); mat('brick',(.48,.22,.15),.88,WALL,.3,18); mat('metal',(.52,.56,.58),.45,WALL,.25,3,.5)
mat('dark',(.02,.02,.022),.9); mat('ac',(.70,.70,.67),.5,DET,.15,6,.3); mat('pipe',(.35,.34,.32),.6); mat('stone',(.55,.47,.37),.85,WALL,.25,6,.25); mat('sign',(.55,.12,.07),.5)
def m0(): 
    wall('plaster',1.0,2.6,.95,2.45); glass(1.0,2.6,.95,2.45); frame(1.0,2.6,.95,2.45,3,1,'white'); box(.88,2.72,.84,.95,.09,'trim'); box(.8,2.8,2.5,2.6,.42,'conc')
    for i in range(9): box(1.08+i*.18,1.10+i*.18,.95,2.45,.0,'iron',bev=0)
    for z in(1.3,1.7,2.1): box(1.0,2.6,z,z+.025,.0,'iron',bev=0)
    box(0,W,0,.12,.05,'trim')
def m1():
    wall('plaster',.6,3.0,.0,2.4); box(0,.6,0,0.01,0,'plaster'); glass(.62,1.75,.05,2.4,cur=False); frame(.6,1.75,.02,2.4,2,3,'wood'); glass(1.95,3.0,.9,2.4); frame(1.95,3.0,.9,2.4,2,1,'wood'); box(1.75,1.95,0,2.4,0,'plaster',bev=0); box(1.95,3.0,0,.9,0,'plaster',bev=0); box(.5,3.1,2.45,2.55,.25,'conc')
def m2():
    box(0,W,0,H,-.12,'glassb',bev=0); 
    for i in range(4): box(i*1.2-.03,i*1.2+.03,0,H,.05,'alu')
    box(0,W,0,.05,.06,'alu'); box(0,W,.75,.80,.02,'alu'); box(0,W,0.05,.75,-.09,'frame',bev=0)
def m3():
    box(0,W,0,1.0,0,'concw',bev=0); box(0,W,2.6,H,0,'concw',bev=0); glass(0,W,1.0,2.6,-.3); frame(0,W,1.0,2.6,4,1,'alu',-.2); box(0,W,.92,1.02,.12,'concw'); box(0,W,2.58,2.66,.06,'concw')
def arch(cx,z0,w,h,n=18): 
    r=w/2; return [(cx-r,z0),(cx+r,z0)]+[(cx+r*math.cos(a*math.pi/n),z0+h-r+r*math.sin(a*math.pi/n)) for a in range(n+1)]
def m4():
    box(0,W,0,H,0,'plaster',bev=0); poly(arch(1.8,.7,1.75,2.15),.07,'trim'); poly(arch(1.8,.8,1.45,1.9),.075,'glass',.02); 
    for s in(-1,1):
        x=1.8+s*.36
        box(x-.35,x+.35,.82,1.95,.10,'green')
        for k in range(12): box(x-.28,x+.28,.9+k*.085,.945+k*.085,.125,'green',bev=.008)
    box(1.77,1.83,.8,2.65,.10,'white'); box(.8,2.8,.6,.72,.16,'trim'); box(0,W,2.98,3.12,.14,'trim'); box(0,W,2.9,2.98,.08,'trim'); box(1.7,1.9,2.72,2.95,.13,'trim')
def m5():
    for i in range(24): box(i*.15,i*.15+.075,0,H,.03,'metal',bev=.02)
    box(0,W,0,H,0,'metal',bev=0); box(.5,3.1,2.05,2.85,.05,'frame'); box(.56,3.04,2.1,2.8,.055,'glass',bev=0); 
    for i in range(1,6): box(.5+i*.433-.02,.5+i*.433+.02,2.05,2.85,.08,'frame')
    box(.5,3.1,2.43,2.47,.08,'frame')
def m6():
    wall('plaster',.35,2.7,.12,2.75); glass(.35,2.7,.12,2.75,-.2); frame(.35,2.7,.12,2.75,2,1,'alu',-.1,.07); box(2.85,3.4,.12,2.75,.05,'wood')
    for k in range(20): box(2.9,3.35,.2+k*.127,.26+k*.127,.08,'wood',bev=.01)
    box(0,W,2.95,H,.12,'trim')
def m7():
    wall('plaster',.7,2.9,1.0,2.35); glass(.7,2.9,1.0,2.35); frame(.7,2.9,1.0,2.35,4,2,'white')
    box(0,W,2.42,2.54,.45,'trim',bev=.04)
    for z in(.35,.5,.65): box(0,W,z,z+.06,.05,'trim',bev=.02)
    box(.62,.7,1.0,2.35,.06,'trim'); box(2.9,2.98,1.0,2.35,.06,'trim')
def shelf(x0,x1,z0,z1,d):
    n=max(3,int((z1-z0)/.38))
    for k in range(n):
        z=z0+k*(z1-z0)/n; box(x0,x1,z,z+.03,d+.1,'wood',bev=0); x=x0+.03
        while x<x1-.1:
            w=rnd.uniform(.07,.2); h=rnd.uniform(.14,.3); c=rnd.choice([(.6,.1,.06),(.7,.45,.08),(.1,.32,.45),(.12,.38,.16),(.7,.65,.55),(.45,.12,.3)]); nm='g%d%d%d'%tuple(int(v*20) for v in c); mat(nm,c,.35); box(x,x+w,z+.03,z+.03+h,d+.06+rnd.uniform(0,.05),nm,bev=.01); x+=w+.015
def m8():
    wall('plaster',.12,3.48,.15,2.6); box(.12,3.48,.15,2.6,-.5,'dark',bev=0); shelf(.2,2.1,.5,2.4,-.5); box(.2,2.15,.15,2.55,-.16,'glass',bev=0).hide_render=True
    frame(.12,2.2,.15,2.6,2,1,'alu',-.05,.07); box(2.35,3.3,.15,2.35,-.12,'glass',bev=0); frame(2.3,3.35,.15,2.4,1,1,'wood',-.05,.1); box(3.12,3.17,1.0,1.4,.02,'alu'); box(0,W,2.68,3.1,.16,'sign'); box(0,W,0,.15,.06,'conc')
def m9():
    box(0,W,0,H,0,'plaster',bev=0); box(.1,3.5,2.6,3.05,.14,'sign')
    for k in range(31): box(.25,3.35,.05+k*.08,.115+k*.08,.03,'shutter',bev=.02)
    box(.15,.25,0,2.6,.1,'frame'); box(3.35,3.45,0,2.6,.1,'frame'); box(1.6,2.0,.1,.2,.08,'alu')
def m10():
    wall('plaster',.12,3.48,.0,2.55); box(.12,3.48,0,2.55,-.9,'dark',bev=0); shelf(.2,3.4,.9,2.5,-.9); box(.15,3.45,0,.95,-.12,'wood')
    for i in range(7): c=rnd.choice([(.75,.35,.05),(.6,.08,.05),(.2,.4,.08),(.75,.6,.12)]); nm='h%d%d'%(int(c[0]*20),int(c[1]*20)); mat(nm,c,.6); 
    for i in range(26): bpy.ops.mesh.primitive_uv_sphere_add(radius=.075,segments=12,ring_count=8,location=(ox+.3+(i%13)*.24,.02-.06*(i//13),oz+1.0+.1*(i//13))); bpy.context.object.data.materials.append(MATS[rnd.choice(['h150' if 'h150' in MATS else 'sign','sign','g1410' if 'g1410' in MATS else 'wood'])][0])
    box(0,W,2.62,3.1,.12,'sign')
def m11():
    box(0,W,0,H,0,'brick',bev=0); poly(arch(1.8,.6,2.3,2.2),.05,'trim'); poly(arch(1.8,.72,2.05,1.95),.06,'glass',.02)
    for i in range(1,6): box(.78+i*.342-.018,.78+i*.342+.018,.72,2.6-abs(i-3)*.09,.08,'iron',bev=0)
    for z in(1.1,1.5,1.9,2.25): box(.8,2.8,z,z+.035,.08,'iron',bev=0)
    box(.55,3.05,.5,.62,.12,'conc'); box(0,W,3.05,3.17,.08,'conc')
def m12():
    box(0,W,0,H,0,'plaster',bev=0); cyl(.35,1.6,.055,.08,'pipe',H,'z'); cyl(.55,1.6,.035,.06,'pipe',H,'z'); box(1.7,2.7,.7,1.4,.35,'ac',bev=.03); cyl(2.05,1.05,.27,.36,'dark',.02); cyl(2.05,1.05,.05,.38,'ac',.03)
    for k in range(7): box(1.78+k*.09,1.795+k*.09,.78,1.32,.365,'ac',bev=0)
    box(1.75,2.4,2.1,2.6,.02,'frame'); box(1.8,2.35,2.15,2.55,.025,'glass',bev=0); box(2.2,2.24,1.4,2.1,.03,'pipe')
def m13():
    box(0,W,0,H,-.3,'glassb',bev=0); box(0,.35,0,H,.12,'stone',bev=.03); box(3.25,W,0,H,.12,'stone',bev=.03); frame(.35,3.25,0,2.5,4,1,'alu',-.2,.06); box(.35,3.25,2.5,2.7,-.05,'alu'); box(0,W,3.0,H,.2,'stone')
    for x in(1.72,1.88): box(x-.015,x+.015,.8,1.6,-.1,'alu')
def m14():
    wall('concw',.5,3.1,.8,2.5); glass(.5,3.1,.8,2.5); frame(.5,3.1,.8,2.5,3,1,'white')
    for x in(.0,1.75,3.5): box(max(0,x),min(W,x+.12),0,H,.32,'concw')
    box(0,W,2.6,2.72,.3,'concw')
def m15():
    box(0,W,0,H,0,'stone',bev=0); box(.75,2.85,.55,.75,.35,'stone',bev=.03); box(.8,2.8,.75,2.3,.12,'stone',bev=.02); box(.7,2.9,2.3,2.42,.45,'stone',bev=.04); box(.9,2.7,2.42,2.52,.3,'stone',bev=.04); box(1.2,2.4,2.52,2.62,.18,'stone',bev=.04)
    for cx in(1.15,1.8,2.45): poly(arch(cx,.95,.5,1.2),.13,'glass',.02); poly([(cx-.29,.93),(cx-.25,.93),(cx-.25,1.95),(cx-.29,1.95)],.17,'wood'); poly([(cx+.29,.93),(cx+.25,.93),(cx+.25,1.95),(cx+.29,1.95)],.17,'wood')
    for i in range(16): box(.85+i*.122,.90+i*.122,.80,.93,.2,'wood',bev=.01)
    for x in(.95,1.8,2.65): poly([(x-.07,.55),(x+.07,.55),(x+.04,.2),(x-.04,.2)],.25,'stone',.25)
    box(0,W,2.95,3.08,.12,'stone',bev=.03)
for i,f in enumerate([m0,m1,m2,m3,m4,m5,m6,m7,m8,m9,m10,m11,m12,m13,m14,m15]): ox=(i%4)*W; oz=(3-i//4)*H; f()
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=W*4; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(W*2,-10,H*2); co.rotation_euler=(math.pi/2,0,0); sc.camera=co
sc.render.resolution_x=R*4; sc.render.resolution_y=R*4; sc.render.pixel_aspect_x=1; sc.render.pixel_aspect_y=H/W if False else 1; sc.render.pixel_aspect_x=W/H
cam.sensor_fit='HORIZONTAL'
sc.view_settings.view_transform='Raw'; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'; sc.world=bpy.data.worlds.new('w')
# photoscanned surfaces (Poly Haven, CC0); repeats divide the 3.6 x 3.2 m module so that neighbouring modules join up
SCAN=dict(plaster=('painted_plaster_wall',2,2,1.6),trim=('painted_plaster_wall',2,2,1.2),conc=('dirty_concrete',1,1,1.1),concw=('dirty_concrete',1,1,1.0),brick=('brick_wall_006',2,2,1.0),stone=('plastered_wall_03',1,1,1.6),wood=('weathered_planks',4,4,1.0),green=('weathered_planks',5,3,.6),metal=('worn_corrugated_iron',2,2,1.0),shutter=('plastered_wall_03',1,1,1.4),ac=('plastered_wall_03',1,1,1.0),pipe=('dirty_concrete',1,1,1.0),sign=('plastered_wall_03',1,1,.8))
IM={}
def img(n,m):
    if (n,m) not in IM: im=bpy.data.images.load(os.path.join(SRC,'%s_%s.jpg'%(n,m))); im.colorspace_settings.name='sRGB' if m=='Diffuse' else 'Non-Color'; a=np.empty(im.size[0]*im.size[1]*4,np.float32); im.pixels.foreach_get(a); IM[(n,m)]=(im,a.reshape(-1,4)[:,:3].mean(0))
    return IM[(n,m)]
def setup(mode):
    for k,(m,c,r,kind,ns,scl,st) in MATS.items():
        m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; o=N('ShaderNodeOutputMaterial'); e=N('ShaderNodeEmission'); nt.links.new(e.outputs[0],o.inputs[0]); L=nt.links.new; sn=SCAN.get(k); g=N('ShaderNodeNewGeometry')
        def tex(kind_):
            sx=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],sx.inputs[0]); cx=N('ShaderNodeCombineXYZ')
            for i,(src,rep,size) in enumerate((('X',sn[1],W),('Z',sn[2],H))): mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=rep/size; L(sx.outputs[src],mu.inputs[0]); L(mu.outputs[0],cx.inputs[i])
            t=N('ShaderNodeTexImage'); t.image=img(sn[0],kind_)[0]; L(cx.outputs[0],t.inputs[0]); return t.outputs[0]
        if mode=='col':
            n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scl; n.inputs['Detail'].default_value=6; mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,.25 if st else 1); L(g.outputs['Position'],mp.inputs[0]); L(mp.outputs[0],n.inputs['Vector'])
            f=.35 if sn else 1.0; mr=N('ShaderNodeMapRange'); mr.inputs[1].default_value=.25; mr.inputs[2].default_value=.75; mr.inputs[3].default_value=1-(ns+st)*f; mr.inputs[4].default_value=1+ns*.6*f; L(n.outputs[0],mr.inputs[0]); v=N('ShaderNodeVectorMath'); v.operation='SCALE'; L(mr.outputs[0],v.inputs['Scale']); L(v.outputs[0],e.inputs[0])
            if sn: # scan divided by its own mean, times the module colour
                avg=[max(.02,((x+.055)/1.055)**2.4) for x in img(sn[0],'Diffuse')[1]]; q=N('ShaderNodeVectorMath'); q.operation='MULTIPLY'; q.inputs[1].default_value=[sn[3]*a/b for a,b in zip(c,avg)]; L(tex('Diffuse'),q.inputs[0]); ad=N('ShaderNodeVectorMath'); ad.operation='ADD'; ad.inputs[1].default_value=[a*(1-sn[3]) for a in c]; L(q.outputs[0],ad.inputs[0]); mx=N('ShaderNodeVectorMath'); mx.operation='MAXIMUM'; mx.inputs[1].default_value=[a*.12 for a in c]; L(ad.outputs[0],mx.inputs[0]); L(mx.outputs[0],v.inputs[0])
            else: v.inputs[0].default_value=c
        elif mode=='nrm':
            if sn: # add the scan's slope (x right, z up) to faces that look at the camera
                a=N('ShaderNodeVectorMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=(2,2,0); a.inputs[2].default_value=(-1,-1,0); L(tex('nor_gl'),a.inputs[0]); sx=N('ShaderNodeSeparateXYZ'); L(a.outputs[0],sx.inputs[0]); cx=N('ShaderNodeCombineXYZ'); L(sx.outputs[0],cx.inputs[0]); L(sx.outputs[1],cx.inputs[2]); ad=N('ShaderNodeVectorMath'); ad.operation='ADD'; L(cx.outputs[0],ad.inputs[0]); L(g.outputs['Normal'],ad.inputs[1]); nn=N('ShaderNodeVectorMath'); nn.operation='NORMALIZE'; L(ad.outputs[0],nn.inputs[0]); L(nn.outputs[0],e.inputs[0])
            else: L(g.outputs['Normal'],e.inputs[0])
        else:
            a=N('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value=.55; a.samples=8; cm=N('ShaderNodeCombineColor'); cm.inputs[0].default_value=r; cm.inputs[1].default_value=kind; L(a.outputs['AO'],cm.inputs[2]); L(cm.outputs[0],e.inputs[0])
            if sn and k not in('shutter',): mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=r/max(.2,img(sn[0],'Rough')[1][0]); mu.use_clamp=True; L(tex('Rough'),mu.inputs[0]); L(mu.outputs[0],cm.inputs[0])
def shot(mode):
    setup(mode); p=f'/tmp/claude-0/s/131544729742/scratchpad/fac_{mode}.exr'; sc.render.filepath=p; (mode!='col' and os.environ.get('REUSE') and os.path.exists(p)) or bpy.ops.render.render(write_still=True); im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'; a=np.empty(R*4*R*4*4,np.float32); im.pixels.foreach_get(a); return a.reshape(R*4,R*4,4)
c=shot('col'); n=shot('nrm'); x=shot('msk')
def srgb(c): c=np.clip(c,0,1); return np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def save(name,a):
    im=bpy.data.images.new(name,R*4,R*4,alpha=True); im.alpha_mode='CHANNEL_PACKED'; im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(np.clip(a,0,1).astype(np.float32).ravel()); im.filepath_raw=os.path.join(OUT,name+'.png'); im.file_format='PNG'; im.save()
ao=x[...,2]; save('fac_albedo',np.dstack([srgb(c[...,:3]*(.55+.45*ao[...,None])),x[...,1]])); save('fac_nrm',np.dstack([n[...,0]*.5+.5,n[...,2]*.5+.5,x[...,0],ao]))

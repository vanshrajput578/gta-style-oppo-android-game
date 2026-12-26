"""App icon for Monsoon Mile: the game's own red hatchback on a wet road at dusk.
  blender -b --factory-startup -t 2 -P icon.py [-- --draft] [-- --post]
Two Cycles passes (scene without the car seen directly, and the car alone on alpha) become the adaptive icon layers;
the square icons are the central 72/108 of those same layers, so every size shows the same picture.
--draft renders small with few samples and writes only previews; --post reuses the last passes and redoes the 2D step."""
import sys,os,math,struct,zlib,random,tempfile
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..'); DRAFT='--draft' in sys.argv; POST='--post' in sys.argv
WORK=os.environ.get('ICON_WORK') or os.path.join(tempfile.gettempdir(),'monsoon_icon'); os.makedirs(WORK,exist_ok=True)
N=768 if DRAFT else 1152; SAMPLES=24 if DRAFT else 110
INK,AMBER,TEAL=[tuple(int(h[i:i+2],16)/255 for i in(0,2,4)) for h in('090F14','FFB03C','5CCCB8')]
lin=lambda c:tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)
rnd=random.Random(7)

# ------------------------------------------------------------------ scene
def mat(name,col=(0,0,0),rough=.5,metal=0,coat=0,emit=None,power=0,trans=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.03; I['Transmission Weight'].default_value=trans
    if emit: I['Emission Color'].default_value=(*emit,1); I['Emission Strength'].default_value=power
    return m
def load_vehicle(name):
    parts={}
    with open(os.path.join(ROOT,'game','assets','models','vehicles.bin'),'rb') as f:
        for _ in range(struct.unpack('<I',f.read(4))[0]):
            n=f.read(struct.unpack('<I',f.read(4))[0]).decode(); nv,ni=struct.unpack('<II',f.read(8)); a=np.frombuffer(f.read(nv*56),np.float32); i=np.frombuffer(f.read(ni*4),np.int32)
            if n.startswith(name+':'): parts[n.split(':')[1]]=(a[:nv*3].reshape(-1,3),a[nv*12:nv*14].reshape(-1,2)[:,0].astype(int),i.reshape(-1,3))
    return parts
def link(name,me,mats):
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); [me.materials.append(m) for m in mats]; return o
def vehicle_obj(name,part,mats,smooth=.6,bevel=0):
    P,K,T=part; me=bpy.data.meshes.new(name); me.from_pydata([(p[0],-p[2],p[1]) for p in P.tolist()],[],T[:,::-1].tolist()); me.polygons.foreach_set('material_index',K[T[:,0]])
    o=link(name,me,mats); me.polygons.foreach_set('material_index',K[T[:,0]]); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0006)
    for f in bm.faces: f.smooth=True
    for e in bm.edges: e.smooth=len(e.link_faces)==2 and e.calc_face_angle(0)<smooth
    bm.to_mesh(me); bm.free(); return o
def cube(name,c,s,m,rot=0,bev=0):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=s,verts=bm.verts)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=3,affect='EDGES',profile=.5)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=link(name,me,[m]); o.location=c; o.rotation_euler=(0,rot,0); return o
def lathe(name,c,prof,m,n=40):
    v=[(r*math.cos(a),r*math.sin(a),z) for r,z in prof for a in np.arange(n)*2*math.pi/n]; f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n)]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); o=link(name,me,[m]); o.location=c; me.shade_smooth(); return o
def area(name,loc,to,size,col,power,shape=None):
    d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.color=col; d.shape='RECTANGLE'; d.size,d.size_y=size; o=bpy.data.objects.new(name,d); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.collection.objects.link(o); o.visible_camera=False; return o

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    # --- car, straight from the game's exported model
    lamp=mat('lamp',(1,.9,.7),.2,emit=(1,.80,.46),power=26); black=mat('black',(.008,.009,.010),.35)
    glass=mat('glass',(.004,.012,.015),.04); glass.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.22
    M=[mat('paint',(.56,.004,.008),.24,coat=.6),glass,mat('chrome',(.75,.77,.8),.12,1),black,lamp,mat('tail',(.5,.01,.01),.3),mat('ind',(1,.30,.02),.3,emit=(1,.26,.02),power=3),mat('cloth',(.02,.02,.02),.8),mat('tyre',(.012,.012,.013),.55),mat('plate',(.55,.55,.50),.4)]
    M+=[black]*2+[M[0],mat('alloy',(.62,.65,.68),.22,1),black,black]
    # headlamp: dark housing, two round projectors and a light bar, drawn from the lamp's own position
    t=lamp.node_tree; b=t.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value=(1,.72,.34,1); b.inputs['Base Color'].default_value=(.05,.05,.05,1)
    def mth(op,a,c=0,d=0):
        q=t.nodes.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,c,d)): (t.links.new(v,q.inputs[i]) if hasattr(v,'links') else setattr(q.inputs[i],'default_value',v)) if i<len(q.inputs) else None
        return q.outputs[0]
    tc=t.nodes.new('ShaderNodeTexCoord'); sp=t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Object'],sp.inputs[0]); ax=mth('ABSOLUTE',sp.outputs[0]); zz=sp.outputs[2]; tot=.35
    for lx,lz,lr in((.485,.632,.050),(.612,.648,.050)): rr=mth('SQRT',mth('ADD',mth('POWER',mth('SUBTRACT',ax,lx),2),mth('POWER',mth('SUBTRACT',zz,lz),2))); tot=mth('ADD',tot,mth('MULTIPLY',mth('LESS_THAN',rr,lr),60))
    base=mth('ADD',.572,mth('MULTIPLY',mth('SUBTRACT',ax,.40),.1)); tot=mth('ADD',tot,mth('MULTIPLY',mth('LESS_THAN',zz,base),14)); t.links.new(tot,b.inputs['Emission Strength'])
    car=bpy.data.objects.new('car',None); sc.collection.objects.link(car); V=load_vehicle('hatch'); objs=[vehicle_obj('body',V['body'],M),vehicle_obj('trim',V['trim'],M)]
    for x in(-.725,.725):
        for z in(1.22,-1.20): o=vehicle_obj('wheel',V['wheel'],M); o.location=(x*1.015,-z,.31); o.rotation_euler=(.35,0,(0 if x>0 else math.pi)+(-.0 if z>0 else 0)); o.scale=(1.1,1.06,1.06); objs.append(o)
    for o in objs: o.parent=car
    car.scale=(1.03,.90,1.03)
    # --- wet road
    bpy.ops.mesh.primitive_plane_add(size=400); road=bpy.context.object; m=mat('road',(.012,.015,.018),.3); road.data.materials.append(m); t=m.node_tree; b=t.nodes['Principled BSDF']; n=t.nodes.new
    tc=n('ShaderNodeTexCoord'); a=n('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=.55; a.inputs['Detail'].default_value=5; g=n('ShaderNodeTexNoise'); g.inputs['Scale'].default_value=38; g.inputs['Detail'].default_value=4
    r=n('ShaderNodeMapRange'); r.inputs[1].default_value=.40; r.inputs[2].default_value=.62; r.inputs[3].default_value=.05; r.inputs[4].default_value=.26; bu=n('ShaderNodeBump'); bu.inputs['Distance'].default_value=.02; bu.inputs['Strength'].default_value=.22
    for q in(a,g): t.links.new(tc.outputs['Object'],q.inputs['Vector'])
    t.links.new(a.outputs['Fac'],r.inputs[0]); t.links.new(r.outputs[0],b.inputs['Roughness']); t.links.new(g.outputs['Fac'],bu.inputs['Height']); t.links.new(bu.outputs[0],b.inputs['Normal']); b.inputs['IOR'].default_value=1.7
    # --- dusk backdrop: amber horizon to teal to ink
    CY=70; bpy.ops.mesh.primitive_plane_add(size=1,location=(0,CY,30),rotation=(math.pi/2,0,0)); sky=bpy.context.object; sky.scale=(260,80,1); m=bpy.data.materials.new('sky'); m.use_nodes=True; sky.data.materials.append(m); t=m.node_tree; t.nodes.clear(); n=t.nodes.new
    geo=n('ShaderNodeNewGeometry'); sep=n('ShaderNodeSeparateXYZ'); t.links.new(geo.outputs['Position'],sep.inputs[0]); mr=n('ShaderNodeMapRange'); mr.inputs[1].default_value=0; mr.inputs[2].default_value=22; t.links.new(sep.outputs[2],mr.inputs[0]); ramp=n('ShaderNodeValToRGB'); t.links.new(mr.outputs[0],ramp.inputs[0]); e=ramp.color_ramp.elements
    stops=[(0,(1.0,.42,.10)),(.17,(.95,.33,.09)),(.34,(.30,.24,.17)),(.52,(.055,.20,.20)),(.78,(.018,.085,.100)),(1,(.007,.026,.036))]
    e[0].position,e[0].color=0,(*stops[0][1],1); e[1].position,e[1].color=1,(*stops[-1][1],1)
    for p,c in stops[1:-1]: k=e.new(p); k.color=(*c,1)
    tc=n('ShaderNodeTexCoord'); mp=n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(260/24,80/15,1); mp.inputs['Location'].default_value=(-.05,27/15,0); t.links.new(tc.outputs['Object'],mp.inputs[0]); gr=n('ShaderNodeTexGradient'); gr.gradient_type='QUADRATIC_SPHERE'; t.links.new(mp.outputs[0],gr.inputs[0]); mx=n('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='ADD'; mx.inputs[0].default_value=1; gl=n('ShaderNodeMix'); gl.data_type='RGBA'; gl.inputs[6].default_value=(0,0,0,1); gl.inputs[7].default_value=(1.5,.66,.17,1); t.links.new(gr.outputs[0],gl.inputs[0]); t.links.new(ramp.outputs[0],mx.inputs[6]); t.links.new(gl.outputs[2],mx.inputs[7])
    em=n('ShaderNodeEmission'); em.inputs[1].default_value=1.0; out=n('ShaderNodeOutputMaterial'); t.links.new(mx.outputs[2],em.inputs[0]); t.links.new(em.outputs[0],out.inputs[0])
    # --- simplified skyline of the port: domed gate tower, blocks, one gantry crane
    def hazy(name,lo,hi,h):
        """silhouette that melts into the lit mist near the water"""
        m=mat(name,(0,0,0),1,power=1); t=m.node_tree; n=t.nodes.new; g=n('ShaderNodeNewGeometry'); q=n('ShaderNodeSeparateXYZ'); r=n('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=0; r.inputs[2].default_value=h; x=n('ShaderNodeMix'); x.data_type='RGBA'; x.inputs[6].default_value=(*lo,1); x.inputs[7].default_value=(*hi,1)
        t.links.new(g.outputs['Position'],q.inputs[0]); t.links.new(q.outputs[2],r.inputs[0]); t.links.new(r.outputs[0],x.inputs[0]); b=t.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value=1; b.inputs['Specular IOR Level'].default_value=0; t.links.new(x.outputs[2],b.inputs['Emission Color']); return m
    far=hazy('far',(.62,.235,.075),(.095,.105,.085),9); near=hazy('near',(.17,.085,.045),(.008,.026,.032),5.5); win=mat('win',(0,0,0),1,emit=lin(AMBER),power=1.7); winT=mat('winT',(0,0,0),1,emit=lin(TEAL),power=1.0); sil=[]
    def block(x,w,h,m,y,lit=0):
        sil.append(cube('b',(x,y,h/2),(w,2,h),m)); cols=max(2,round(w/.95)); sil.append(cube('b',(x+w*.18,y,h+.25),(w*.3,1,.6),m))
        for i in range(cols):
            for j in range(int((h-1.6)/1.15)):
                if lit and rnd.random()<lit: sil.append(cube('w',(x+(i-(cols-1)/2)*w/cols,y-1.05,h-.8-j*1.15),(w/cols*.5,.05,.62),win if rnd.random()<.85 else winT))
    for x,w,h in((-24,5,7),(-18.5,4,9),(-13.2,3.6,6),(-5.4,3.4,7.6),(-1.6,3,5.2),(2.4,3.4,8.6),(5.6,2.6,5.6),(14.4,3.4,7.4),(18.6,4,5.8),(23,4,8.4)): block(x,w,h,far,62)
    for x,w,h in((-22,4,5),(-17.4,3.6,6.6),(-13.4,3,4.6),(-3.4,3,5.6),(.2,2.8,7.0),(3.5,2.8,5.0),(14.8,3,6.4),(18.6,3.4,4.6),(22.6,3.6,6)): block(x,w,h,near,56,.5)
    def tower(x,y,s,m):
        sil.append(cube('t',(x,y,7*s),(3.6*s,2,14*s),m)); sil.append(cube('t',(x,y,14.1*s),(4.8*s,2.4,.6*s),m)); sil.append(cube('t',(x,y,6.6*s),(4.6*s,2.3,.5*s),m))
        for q in(-1.5,-.5,.5,1.5): sil.append(cube('t',(x+q*s,y,15.3*s),(.36*s,.8,2*s),m))
        sil.append(cube('t',(x,y,16.5*s),(4.4*s,2.4,.45*s),m)); sil.append(lathe('dome',(x,y,16.6*s),[(1.75*s,0),(2.05*s,.5*s),(2.05*s,1.1*s),(1.65*s,1.9*s),(.95*s,2.6*s),(.3*s,3.05*s),(.12*s,3.4*s),(.10*s,4.6*s),(.001,4.7*s)],m)); sil.append(cube('w',(x,y-1.3,10.6*s),(1.7*s,.1,1.9*s),win))
        for q in(-2.1,2.1): sil.append(lathe('dome',(x+q*s,y,14.3*s),[(.42*s,0),(.42*s,1*s),(.55*s,1.1*s),(.42*s,1.6*s),(.05*s,2.1*s),(.001,2.6*s)],m,20))
    tower(-8.4,54,.50,near)
    def bar(p,q,w,m,y): p,q=Vector((p[0],y,p[1])),Vector((q[0],y,q[1])); d=q-p; o=cube('bar',(p+q)/2,(w,.6,d.length),m); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); sil.append(o)
    cx=9.1; k=.44  # quay gantry crane
    for p,q,w in(((-3,0),(-2.4,17),.9),((3,0),(2.4,17),.9),((-2.7,8),(2.7,8),.7),((-2.7,8),(2.4,17),.5),((-13,17),(8,17),1.15),((0,17),(0,23.5),.8),((0,23.3),(-12,17.2),.42),((0,23.3),(7.5,17.2),.42),((-8.5,17),(-8.5,12.5),.28)): bar((cx+p[0]*k,p[1]*k),(cx+q[0]*k,q[1]*k),w*k,near,52)
    sil.append(cube('cont',(cx-8.5*k,52,11.6*k),(4.4*k,1,2.1*k),mat('cont',(0,0,0),1,emit=(.02,.20,.17),power=1)))
    sil.append(cube('quay',(0,53,.2),(260,1,.4),near))
    # --- light
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.30,.34,1); w.node_tree.nodes['Background'].inputs[1].default_value=.16
    T=(0,0,.7); area('key',(-4.5,-5.5,4.6),T,(3.2,2.2),(1,.95,.90),330); area('teal',(6.5,-2.2,2.8),T,(1.6,4.5),(.30,1,.88),520); area('top',(0,.6,5.2),T,(2.2,4.2),(.62,.92,1),190); area('rim',(-1.3,5.8,3.3),T,(2.6,1.0),(1,.36,.06),230).visible_glossy=False; area('screen',(1.2,-7,7.5),T,(7,2.2),(.40,.95,.95),260); area('rim2',(4.0,5.0,3.2),T,(2.5,1.4),(1,.55,.18),520)
    for x in(-.57,.57):
        d=bpy.data.lights.new('beam','SPOT'); d.energy=420; d.color=(1,.74,.38); d.spot_size=1.25; d.spot_blend=.9; d.shadow_soft_size=.06; o=bpy.data.objects.new('beam',d); o.location=(x,-1.90,.66); o.rotation_euler=(Vector((x*1.5,-5.2,-.25))-o.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
    # --- camera: the canvas is 108 units wide, launchers and the square icons show the middle 72
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; az=math.radians(33); D=9.2; aim=Vector((.03,-.05,.66)); cam.location=(-math.sin(az)*D,-math.cos(az)*D,1.12); cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=36/(2*math.tan(math.radians(17.05))); cam.data.shift_y=.03
    # skyline group faces the camera axis
    piv=Matrix.Rotation(-az,4,'Z'); bpy.context.view_layer.update()
    for o in sil+[sky]: o.matrix_world=piv@o.matrix_world
    return sc,objs,[o for o in sc.objects if o.type=='MESH' and o not in objs]

def render():
    sc,car,rest=build(); r=sc.render; r.engine='CYCLES'; c=sc.cycles; c.samples=SAMPLES; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.use_denoising=True; c.max_bounces=6; c.sample_clamp_indirect=6; c.caustics_reflective=False; c.caustics_refractive=False; r.resolution_x=r.resolution_y=N; r.film_transparent=True; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='32'
    for nm,hide in(('bg',car),('fg',rest)):
        for o in car+rest: o.visible_camera=o not in hide
        r.filepath=os.path.join(WORK,nm+'.exr'); bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------ 2D finish (numpy only)
def load(nm):
    im=bpy.data.images.load(os.path.join(WORK,nm+'.exr')); im.colorspace_settings.name='Non-Color'; w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); return a.reshape(h,w,4)[::-1].astype(np.float64)
def blur(a,s):
    n=a.shape[0]; p=min(n//2,int(4*s)); b=np.pad(a,((p,p),(p,p))+((0,0),)*(a.ndim-2)); f=[np.fft.fftfreq(b.shape[0]),np.fft.rfftfreq(b.shape[1])]; g=np.exp(-2*(math.pi*s)**2*(f[0][:,None]**2+f[1][None]**2)); g=g[...,None] if a.ndim==3 else g
    return np.fft.irfft2(np.fft.rfft2(b,axes=(0,1))*g,s=b.shape[:2],axes=(0,1))[p:p+n,p:p+n]
def tone(x,ex=1.0):
    x=np.maximum(x*ex,0); m=x.max(-1,keepdims=True)+1e-9; k=.62; s=np.where(m<k,m,k+(1-k)*(1-np.exp(-(m-k)/(1-k)))); y=x*s/m; y=y+(1-y)*np.clip((m-1.6)/14,0,.85)  # hot cores go towards white
    y=np.clip(y,0,1); return np.where(y<=.0031308,y*12.92,1.055*y**(1/2.4)-.055)
def grade(y,con,sat):
    y=y+con*(y*y*(3-2*y)-y); g=(y@np.array([.25,.65,.10]))[...,None]; return np.clip(g+(y-g)*sat,0,1)
def over(top,bot):
    a=top[...,3:]; b=bot[...,3:]; o=a+b*(1-a); return np.concatenate([(top[...,:3]*a+bot[...,:3]*b*(1-a))/np.maximum(o,1e-6),o],-1)
def layer(col,a): return np.concatenate([np.broadcast_to(np.asarray(col,float),a.shape+(3,)),np.clip(a,0,1)[...,None]],-1)
def rain(n,seed,count,len_,wid,amax,sharp):
    """slanted streaks, sizes in canvas fractions"""
    R=np.random.default_rng(seed); A=np.zeros((n,n)); d=np.array([-.20,.98]); q=np.array([.98,.20])
    for _ in range(count):
        c=R.random(2)*1.1-.05; L=len_*R.uniform(.55,1.25); W=wid*R.uniform(.6,1.2); al=amax*R.uniform(.35,1); x0,x1=[int(np.clip((c[0]+s*(L*.25+W*3))*n,0,n)) for s in(-1,1)]; y0,y1=[int(np.clip((c[1]+s*(L*.55+W))*n,0,n)) for s in(-1,1)]
        if x1<=x0 or y1<=y0: continue
        Y,X=np.mgrid[y0:y1,x0:x1]; X=(X+.5)/n-c[0]; Y=(Y+.5)/n-c[1]; u=(X*d[0]+Y*d[1])/L+.5; v=np.abs(X*q[0]+Y*q[1])/W; A[y0:y1,x0:x1]=np.maximum(A[y0:y1,x0:x1],al*np.clip(u,0,1)**1.2*(u<1)*np.clip((1-u)*14,0,1)*np.exp(-(v*1.6)**sharp))
    return A
def shrink(a,n):
    """Lanczos-3 resize on premultiplied RGBA"""
    a=a.copy(); a[...,:3]*=a[...,3:]
    for ax in(0,1):
        m=a.shape[ax]; r=m/n; c=(np.arange(n)+.5)*r-.5; i=np.arange(m); x=(i[None]-c[:,None])/max(r,1); W=np.sinc(x)*np.sinc(x/3)*(np.abs(x)<3); W/=W.sum(1,keepdims=True); a=np.moveaxis(np.tensordot(W,a,(1,ax)),0,ax)
    al=np.clip(a[...,3:],0,1); return np.concatenate([np.clip(a[...,:3]/np.maximum(al,1e-4),0,1),al],-1)
def png(path,a,alpha):
    a=(np.clip(a if alpha else a[...,:3],0,1)*255+.5).astype(np.uint8)
    if alpha: a[a[...,3]==0]=0
    h,w,c=a.shape; b=a.astype(np.int16); up=np.concatenate([b[:1]*0,b[:-1]]); lf=np.concatenate([b[:,:1]*0,b[:,:-1]],1); ul=np.concatenate([lf[:1]*0,lf[:-1]]); p=up+lf-ul; pa,pb,pc=abs(p-lf),abs(p-up),abs(p-ul); pr=np.where((pa<=pb)&(pa<=pc),lf,np.where(pb<=pc,up,ul)); res=((b-pr)&255).astype(np.uint8).reshape(h,-1)
    raw=np.concatenate([np.full((h,1),4,np.uint8),res],1).tobytes(); ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)); os.makedirs(os.path.dirname(path),exist_ok=True)
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6 if alpha else 2,0,0,0))+ch(b'sRGB',b'\0')+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b''))
def finish():
    bg,fg=load('bg'),load('fg'); n=bg.shape[0]; Y,X=(np.mgrid[0:n,0:n]+.5)/n
    al=np.clip(fg[...,3],0,1); F=fg[...,:3]/np.maximum(fg[...,3:],1e-4)
    hot=np.clip((fg[...,0]-5)/12,0,1); print('lamp centre/extent check',[(round(float(v.min()),3),round(float(v.max()),3)) for v in(X[al>.5],Y[al>.5])],'radius from centre',round(float(np.hypot(X-.5,Y-.5)[al>.5].max()*108),1),'dp of 33')
    B=bg[...,:3]; B=B+.10*blur(np.minimum(B,3),.012*n)
    back=np.concatenate([grade(tone(B,1.15),.40,1.12),np.ones((n,n,1))],-1); vg=np.clip((np.hypot((X-.5)*.95,(Y-.47))-.20)/.36,0,1)**1.4*.62; back[...,:3]=back[...,:3]*(1-vg[...,None])+np.array(INK)*vg[...,None]  # ink towards the edges
    back=over(layer((.72,.93,.92),rain(n,3,170,.14,.0019,.40,2)),back)
    front=np.concatenate([grade(tone(F,1.45),.45,1.10),al[...,None]],-1)
    front=over(layer((.86,.97,.96),rain(n,11,26,.17,.0027,.50,2)*np.clip((.56-np.abs(Y-.42)),0,1)),front)
    g=.25*blur(hot,.010*n)+3.2*blur(hot,.030*n)+7.5*blur(hot,.065*n); g=1-np.exp(-g); core=1-np.exp(-2.6*blur(hot,.003*n)); front=over(layer((1,.72,.32),g*.85),front); front=over(layer((1,.95,.82),core),front)
    front[...,3]=np.where(front[...,3]<.004,0,front[...,3])
    full=over(front,back); k=n//6; crop=full[k:n-k,k:n-k]
    if DRAFT: png(os.path.join(WORK,'draft.png'),crop,False); png(os.path.join(WORK,'draft_canvas.png'),full,False); return
    png(os.path.join(ROOT,'oppo_market_upload','icon_512x512.png'),shrink(crop,512),False); png(os.path.join(ROOT,'game','assets','ui','icon.png'),shrink(crop,256),False)
    res=os.path.join(ROOT,'android','app','src','main','res')
    for d,s in dict(mdpi=1,hdpi=1.5,xhdpi=2,xxhdpi=3,xxxhdpi=4).items():
        p=os.path.join(res,'mipmap-'+d); png(p+'/ic_launcher.png',shrink(crop,int(48*s)),False); png(p+'/ic_launcher_background.png',shrink(back,int(108*s)),False); png(p+'/ic_launcher_foreground.png',shrink(front,int(108*s)),True)
    p=os.path.join(res,'mipmap-anydpi-v26'); os.makedirs(p,exist_ok=True); open(p+'/ic_launcher.xml','w').write('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@mipmap/ic_launcher_background" />\n    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n</adaptive-icon>\n')
if not POST: render()
finish()

class_name World extends Node3D
# Varsha Bay: city meshes, plants, light, weather, water and reflections.
signal loaded
var city:Dictionary; var hour:=17.2; var day:=1; var time_scale:=60.0 # one game day = 24 real minutes
var rain:=0.0; var rain_target:=0.0; var wet:=0.0; var wind:=0.5; var cover:=0.45; var cover_target:=0.45; var flash:=0.0; var storm:=false
var sun:DirectionalLight3D; var env:Environment; var sky_mat:ShaderMaterial; var ibl_mat:ShaderMaterial; var ibl_t:=0.0; var sea:MeshInstance3D; var lake:MeshInstance3D; var rvp:SubViewport; var rcam:Camera3D; var rainmm:MultiMeshInstance3D; var rain_mat:ShaderMaterial
var heights:PackedFloat32Array; var mats:Array=[]; var quality:=2; var night:=0.0; var signal_heads:MultiMeshInstance3D; var gates:Array=[]; var gate_open:=0.0; var cam_override:Camera3D; var weather_t:=60.0; var weather_locked:=false; var beam:MeshInstance3D
var fog_mul:=1.0; var lights_near:Array=[]; var progress:=0.0
const LAYER_REFL=2
func v(c:Color)->Vector3: return Vector3(c.r,c.g,c.b)
func gset(n:String,v): RenderingServer.global_shader_parameter_set(n,v)
func _ready(): process_priority=100
func load_city():
	city=JSON.parse_string(FileAccess.get_file_as_string("res://world/city.json")); heights=FileAccess.get_file_as_bytes("res://world/height.dat").to_float32_array(); var n=0; var t=Time.get_ticks_msec()
	for f in city.files:
		var r=load("res://world/"+f[1])
		if f[0]=="col":
			var b=StaticBody3D.new(); var c=CollisionShape3D.new(); c.shape=r; b.add_child(c); b.collision_layer=1; add_child(b)
		else:
			var m=MeshInstance3D.new(); m.mesh=r; m.gi_mode=GeometryInstance3D.GI_MODE_DISABLED; m.layers=1 if f[0]=="base" else LAYER_REFL|1; m.set_meta("kind",f[0]); m.add_to_group("citymesh"); add_child(m)
			match f[0]:
				"det": m.visibility_range_end=150.0; m.visibility_range_end_margin=10.0; m.layers=1
				"sign": m.visibility_range_end=330.0; m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				"base": m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON if int(f[1].split("_")[2])<=-3 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n+=1; progress=0.8*n/city.files.size()
		if Time.get_ticks_msec()-t>40: await get_tree().process_frame; t=Time.get_ticks_msec()
	build_solids(); build_props(); await get_tree().process_frame; build_sky(); build_water(); build_rain(); progress=1.0; apply_quality(quality); set_env(0.0,true); loaded.emit()
func build_solids():
	var b=StaticBody3D.new(); b.collision_layer=1; b.name="Solids"
	for s in city.solids:
		var pts=PackedVector3Array()
		for p in s.p: pts.append(Vector3(p[0],s.y-0.5,p[1])); pts.append(Vector3(p[0],s.y+s.h,p[1]))
		var c=CollisionShape3D.new(); var sh=ConvexPolygonShape3D.new(); sh.points=pts; c.shape=sh; b.add_child(c)
	add_child(b)
	var lim=StaticBody3D.new(); lim.collision_layer=1
	for w in [[Vector3(-1,0,0),-1040.0],[Vector3(1,0,0),-1040.0],[Vector3(0,0,1),-960.0],[Vector3(0,0,-1),-720.0]]: var c=CollisionShape3D.new(); var p=WorldBoundaryShape3D.new(); p.plane=Plane(w[0],w[1]); c.shape=p; lim.add_child(c)
	add_child(lim)
const PROP={"raintree":[70.0,420.0],"gulmohar":[70.0,420.0],"palm":[80.0,420.0],"bush":[45.0,150.0],"lamp":[230.0,0.0],"promlamp":[160.0,0.0],"signal":[170.0,0.0],"bench":[80.0,0.0],"bin":[70.0,0.0],"box":[90.0,0.0],"planter":[80.0,0.0],"stall0":[140.0,0.0],"stall1":[140.0,0.0],"stall2":[140.0,0.0],"tetrapod":[190.0,0.0],"rock":[260.0,0.0],"boat":[600.0,0.0]}
func mm(mesh:Mesh,xf:Array,parent:Node=self)->MultiMeshInstance3D:
	var m=MultiMesh.new(); m.transform_format=MultiMesh.TRANSFORM_3D; m.mesh=mesh; m.instance_count=xf.size()
	for i in xf.size(): m.set_instance_transform(i,xf[i])
	var n=MultiMeshInstance3D.new(); n.multimesh=m; parent.add_child(n); return n
func build_props():
	for k in city.inst:
		if k=="_gate":
			for g in city.inst[k]: var mi=MeshInstance3D.new(); mi.mesh=load("res://world/prop_gate.res"); mi.position=Vector3(g[0],0.2,g[2]); mi.rotation.y=g[3]; add_child(mi); gates.append(mi)
			continue
		var cells={}; var cs=100.0 if k in ["raintree","gulmohar","palm","bush"] else 200.0
		for q in city.inst[k]:
			var key=Vector2i(floori(q[0]/cs),floori(q[2]/cs))
			if not cells.has(key): cells[key]=[]
			cells[key].append(Transform3D(Basis(Vector3.UP,q[3]).scaled(Vector3.ONE*q[4]),Vector3(q[0],q[1],q[2])))
		var near=load("res://world/prop_%s.res"%k); var far=load("res://world/prop_%s_far.res"%k) if PROP[k][1]>0 else null
		for c in cells: # centre each batch so visibility ranges measure from the batch
			var o=Vector3((c.x+0.5)*cs,0,(c.y+0.5)*cs); var xf=cells[c].map(func(t): return Transform3D(t.basis,t.origin-o)); var n=mm(near,xf); n.position=o; n.set_meta("range",PROP[k][0]+cs*0.5); n.visibility_range_end=PROP[k][0]+cs*0.5; n.add_to_group("props"); n.layers=1|(LAYER_REFL if k in ["lamp","palm","promlamp"] else 0)
			if far: var f=mm(far,xf); f.position=o; f.visibility_range_begin=PROP[k][0]+cs*0.5; f.visibility_range_end=PROP[k][1]*2.0; f.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; f.layers=1|LAYER_REFL
	build_signals()
	# soft light cones under the street lamps
	var cone=CylinderMesh.new(); cone.top_radius=0.16; cone.bottom_radius=3.4; cone.height=7.4; cone.radial_segments=14; cone.rings=1; cone.cap_top=false; cone.cap_bottom=false; var cm=ShaderMaterial.new(); cm.shader=load("res://shaders/cone.gdshader"); cone.material=cm; var cc={}
	for l in city.lights:
		if l[1]<13.0 and l[1]>6.0: var key=Vector2i(floori(l[0]/100.0),floori(l[2]/100.0)); if not cc.has(key): cc[key]=[]
		if l[1]<13.0 and l[1]>6.0: cc[Vector2i(floori(l[0]/100.0),floori(l[2]/100.0))].append(Transform3D(Basis(),Vector3(l[0],l[1]-3.6,l[2])))
	for k in cc: var o=Vector3((k.x+0.5)*100,0,(k.y+0.5)*100); var n=mm(cone,cc[k].map(func(t): return Transform3D(t.basis,t.origin-o))); n.position=o; n.visibility_range_end=170; n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.add_to_group("cones")
func build_signals(): # glowing traffic light lenses; colour set per instance by phase
	var d=SphereMesh.new(); d.radius=0.12; d.height=0.24; d.radial_segments=10; d.rings=5; var m=ShaderMaterial.new(); m.shader=load("res://shaders/lens.gdshader"); d.material=m; var x=MultiMesh.new(); x.transform_format=MultiMesh.TRANSFORM_3D; x.use_colors=true; x.mesh=d; x.instance_count=city.signals.size(); signal_heads=MultiMeshInstance3D.new(); signal_heads.multimesh=x; signal_heads.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF; signal_heads.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(signal_heads); signal_heads.layers=3
func signal_state(edge:int,end:int,t:float)->int: # 0 red 1 amber 2 green
	var e=city.edges[edge]; var node=int(e.a if end==0 else e.b); var p=e.pts; var a=p[0 if end==0 else p.size()-1]; var b=p[1 if end==0 else p.size()-2]; var ns=absf(a[1]-b[1])>absf(a[0]-b[0]); var c=fmod(t+node*7.3,28.0); if ns: c=fmod(c+14.0,28.0)
	return 2 if c<10.5 else (1 if c<12.5 else 0)
var sigt:=0.0
func update_signals(dt):
	sigt+=dt; var s=city.signals; var ins=city.inst["signal"]
	if Engine.get_process_frames()%12: return
	for i in s.size(): var st=signal_state(int(s[i][0]),int(s[i][1]),sigt); var q=ins[int(s[i][2])]; var y=[4.05,3.7,3.35][st]; signal_heads.multimesh.set_instance_transform(i,Transform3D(Basis().scaled(Vector3(1,1,0.4)),Vector3(q[0]+sin(q[3])*0.19,q[1]+y,q[2]+cos(q[3])*0.19))); signal_heads.multimesh.set_instance_color(i,[Color(1,0.08,0.03),Color(1,0.55,0.05),Color(0.1,1,0.35)][st])
func build_sky():
	sky_mat=ShaderMaterial.new(); sky_mat.shader=load("res://shaders/skydome.gdshader"); sky_mat.set_shader_parameter("t_noise",load("res://assets/tex/noise.png")); sky_mat.render_priority=-128; var dm=SphereMesh.new(); dm.radius=1; dm.height=2; dm.radial_segments=24; dm.rings=12; dm.material=sky_mat; var dome=MeshInstance3D.new(); dome.mesh=dm; dome.custom_aabb=AABB(Vector3.ONE*-4000,Vector3.ONE*8000); dome.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; dome.layers=3; add_child(dome)
	ibl_mat=ShaderMaterial.new(); ibl_mat.shader=load("res://shaders/sky.gdshader"); var s=Sky.new(); s.sky_material=ibl_mat; s.radiance_size=Sky.RADIANCE_SIZE_128; s.process_mode=Sky.PROCESS_MODE_INCREMENTAL
	env=Environment.new(); env.background_mode=Environment.BG_COLOR; env.sky=s; env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY; env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY; env.tonemap_mode=Environment.TONE_MAPPER_ACES; env.tonemap_white=6.0; env.glow_enabled=true; env.glow_intensity=0.55; env.glow_bloom=0.03; env.glow_hdr_threshold=1.05; env.glow_blend_mode=Environment.GLOW_BLEND_MODE_SCREEN; env.adjustment_enabled=true; env.adjustment_contrast=1.05; env.adjustment_saturation=1.08; env.fog_enabled=false
	var w=WorldEnvironment.new(); w.environment=env; add_child(w); sun=DirectionalLight3D.new(); sun.shadow_enabled=true; sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS; sun.directional_shadow_max_distance=130; sun.directional_shadow_split_1=0.22; sun.shadow_blur=1.4; sun.shadow_normal_bias=1.6; sun.shadow_bias=0.06; sun.light_angular_distance=0.6; sun.directional_shadow_fade_start=0.85; add_child(sun)
func build_water():
	var m=ShaderMaterial.new(); m.shader=load("res://shaders/water.gdshader"); var w=276; var h=221; var img=Image.create_from_data(w,h,false,Image.FORMAT_RF,heights.to_byte_array()); img.convert(Image.FORMAT_RH); m.set_shader_parameter("t_height",ImageTexture.create_from_image(img)); var p=PlaneMesh.new(); p.size=Vector2(700,700); p.subdivide_width=90; p.subdivide_depth=90; p.material=m; sea=MeshInstance3D.new(); sea.mesh=p; sea.position.y=-1.6; sea.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; sea.extra_cull_margin=4; add_child(sea)
	var far=MeshInstance3D.new(); var r=ArrayMesh.new(); var a=[]; a.resize(Mesh.ARRAY_MAX); var v=PackedVector3Array(); var ix=PackedInt32Array(); var R=6000.0; var i=350.0; v.append_array([Vector3(-i,0,-i),Vector3(i,0,-i),Vector3(i,0,i),Vector3(-i,0,i),Vector3(-R,0,-R),Vector3(R,0,-R),Vector3(R,0,R),Vector3(-R,0,R)])
	for k in 4: var k2=(k+1)%4; ix.append_array([k,4+k,4+k2,k,4+k2,k2])
	a[0]=v; var nn=PackedVector3Array(); nn.resize(8); nn.fill(Vector3.UP); a[Mesh.ARRAY_NORMAL]=nn; a[Mesh.ARRAY_INDEX]=ix; r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a); r.surface_set_material(0,m); far.mesh=r; far.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; sea.add_child(far); far.extra_cull_margin=100
	var lk=city.poi.lake; lake=MeshInstance3D.new(); var lp=PlaneMesh.new(); lp.size=Vector2(lk.rx*2,lk.rz*2); lp.subdivide_width=8; var lm=m.duplicate(); lm.set_shader_parameter("calm",1.0); lm.set_shader_parameter("fixed_depth",1.35); lp.material=lm; lake.mesh=lp; lake.position=Vector3(lk.x,lk.y,lk.z); lake.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(lake)
	rvp=SubViewport.new(); rvp.size=Vector2i(480,270); rvp.world_3d=get_world_3d(); rvp.msaa_3d=Viewport.MSAA_DISABLED; rvp.positional_shadow_atlas_size=0; rvp.mesh_lod_threshold=4.0; add_child(rvp); rcam=Camera3D.new(); rcam.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF; rcam.cull_mask=LAYER_REFL; rvp.add_child(rcam); rcam.current=true
	var re=env.duplicate() if env else Environment.new(); re.glow_enabled=false; re.adjustment_enabled=false; re.tonemap_mode=Environment.TONE_MAPPER_LINEAR; rcam.environment=re
	mats=[m,lm,load("res://world/mat_ground.tres")]
	for q in mats: q.set_shader_parameter("t_refl",rvp.get_texture())
func build_rain():
	var q=QuadMesh.new(); q.size=Vector2(0.012,0.62); rain_mat=ShaderMaterial.new(); rain_mat.shader=load("res://shaders/rain.gdshader"); q.material=rain_mat; var m=MultiMesh.new(); m.transform_format=MultiMesh.TRANSFORM_3D; m.use_custom_data=true; m.mesh=q; m.instance_count=2600; var r=RandomNumberGenerator.new(); r.seed=5
	for i in m.instance_count: m.set_instance_transform(i,Transform3D()); m.set_instance_custom_data(i,Color(r.randf(),r.randf(),r.randf(),r.randf()))
	rainmm=MultiMeshInstance3D.new(); rainmm.multimesh=m; rainmm.custom_aabb=AABB(Vector3(-40,-40,-40),Vector3(80,80,80)); rainmm.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(rainmm); rainmm.visible=false
	beam=MeshInstance3D.new(); var c=CylinderMesh.new(); c.top_radius=1.0; c.bottom_radius=16; c.height=260; c.radial_segments=20; c.rings=1; c.cap_top=false; c.cap_bottom=false; var bm=ShaderMaterial.new(); bm.shader=load("res://shaders/cone.gdshader"); bm.set_shader_parameter("gain",0.5); c.material=bm; beam.mesh=c; beam.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; var l=city.poi.lamp; beam.position=Vector3(l.x,l.y,l.z); add_child(beam)
func apply_quality(q:int):
	quality=q; var vp=get_viewport(); vp.scaling_3d_scale=[0.6,0.78,1.0][q]; vp.msaa_3d=[Viewport.MSAA_DISABLED,Viewport.MSAA_2X,Viewport.MSAA_2X][q]
	if sun: sun.directional_shadow_max_distance=[55.0,90.0,130.0][q]; RenderingServer.directional_shadow_atlas_set_size([1024,2048,2048][q],true); sun.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL if q==0 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	if env: env.glow_enabled=q>0
	for m in get_tree().get_nodes_in_group("citymesh"):
		if m.get_meta("kind")=="det": m.visibility_range_end=[85.0,115.0,150.0][q]; m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON if q>1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if rainmm: rainmm.multimesh.visible_instance_count=[900,1700,2600][q]
func height_at(x:float,z:float)->float:
	var fx=clampf((x+1100.0)/8.0,0,274.99); var fz=clampf((z+1000.0)/8.0,0,219.99); var i=int(fx); var j=int(fz); var u=fx-i; var v=fz-j; return lerpf(lerpf(heights[j*276+i],heights[j*276+i+1],u),lerpf(heights[(j+1)*276+i],heights[(j+1)*276+i+1],u),v)
func is_dark()->bool: return night>0.45
func clock()->String: return "%02d:%02d"%[int(hour),int(fmod(hour,1.0)*60.0)]
func lerp_key(t:Array,e:float)->Color: # keys: [elevation, colour]
	for i in range(1,t.size()):
		if e<t[i][0]: return (t[i-1][1] as Color).lerp(t[i][1],inverse_lerp(t[i-1][0],t[i][0],e))
	return t[-1][1]
const K_ZEN=[[-0.35,Color(0.055,0.045,0.14)],[-0.10,Color(0.11,0.08,0.26)],[0.02,Color(0.20,0.25,0.45)],[0.18,Color(0.20,0.36,0.66)],[0.6,Color(0.13,0.33,0.70)]]
const K_HOR=[[-0.35,Color(0.17,0.09,0.19)],[-0.10,Color(0.42,0.18,0.34)],[0.02,Color(0.95,0.50,0.28)],[0.18,Color(0.86,0.74,0.62)],[0.6,Color(0.66,0.78,0.88)]]
const K_SUN=[[-0.08,Color(0,0,0)],[0.0,Color(0.75,0.22,0.05)],[0.08,Color(1.5,0.68,0.28)],[0.25,Color(1.75,1.25,0.82)],[0.6,Color(1.85,1.65,1.38)]]
func set_env(dt:float,force:=false):
	var a=(hour-6.2)/12.6*PI; var d=Vector3(cos(a)*0.85,sin(a),0.42).normalized(); var e=d.y if hour>5.0 and hour<20.0 else -0.5; var f:=1.0-exp(-dt*0.25) if not force else 1.0
	rain=move_toward(rain,rain_target,dt*0.09) if not force else rain_target; cover=lerpf(cover,cover_target,f); wet=clampf(wet+(rain*0.10-0.012*(1.0-rain)*(0.4+maxf(e,0.0)))*dt,0,1) if not force else maxf(wet,rain_target); wind=lerpf(wind,0.45+rain*1.1+(0.6 if storm else 0.0),f); var grey=smoothstep(0.55,0.95,cover)
	var zen=lerp_key(K_ZEN,e); var hor=lerp_key(K_HOR,e); var sc=lerp_key(K_SUN,e); var lum=hor.get_luminance(); var g=Color(lum*0.74,lum*0.80,lum*0.86).lerp(Color(lum*0.98,lum*0.72,lum*1.15),smoothstep(0.10,-0.10,e)); zen=zen.lerp(g*0.62,grey*0.92); hor=hor.lerp(g,grey*0.85); sc=sc*(1.0-0.88*grey); night=smoothstep(0.10,-0.10,e); night=maxf(night,grey*0.25*smoothstep(0.5,0.1,e)); flash=maxf(0.0,flash-dt*3.2)
	if storm and randf()<dt*0.09: flash=1.0; get_tree().call_group("audio","thunder")
	var moon=Vector3(-0.45,0.55,0.55).normalized(); var is_moon=e<-0.03; var ld=moon if is_moon else d; sun.look_at_from_position(Vector3.ZERO,-ld,Vector3(0,0,1) if absf(ld.y)>0.98 else Vector3.UP); sun.light_color=Color(0.55,0.68,1.0) if is_moon else Color(sc.r,sc.g,sc.b)/maxf(sc.r,0.001); sun.light_energy=(0.10*(1.0-grey*0.7) if is_moon else sc.r*1.05); sun.shadow_enabled=sun.light_energy>0.04; sun.shadow_opacity=1.0
	var glow=night*(0.55+0.45*grey); var sp={sun=d if not is_moon else Vector3(d.x,-0.4,d.z).normalized(),zen=v(zen),hor=v(hor),sunc=v(sc*0.55),cl_lit=v((hor*0.60+sc*0.40).lerp(g*0.95,grey*0.8)),cl_dark=v((zen*0.55+hor*0.30)*(1.0-0.35*grey)),cover=cover,glow=glow}
	for k in sp: sky_mat.set_shader_parameter(k,sp[k])
	sky_mat.set_shader_parameter("night",night*(1.0-grey)); sky_mat.set_shader_parameter("flash",flash); ibl_t-=dt
	if ibl_t<0.0 or force:
		ibl_t=3.0
		for k in sp: ibl_mat.set_shader_parameter(k,sp[k])
		var zg=zen.get_luminance(); ibl_mat.set_shader_parameter("zen",v(zen.lerp(Color(zg,zg,zg)*1.05,0.55))) # skylight filled in by the warm city
	env.ambient_light_energy=lerpf(1.0,3.0,night); env.tonemap_exposure=lerpf(1.0,1.65,night); env.adjustment_saturation=lerpf(1.10,0.96,grey); env.glow_intensity=lerpf(0.45,1.0,night)
	var fog=(hor*0.86+zen*0.12); gset("g_fogcol",fog); gset("g_fogsun",fog+sc*0.55); gset("g_skycol",zen*0.55+hor*0.45); gset("g_sun",d if not is_moon else moon); gset("g_suncol",sc if not is_moon else Color(0.05,0.06,0.10)); gset("g_fog",Vector4(0.00022+0.0012*rain,(0.00055+0.0030*rain+0.0010*night)*fog_mul,0.03,0.96)); gset("g_wet",wet); gset("g_rain",rain); gset("g_night",night); gset("g_wind",wind); gset("g_flash",flash)
	rcam.environment.ambient_light_energy=env.ambient_light_energy; rainmm.visible=rain>0.03; rain_mat.set_shader_parameter("amount",rain); rain_mat.set_shader_parameter("tint",hor*0.6+Color(0.12,0.14,0.16)*(1.0+night)); beam.visible=night>0.2
	for c in get_tree().get_nodes_in_group("cones"): c.visible=night>0.25
func _process(dt):
	if not sun: return
	if not get_tree().paused:
		hour+=dt*time_scale/3600.0
		if hour>=24.0: hour-=24.0; day+=1
		if not weather_locked:
			weather_t-=dt
			if weather_t<0.0: weather_t=randf_range(110,240); set_weather([0,0,1,2,2,3][randi()%6],true)
	set_env(dt); update_signals(dt); beam.rotation=Vector3(0,Time.get_ticks_msec()*0.0005,0); beam.basis=beam.basis*Basis(Vector3.RIGHT,PI/2); beam.position=Vector3(city.poi.lamp.x,city.poi.lamp.y,city.poi.lamp.z)-beam.basis.y*130
	for g in gates: g.position.y=lerpf(0.2,6.4,gate_open)
	var c=cam_override if cam_override else get_viewport().get_camera_3d()
	if not c: return
	var p=c.global_position; sea.position=Vector3(snappedf(p.x,7.6923),-1.6,snappedf(p.z,7.6923)); rain_mat.set_shader_parameter("cam",p); rainmm.global_position=p; var need=quality>0 and (wet>0.12 or night>0.4 or p.z>200 or absf(p.x)>430) and p.y<45.0; gset("g_refl_on",1.0 if need else 0.0); rvp.render_target_update_mode=SubViewport.UPDATE_ALWAYS if need else SubViewport.UPDATE_DISABLED
	if need:
		var vs=get_viewport().get_visible_rect().size; var h=[0,216,320][quality]; var want=Vector2i(int(h*vs.x/vs.y),h) if vs.x>vs.y else Vector2i(h,int(h*vs.y/vs.x))
		if rvp.size!=want: rvp.size=want
		var b=c.global_basis.orthonormalized(); var fl=func(v:Vector3): return Vector3(v.x,-v.y,v.z)
		rcam.global_transform=Transform3D(Basis(fl.call(b.x),-fl.call(b.y),fl.call(b.z)),Vector3(p.x,-p.y,p.z)); rcam.fov=c.fov; rcam.keep_aspect=c.keep_aspect; rcam.near=0.2; rcam.far=700
func set_weather(k:int,smooth:=false): # 0 clear 1 cloudy 2 rain 3 storm
	rain_target=[0.0,0.0,0.55,1.0][k]; cover_target=[0.38,0.66,0.86,1.0][k]; storm=k==3
	if not smooth: set_env(0.0,true)

class_name Fx extends RefCounted
static var _beam:Mesh; static var _soft:Texture2D
static func soft()->Texture2D:
	if not _soft: var g=Gradient.new(); g.set_color(0,Color(1,1,1,1)); g.set_color(1,Color(1,1,1,0)); var t=GradientTexture2D.new(); t.gradient=g; t.fill=GradientTexture2D.FILL_RADIAL; t.fill_from=Vector2(0.5,0.5); t.fill_to=Vector2(0.98,0.5); t.width=64; t.height=64; _soft=t
	return _soft
static func beam_mesh()->Mesh: # headlight pool on the road plus faint shafts
	if _beam: return _beam
	var q=PlaneMesh.new(); q.size=Vector2(9,17); q.center_offset=Vector3(0,0,8.2); var m=ShaderMaterial.new(); m.shader=load("res://shaders/beam.gdshader"); q.material=m; _beam=q; return q
static func mat(c:Color,add:=false)->StandardMaterial3D:
	var m=StandardMaterial3D.new(); m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED; m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_texture=soft(); m.albedo_color=c; m.billboard_mode=BaseMaterial3D.BILLBOARD_PARTICLES; m.vertex_color_use_as_albedo=true; m.billboard_keep_scale=true
	if add: m.blend_mode=BaseMaterial3D.BLEND_MODE_ADD
	return m
static func puff(parent:Node,at:Vector3,c:Color,n:int,life:float,size:float,vel:Vector3,spread:float,grav:Vector3,once:=true,add:=false,grow:=2.4)->CPUParticles3D:
	var p=CPUParticles3D.new(); var q=QuadMesh.new(); q.size=Vector2(size,size); q.material=mat(c,add); p.mesh=q; p.amount=n; p.lifetime=life; p.one_shot=once; p.explosiveness=0.9 if once else 0.0; p.direction=vel.normalized() if vel.length()>0 else Vector3.UP; p.initial_velocity_min=vel.length()*0.5; p.initial_velocity_max=vel.length()*1.2; p.spread=spread; p.gravity=grav; p.scale_amount_min=0.6; p.scale_amount_max=1.3; var cv=Curve.new(); cv.max_value=4; cv.add_point(Vector2(0,0.6)); cv.add_point(Vector2(1,grow)); p.scale_amount_curve=cv; var g=Gradient.new(); g.set_color(0,Color(1,1,1,0.9)); g.set_color(1,Color(1,1,1,0)); p.color_ramp=g; p.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; p.local_coords=false; parent.add_child(p)
	if parent is Node3D and parent.is_inside_tree() and once: p.global_position=at; p.emitting=true; p.finished.connect(p.queue_free)
	else: p.position=at; p.emitting=true
	return p
static func smoke(parent:Node3D,at:Vector3)->Node3D: return puff(parent,at,Color(0.12,0.12,0.13,0.45),14,1.8,0.7,Vector3(0,1.8,0),18,Vector3(0.6,0.6,0),false)
static func sparks(p:Vector3): puff(Env.game,p,Color(1.0,0.7,0.3,1),10,0.45,0.09,Vector3(0,4.0,0),70,Vector3(0,-14,0),true,true,0.4)
static func dust(p:Vector3,c:=Color(0.6,0.55,0.48,0.28)): puff(Env.game,p,c,5,0.8,0.55,Vector3(0,0.9,0),60,Vector3(0,0.2,0))
static func splash(p:Vector3,v:Vector3): puff(Env.game,p,Color(0.75,0.82,0.88,0.40),7,0.5,0.38,v+Vector3(0,2.2,0),34,Vector3(0,-9,0),true,false,1.6)
static func arc(a:Vector3,b:Vector3): # stun pistol discharge
	var m=ImmediateMesh.new(); m.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP); var d=(b-a); var s=d.cross(Vector3.UP).normalized()*0.022
	for i in 15: var t=i/14.0; var j=Vector3(randf()-0.5,randf()-0.5,randf()-0.5)*0.24*sin(PI*t); m.surface_add_vertex(a+d*t+j-s); m.surface_add_vertex(a+d*t+j+s)
	m.surface_end(); var mi=MeshInstance3D.new(); mi.mesh=m; var mt=StandardMaterial3D.new(); mt.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED; mt.cull_mode=BaseMaterial3D.CULL_DISABLED; mt.albedo_color=Color(2.0,3.6,5.5); mi.material_override=mt; mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; Env.game.add_child(mi); var tw=mi.create_tween(); tw.tween_interval(0.10); tw.tween_callback(mi.queue_free); puff(Env.game,b,Color(0.4,0.8,1.0,1),8,0.3,0.10,Vector3(0,2.4,0),80,Vector3(0,-6,0),true,true,0.4)
static func marker(c:Color,r:=1.6,h:=5.0)->MeshInstance3D: # glowing objective ring with a soft light column
	var n=MeshInstance3D.new(); var y=CylinderMesh.new(); y.top_radius=r; y.bottom_radius=r; y.height=h; y.radial_segments=28; y.rings=1; y.cap_top=false; y.cap_bottom=false; var m=ShaderMaterial.new(); m.shader=load("res://shaders/marker.gdshader"); m.set_shader_parameter("col",c); y.material=m; n.mesh=y; n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; var o=Node3D.new(); n.set_meta("h",h); n.position.y=h*0.5; o.free(); return n

static var _contact={}
static func contact(w:float,l:float,s:float,e:float)->MeshInstance3D: # one shared mesh and material per size, so they are drawn together
	var k="%.1f %.1f"%[w,l]
	if not _contact.has(k): var q=PlaneMesh.new(); q.size=Vector2(w,l); var m=ShaderMaterial.new(); m.shader=load("res://shaders/contact.gdshader"); m.set_shader_parameter("strength",s); m.set_shader_parameter("edge",e); m.render_priority=1; q.material=m; _contact[k]=q
	var n=MeshInstance3D.new(); n.mesh=_contact[k]; n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.visibility_range_end=62.0; n.position.y=0.025; return n

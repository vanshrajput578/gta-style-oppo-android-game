class_name Person extends Node3D
# A visible human: skinned mesh, animation, clothing colours, held item and contact shadow.
static var cache={}; static var anims:AnimationLibrary
var skel:Skeleton3D; var mesh:MeshInstance3D; var ap:AnimationPlayer; var cur:=""; var kind:=""; var item:Node3D; var hip:=1.0; var height:=1.75; var kit=null
static func scene(k:String)->PackedScene:
	if not cache.has(k): cache[k]=load("res://world/char_%s.scn"%k)
	return cache[k]
static func make(k:String,top=null,bot=null)->Person:
	var p=Person.new(); p.kind=k; var s=scene(k).instantiate(); p.hip=s.get_meta("hip"); p.height=s.get_meta("height"); p.add_child(s); p.skel=s.get_node("Skel"); p.mesh=s.get_node("Skel/Mesh"); p.mesh.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_INHERIT
	p.add_child(Fx.contact(0.95,0.95,0.55,1.0))
	if not anims: anims=load("res://world/anims.res")
	p.ap=AnimationPlayer.new(); s.add_child(p.ap); p.ap.add_animation_library("",anims); p.ap.playback_default_blend_time=0.18; p.tint(top,bot); p.stroll=["walk","walk_b","walk_b"].pick_random() if k!="kabir" else "walk"; p.play("idle"); p.ap.advance(randf()*3.0); return p
func tint(top,bot):
	var d=OUTFIT.get(kind); if top==null and d: top=d[0]
	if bot==null and d: bot=d[1]
	if top!=null: mesh.set_instance_shader_parameter("c_top",top); mesh.set_instance_shader_parameter("c_bot",bot if bot!=null else top)
const OUTFIT={"kabir":[Color(0.31,0.32,0.25),Color(0.30,0.36,0.44)],"tara":[Color(0.70,0.30,0.12),Color(0.16,0.27,0.40)],"joss":[Color(0.35,0.45,0.55),Color(0.42,0.36,0.28)],"meher":[Color(0.86,0.55,0.12),Color(0.14,0.17,0.30)],"nandini":[Color(0.70,0.58,0.36),Color(0.66,0.54,0.33)],"cop":[Color(0.70,0.58,0.36),Color(0.66,0.54,0.33)],"bruno":[Color(0.62,0.10,0.08),Color(0.14,0.16,0.22)],"docker":[Color(0.95,0.48,0.08),Color(0.18,0.22,0.32)],"goon":[Color(0.10,0.10,0.12),Color(0.12,0.12,0.14)]}
const HIT={"punch_l":0.21,"punch_r":0.20,"hook":0.25,"kick":0.29,"kick_round":0.30,"kick_side":0.30} # seconds until the blow lands
const ACTS=["punch_l","punch_r","hook","kick","kick_round","kick_side","hit","hit_b"]
const PACE={"walk":1.53,"walk_b":1.32,"walk_c":2.0,"run":4.23,"sprint":5.3,"panic":4.45,"walk_carry":1.32,"aim_walk":1.32} # metres a second at normal speed
var stroll:="walk"
func pace(a:String,v:float): # legs keep step with the ground
	var n=stroll if a=="walk" else a
	if n=="walk" and v>1.9: n="walk_c"
	play(a,clampf(v/PACE[n],0.55,1.6),0.18,n)
func jolt(sec:float): # the blow bites: both bodies hang for a moment
	if ap.speed_scale<0.2: return
	var was=ap.speed_scale; var c=clip_; ap.speed_scale=was*0.06; await get_tree().create_timer(sec,false).timeout
	if is_instance_valid(ap) and clip_==c and ap.speed_scale<was*0.1: ap.speed_scale=was
func acting()->bool: return cur in ACTS and busy()
func flinch(speed:=1.0): replay(["hit","hit_b"].pick_random(),speed,0.05)
func rise(speed:=1.0): replay("getup_f" if cur in ["faceplant","lying_f"] else "getup",speed,0.12)
func rising()->bool: return cur in ["getup","getup_f"]
var clip_:=""
func play(a:String,speed:=1.0,blend:=0.18,clip:=""):
	var n=clip if clip!="" else a
	if a!=cur or (clip!="" and n!=clip_): cur=a; clip_=n; ap.play(n,blend)
	ap.speed_scale=speed
func replay(a:String,speed:=1.0,blend:=0.08): cur=a; clip_=a; ap.stop(true); ap.play(a,blend); ap.speed_scale=speed
func busy()->bool: return ap.is_playing() and anims.get_animation(cur).loop_mode==Animation.LOOP_NONE
func hand(it:String): # things people hold while working
	if kit==it: return
	kit=it
	if item: item.queue_free(); item=null
	if it=="": return
	var b=BoneAttachment3D.new(); skel.add_child(b); b.bone_name="hand_r"; item=b; var add=func(mesh_:Mesh,pos:Vector3,rot:Vector3,c:Color,em:=0.0): 
		var m=MeshInstance3D.new(); m.mesh=mesh_; m.position=pos; m.rotation_degrees=rot; var mt=StandardMaterial3D.new(); mt.albedo_color=c; mt.roughness=0.55
		if em>0: mt.emission_enabled=true; mt.emission=c; mt.emission_energy_multiplier=em
		m.material_override=mt; m.layers=3; b.add_child(m)
	var cyl=func(r,h): var c=CylinderMesh.new(); c.top_radius=r; c.bottom_radius=r; c.height=h; c.radial_segments=8; c.rings=0; return c
	var bx=func(v): var c=BoxMesh.new(); c.size=v; return c
	match it:
		"broom": add.call(cyl.call(0.014,1.35),Vector3(0,-0.45,0.18),Vector3(28,0,0),Color(0.55,0.38,0.2)); add.call(bx.call(Vector3(0.34,0.22,0.05)),Vector3(0,-1.05,-0.14),Vector3(28,0,0),Color(0.72,0.6,0.3))
		"pistol": add.call(bx.call(Vector3(0.035,0.05,0.20)),Vector3(0,-0.10,0.09),Vector3(90,0,0),Color(0.9,0.68,0.08)); add.call(bx.call(Vector3(0.032,0.11,0.045)),Vector3(0,-0.07,0.02),Vector3(90,0,0),Color(0.07,0.07,0.08)); add.call(bx.call(Vector3(0.02,0.02,0.02)),Vector3(0,-0.20,0.09),Vector3(),Color(0.2,0.8,1),3.0)
		"phone": add.call(bx.call(Vector3(0.075,0.15,0.01)),Vector3(0,-0.09,0.04),Vector3(20,0,0),Color(0.05,0.05,0.06)); add.call(bx.call(Vector3(0.066,0.135,0.002)),Vector3(0,-0.09,0.047),Vector3(20,0,0),Color(0.5,0.75,0.9),0.8)
		"box": add.call(bx.call(Vector3(0.46,0.34,0.36)),Vector3(0.24,-0.06,0.10),Vector3(20,0,0),Color(0.62,0.45,0.26))
		"cup": add.call(cyl.call(0.028,0.075),Vector3(0,-0.09,0.05),Vector3(60,0,0),Color(0.75,0.4,0.22))
		"wrench": add.call(bx.call(Vector3(0.03,0.26,0.012)),Vector3(0,-0.16,0.03),Vector3(50,0,0),Color(0.7,0.72,0.74))
		"hammer": add.call(cyl.call(0.013,0.30),Vector3(0,-0.10,0.10),Vector3(80,0,0),Color(0.5,0.34,0.2)); add.call(bx.call(Vector3(0.04,0.10,0.04)),Vector3(0,-0.10,0.25),Vector3(),Color(0.4,0.42,0.44))
		"rod": add.call(cyl.call(0.010,2.9),Vector3(0,0.10,1.35),Vector3(68,0,0),Color(0.45,0.3,0.15))
		"brush": add.call(cyl.call(0.012,0.3),Vector3(0,-0.16,0.04),Vector3(30,0,0),Color(0.7,0.55,0.3)); add.call(bx.call(Vector3(0.08,0.09,0.02)),Vector3(0,-0.31,-0.05),Vector3(30,0,0),Color(0.8,0.2,0.15))
		"paper": add.call(bx.call(Vector3(0.30,0.22,0.005)),Vector3(0.10,-0.08,0.10),Vector3(40,0,0),Color(0.92,0.9,0.84))
		"guitar": add.call(bx.call(Vector3(0.36,0.30,0.08)),Vector3(0.12,-0.04,0.02),Vector3(0,40,0),Color(0.62,0.33,0.12)); add.call(bx.call(Vector3(0.62,0.05,0.03)),Vector3(0.46,0.10,-0.22),Vector3(0,40,14),Color(0.25,0.15,0.08))
		"baton": add.call(cyl.call(0.016,0.62),Vector3(0,-0.16,0.20),Vector3(70,0,0),Color(0.12,0.09,0.07))
	item.set_meta("n",it)

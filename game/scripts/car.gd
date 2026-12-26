class_name Car extends RigidBody3D
# Raycast-suspension vehicle. Traffic runs it frozen along lanes and wakes it into full physics when something gets close.
signal crashed(force:float,other)
static var META={}; static var meshes={}; static var shape_cache={}
var kind:="hatch"; var m:={}; var body:MeshInstance3D; var wheels:Array=[]; var comp:=[0.0,0.0,0.0,0.0]; var spin:=0.0; var throttle:=0.0; var brake:=0.0; var steer:=0.0; var handbrake:=false; var steer_now:=0.0; var driver=null; var health:=1.0; var grounded:=0; var speed:=0.0; var fwd_speed:=0.0; var lamps:=Vector4(); var siren:=false; var slip:=0.0; var tune:={engine=0,brakes=0,tyres=0}; var lane=null; var parked:=false; var paint:=Color.WHITE; var hit_cd:=0.0; var flip_t:=0.0; var ai:=false; var grip:=1.0; var last_v:=Vector3.ZERO; var smoke:Node3D; var beam:MeshInstance3D; var occupant:=""; var mission:=false; var honk_t:=0.0; var asleep:=0.0; var stolen:=false; var sdriver:Person; var surface_y:=0.0; var boosted:=0.0
const PAINTS=[Color(0.42,0.05,0.04),Color(0.05,0.10,0.24),Color(0.72,0.72,0.70),Color(0.88,0.87,0.83),Color(0.05,0.05,0.055),Color(0.30,0.31,0.33),Color(0.06,0.20,0.16),Color(0.70,0.32,0.05),Color(0.16,0.30,0.42),Color(0.50,0.42,0.28),Color(0.45,0.10,0.14),Color(0.78,0.58,0.10)]
static func load_meta():
	if META.is_empty(): META=JSON.parse_string(FileAccess.get_file_as_string("res://world/cars.json"))
static func make(k:String,col=null)->Car:
	load_meta(); var c=Car.new(); c.kind=k; c.m=META[k]
	if not meshes.has(k): meshes[k]=[load("res://world/car_%s.res"%k),load("res://world/wheel_%s.res"%k)]
	c.mass=c.m.mass; c.center_of_mass_mode=CENTER_OF_MASS_MODE_CUSTOM; c.center_of_mass=Vector3(0,c.m.r*0.75,0.05); c.collision_layer=2; c.collision_mask=1|2; c.contact_monitor=true; c.max_contacts_reported=4; c.linear_damp=0.0; c.angular_damp=0.6; c.can_sleep=true; c.freeze_mode=FREEZE_MODE_KINEMATIC; var pm=PhysicsMaterial.new(); pm.friction=0.25; pm.bounce=0.12; c.physics_material_override=pm
	var d=c.m.dims
	if not shape_cache.has(k): var a=BoxShape3D.new(); var lo=c.m.r*0.75; var hh=(d[1]*0.60 if k not in ["bus","truck","van","ambulance"] else d[1])-lo; a.size=Vector3(d[0]*0.96,hh,d[2]*0.98); var b=BoxShape3D.new(); b.size=Vector3(d[0]*0.76,d[1]*0.42,d[2]*0.46); shape_cache[k]=[a,Vector3(0,lo+hh*0.5,0),b,Vector3(0,d[1]*0.78,-d[2]*0.05)]
	var sc=shape_cache[k]
	for q in ([0,2] if k not in ["bus","truck","van","ambulance"] else [0]): var s=CollisionShape3D.new(); s.shape=sc[q]; s.position=sc[q+1]; c.add_child(s)
	c.add_child(Fx.contact(d[0]*1.34,d[2]*1.12,0.72,0.42)); c.body=MeshInstance3D.new(); c.body.mesh=meshes[k][0]; c.body.layers=3; c.add_child(c.body); var rs=[[-1,0],[1,0],[-1,1],[1,1]] # fl fr rl rr
	for q in rs:
		var w=MeshInstance3D.new(); w.mesh=meshes[k][1]; w.layers=3; c.add_child(w); var x=c.m.wheels[q[1]][0]*-q[0]; var z=c.m.wheels[q[1]][1]
		if c.m.get("three",false) and q[1]==0: x=0.0; w.visible=q[0]<0
		w.position=Vector3(x,c.m.r,z); c.wheels.append({n=w,at=Vector3(x,c.m.r,z),flip=x<0,front=q[1]==0})
	c.set_paint(col if col!=null else ([Color(0.86,0.60,0.06)] if k=="taxi" else ([Color(0.88,0.88,0.86)] if k in ["police","ambulance"] else ([Color(0.62,0.08,0.05),Color(0.05,0.28,0.34)] if k=="bus" else ([Color(0.10,0.12,0.12),Color(0.04,0.22,0.12)] if k=="rick" else PAINTS)))).pick_random()); return c
func set_paint(c:Color):
	paint=c; var p2={"police":Color(0.05,0.10,0.30),"taxi":Color(0.06,0.06,0.07),"ambulance":Color(0.75,0.05,0.04),"bus":Color(0.90,0.86,0.76),"rick":Color(0.90,0.62,0.06),"truck":Color(0.88,0.62,0.12)}.get(kind,Color(0.85,0.85,0.83)); set_inst("paint",c); set_inst("paint2",p2); set_inst("dirt",randf_range(0.05,0.5))
func set_inst(n:String,v): 
	body.set_instance_shader_parameter(n,v)
	for w in wheels: w.n.set_instance_shader_parameter(n,v)
func _ready(): body_entered.connect(_on_hit); add_to_group("cars"); lights(false,true)
func enter_physics(v:=Vector3.INF):
	asleep=0.0
	if freeze: var lv=v if v!=Vector3.INF else last_v; freeze=false; sleeping=false; linear_velocity=lv; reset_physics_interpolation()
func hold():
	freeze=true; linear_velocity=Vector3.ZERO; angular_velocity=Vector3.ZERO
func fwd()->Vector3: return global_basis.z
func _on_hit(o):
	if hit_cd>0.0: return
	var rel=last_v-(o.last_v if o is Car else Vector3.ZERO); var f=(last_v-linear_velocity).length() if not freeze else 0.0; f=maxf(f,rel.length()*0.35 if o is Car else 0.0)
	if f>2.2: hit_cd=0.35; hurt(clampf((f-2.5)*0.018,0,0.28)*(0.55 if self==_player_car() else 1.0)); crashed.emit(f,o)
	if f>2.2 and Env.game: Env.game.on_crash(self,o,f)
func _player_car(): return Env.game.player.car if Env.game else null
func hurt(d:float):
	health=clampf(health-d,0.0,1.0); set_inst("damage",clampf((0.92-health)*1.25,0,1))
	if health<0.34 and not smoke: smoke=Fx.smoke(self,Vector3(0,m.dims[1]*0.55,m.dims[2]*0.42*(1.0 if kind!="coupe" else -1.0)))
func repair():
	health=1.0; set_inst("damage",0.0); set_inst("dirt",0.05)
	if smoke: smoke.queue_free(); smoke=null
func lights(on:bool,force:=false):
	var l=Vector4(1.0 if on and (driver!=null or lane!=null or ai) else 0.0,1.0 if brake>0.1 and (driver!=null or lane!=null or ai) else 0.0,0.0,1.0 if siren else 0.0)
	if absf(steer)>0.4 and lane!=null: l.z=step(0.5,fmod(Time.get_ticks_msec()*0.0015,1.0))
	if l!=lamps or force: lamps=l; set_inst("lamps",l)
	if l.x>0.5 and Env.cfg.quality>0:
		if not beam: beam=MeshInstance3D.new(); beam.mesh=Fx.beam_mesh(); beam.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(beam); beam.position=Vector3(0,0.05,m.dims[2]*0.5)
		beam.visible=true
	elif beam: beam.visible=false
func step(a,b): return 1.0 if b>=a else 0.0
func _physics_process(dt):
	hit_cd=maxf(0,hit_cd-dt); honk_t=maxf(0,honk_t-dt)
	if freeze: return
	last_v=linear_velocity; speed=linear_velocity.length(); var b=global_basis; fwd_speed=linear_velocity.dot(b.z); var sp=get_world_3d().direct_space_state; var g=0; var rest=0.30 if m.r>0.38 else 0.26; var pw=m.power*(1.0+0.14*tune.engine)*(1.0 if health>0.05 else 0.0)*(1.6 if boosted>0 else 1.0); boosted=maxf(0,boosted-dt); var top=m.top*(1.0+0.06*tune.engine)*(1.15 if boosted>0 else 1.0); var wetk=1.0-0.20*(Env.game.world.wet if Env.game else 0.0); var mu=(1.55+0.12*tune.tyres)*wetk*grip
	var lim=lerpf(0.62,0.10,clampf(absf(fwd_speed)/42.0,0,1)); steer_now=move_toward(steer_now,clampf(steer,-1,1)*lim,dt*(2.4 if absf(steer)>0.05 else 3.6)*lerpf(1.0,0.55,clampf(absf(fwd_speed)/40.0,0,1))); slip=0.0; var N0=mass*14.0*0.25
	for i in 4:
		var w=wheels[i]; var o=global_transform*(w.at+Vector3(0,rest*0.6,0)); var L=rest*0.6+m.r+0.16; var q=PhysicsRayQueryParameters3D.create(o,o-b.y*L,1); q.exclude=[get_rid()]; var h=sp.intersect_ray(q)
		if h.is_empty(): comp[i]=move_toward(comp[i],-0.10,dt*1.5); continue
		g+=1; var d=o.distance_to(h.position); var c=(rest*0.6+m.r)-d; var r=h.position-global_position; var v=linear_velocity+angular_velocity.cross(r-b*center_of_mass); var vn=v.dot(h.normal); surface_y=h.position.y
		var N=clampf(N0+c*mass*46.0-vn*mass*3.4,0.0,mass*24.0); comp[i]=c; apply_force(h.normal*N,r); var f=b.z.rotated(b.y,steer_now) if w.front else b.z; f=(f-h.normal*f.dot(h.normal)).normalized(); var s=h.normal.cross(f); var vf=v.dot(f); var vs=v.dot(s)
		var mw=mu*(0.42 if handbrake and not w.front else 1.0)*(1.04 if w.front else 1.08); var cap=minf(N,N0*1.7)*mw; var Fs=clampf(-vs*mass*0.25/dt*0.55,-cap,cap); var Ff=0.0
		if brake>0.0: Ff-=clampf(vf*mass*0.25/dt*0.5,-1,1)*brake*mass*(3.4+0.35*tune.brakes)
		if handbrake and not w.front: Ff-=clampf(vf*mass*0.25/dt*0.5,-1,1)*mass*2.2
		if throttle!=0.0:
			var t=throttle; var k=1.0-pow(clampf(absf(vf)/(top if t>0 else 11.0),0,1),2.2); Ff+=t*mass*(1.55*pw+0.55)*k*(1.12 if absf(vf)<7 else 1.0)
		elif brake<=0.0: Ff-=vf*mass*0.035
		Ff-=vf*absf(vf)*mass*0.00012; var tot=sqrt(Ff*Ff+Fs*Fs)
		if tot>cap and tot>0: Ff*=cap/tot; Fs*=cap/tot
		slip=maxf(slip,clampf((absf(vs)-1.6)*0.22,0,1)); apply_force(f*Ff+s*Fs,r-h.normal*0.0+b.y*(m.r*0.55))
	grounded=g
	if g>=3: apply_central_force(-b.y*mass*absf(fwd_speed)*0.05); angular_velocity-=b.y*angular_velocity.dot(b.y)*dt*(0.9 if not handbrake else 0.2)
	else: var up=b.y.cross(Vector3.UP); apply_torque(up*mass*5.0-Vector3(angular_velocity.x,0,angular_velocity.z)*mass*1.2)
	if b.y.y<0.25 and speed<2.5: flip_t+=dt
	else: flip_t=0.0
	if flip_t>1.4: recover()
	if global_position.y<-6.0: recover(true)
	if driver==null and lane==null and not ai:
		throttle=0; steer=0; brake=0.30; asleep=asleep+dt if speed<0.25 else 0.0
		if asleep>1.5 and g>=3: hold()
func recover(road:=false):
	flip_t=0.0; var p=global_position; var f=Vector3(global_basis.z.x,0,global_basis.z.z).normalized()
	if f.length()<0.1: f=Vector3(0,0,1)
	if road and Env.game: var n=Env.game.roads.nearest(p); var q=Env.game.roads.at(n[0],n[1]); p=Vector3(q[0].x,q[2],q[0].y); f=Vector3(q[1].x,0,q[1].y)
	place(p+Vector3(0,0.5,0),f)
func place(p:Vector3,f:Vector3): global_transform=Transform3D(Basis.looking_at(-f,Vector3.UP),p); linear_velocity=Vector3.ZERO; angular_velocity=Vector3.ZERO; last_v=Vector3.ZERO; reset_physics_interpolation()
func _process(dt):
	var v=fwd_speed if not freeze else (last_v.dot(global_basis.z))
	if not freeze or absf(v)>0.05: spin=fmod(spin+v/m.r*dt,TAU)
	elif not parked: return
	if parked and freeze: return
	for i in 4: var w=wheels[i]; var y=w.at.y+(clampf(comp[i],-0.12,0.10) if not freeze else 0.0); w.n.transform=Transform3D(Basis(Vector3.UP,(steer_now if w.front else 0.0)+(PI if w.flip else 0.0))*Basis(Vector3.RIGHT,spin if not w.flip else -spin),Vector3(w.at.x,y,w.at.z))
	lights(Env.game.world.is_dark() or Env.game.world.rain>0.4 if Env.game else false)
func door(s:=-1.0)->Vector3: return global_transform*Vector3(s*(m.dims[0]*0.5+0.55),0.1,m.seat[2])
func seat()->Vector3: return Vector3(m.seat[0],m.seat[1],m.seat[2])
func inside(p:Vector3,pad:=0.0)->bool: var l=global_transform.affine_inverse()*p; return absf(l.x)<m.dims[0]*0.5+pad and absf(l.z)<m.dims[2]*0.5+pad and l.y>-1.2 and l.y<m.dims[1]+0.3
func horn():
	if honk_t<=0.0 and Env.game: honk_t=1.2; Env.game.audio.at("horn_big" if kind in ["bus","truck"] else ("horn_rick" if kind=="rick" else "horn"),global_position)

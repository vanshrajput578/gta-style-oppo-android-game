class_name Player extends CharacterBody3D
var g; var p:Person; var car:Car; var last_car:Car; var yaw:=0.0; var down:=false; var running:=false; var fighting:=0.0; var hp:=1.0; var stamina:=1.0; var vel:=Vector3.ZERO; var cd:=0.0; var combo:=0; var combo_t:=0.0; var aim_t:=0.0; var aim_at=null; var has_gun:=false; var charge:=1.0; var enter_t:=0.0; var enter_car:Car; var regen_t:=0.0; var locked:=false; var down_t:=0.0; var wet_t:=0.0; var air:=0.0; var step_d:=0.0; var col:CollisionShape3D; var safe:=Vector3.ZERO; var safe_t:=0.0; var god:=false
func _init():
	col=CollisionShape3D.new(); var s=CapsuleShape3D.new(); s.radius=0.28; s.height=1.75; col.shape=s; col.position.y=0.885; add_child(col)
	collision_layer=8; collision_mask=1|2|4; floor_snap_length=0.35; floor_max_angle=0.95; floor_block_on_wall=true
func setup(game): g=game; p=Person.make("kabir"); add_child(p)
func pos()->Vector3: return car.global_position if car else global_position
func fwd()->Vector3: return car.global_basis.z if car else Vector3(sin(yaw),0,cos(yaw))
func speed()->float: return car.speed if car else Vector2(velocity.x,velocity.z).length()
func warp(q:Vector3,y:=0.0):
	if car: leave_car(true)
	global_position=q; yaw=y; vel=Vector3.ZERO; velocity=Vector3.ZERO; p.rotation.y=yaw; reset_physics_interpolation(); safe=q
	if g.cam: g.cam.snap()
func _physics_process(dt):
	if not g: return
	cd=maxf(0,cd-dt); fighting=maxf(0,fighting-dt); combo_t=maxf(0,combo_t-dt); charge=minf(1.0,charge+dt/1.6); aim_t=maxf(0,aim_t-dt); regen_t=maxf(0,regen_t-dt)
	if regen_t<=0.0 and hp<1.0 and not down: hp=minf(1.0,hp+dt*0.05)
	if car: _drive(dt); return
	if enter_t>0.0: _entering(dt); return
	if down: _fallen(dt); return
	_foot(dt)
func _foot(dt):
	var m=Vector2.ZERO if locked else Inp.move; var b=g.cam.yaw; var f=Vector3(sin(b),0,cos(b)); var r=Vector3(-cos(b),0,sin(b)); var want=f*m.y+r*m.x; var mag=clampf(m.length(),0,1); running=not locked and Inp.on("run") and mag>0.3 and stamina>0.02
	var sp=0.0
	if mag>0.08: sp=1.7 if mag<0.55 else (6.6 if running else 4.4)
	stamina=clampf(stamina+(-dt*0.13 if running else dt*0.22),0,1)
	var busy=(p.acting() or p.busy() and p.cur=="aim")
	if busy: sp*=0.25
	if want.length()>0.05: yaw=lerp_angle(yaw,atan2(want.x,want.z),1.0-exp(-11.0*dt))
	var h=want.normalized()*sp; var acc=22.0 if is_on_floor() else 6.0; vel.x=move_toward(vel.x,h.x,acc*dt*maxf(0.3,absf(vel.x-h.x)/maxf(0.01,Vector2(vel.x-h.x,vel.z-h.z).length()))); vel.z=move_toward(vel.z,h.z,acc*dt*maxf(0.3,absf(vel.z-h.z)/maxf(0.01,Vector2(vel.x-h.x,vel.z-h.z).length())))
	if is_on_floor():
		if air>0.35 and want.length()<0.1 and not down and not locked: p.replay("land",1.0,0.06)
		if air>0.55: Fx.dust(global_position); g.audio.at("land",global_position)
		if air>1.15: hurt((air-1.0)*0.45,global_position)
		air=0.0; vel.y=-0.6
		if not locked and Inp.tap("jump") and not busy: vel.y=5.1; p.replay("jump_run" if Vector2(vel.x,vel.z).length()>3.0 else "jump",1.0,0.07); g.audio.at("whoosh",global_position)
	else: vel.y-=14.0*dt; air+=dt
	velocity=vel; move_and_slide()
	if is_on_wall() and is_on_floor(): _step_up(want)
	var v=Vector2(get_real_velocity().x,get_real_velocity().z).length()
	if not locked:
		if Inp.tap("attack") and cd<=0.0: attack()
		if Inp.tap("gun") and has_gun and charge>=1.0: shoot()
		if Inp.tap("car"): try_enter()
	if aim_t>0.0 and aim_at and is_instance_valid(aim_at): var d=aim_at.global_position-global_position; yaw=lerp_angle(yaw,atan2(d.x,d.z),1.0-exp(-16*dt))
	p.rotation.y=yaw
	if not g.over and not ((p.acting() or p.busy() and p.cur in ["aim","land","wrench"])):
		if not is_on_floor() and air>0.12: p.play(p.cur if p.cur in ["jump","jump_run"] and vel.y>-3.0 else "fall")
		elif v<0.25: p.play("fight" if fighting>0.0 else (p.cur if locked and p.cur in ["talk","listen","phone"] else "idle"))
		elif v<2.6: p.pace("walk",v)
		elif v<5.3: p.pace("run",v)
		else: p.pace("sprint",v)
	step_d+=v*dt
	if step_d>(0.75 if v<2.6 else 1.25) and is_on_floor():
		step_d=0.0; g.audio.at("step_wet" if g.world.wet>0.4 else "step",global_position,-9.0)
		if g.world.wet>0.55 and v>3.0: Fx.splash(global_position,Vector3.ZERO)
	Env.save.stats.dist+=v*dt; _water(dt)
	safe_t-=dt
	if safe_t<0.0 and is_on_floor(): safe_t=1.0; safe=global_position
func _step_up(want:Vector3): # kerbs and low steps
	if want.length()<0.1: return
	var o=global_position+want.normalized()*0.45+Vector3(0,0.5,0); var q=PhysicsRayQueryParameters3D.create(o,o-Vector3(0,0.48,0),1); var h=get_world_3d().direct_space_state.intersect_ray(q)
	if h and h.normal.y>0.7 and h.position.y-global_position.y>0.03 and not test_move(global_transform.translated(Vector3(0,h.position.y-global_position.y+0.02,0)),want.normalized()*0.2): global_position.y=h.position.y+0.01
func _water(dt):
	if pos().y<-1.25: wet_t+=dt
	else: wet_t=0.0
	if wet_t>1.3: wet_t=0.0; g.washed()
func attack():
	fighting=4.0; var t=g.people.near(global_position,2.6,func(n): var d=n.global_position-global_position; return n!=self and n.state!="down" and (Vector3(sin(yaw),0,cos(yaw)).dot(d.normalized())>-0.2 or n.hostile) and n.follow==null)
	if t: var d=t.global_position-global_position; yaw=atan2(d.x,d.z)
	var k=combo%3; var move=[["punch_l","punch_r","kick"],["punch_l","hook","kick_round"],["punch_r","hook","kick_side"]][int(combo/3.0)%3][k]; combo=(combo+1) if combo_t>0.0 else 1
	if combo_t<=0.0: k=0; move="punch_l"
	combo_t=1.1; cd=0.36 if k<2 else 0.62; var rate=1.25 if k<2 else 1.15; p.replay(move,rate,0.05); if t and global_position.distance_to(t.global_position)>1.15: vel+=Vector3(sin(yaw),0,cos(yaw))*2.4; g.audio.at("whoosh",global_position,-6.0)
	get_tree().create_timer(Person.HIT[move]/rate,false).timeout.connect(_land.bind(k==2))
func _land(heavy:bool):
	if down or car: return
	var f=Vector3(sin(yaw),0,cos(yaw)); var t=g.people.near(global_position+f*0.7,1.45,func(n): return n.state!="down" and n.follow==null)
	if t: hit_person(t,0.60 if heavy else 0.34,heavy)
func hit_person(n,dmg:float,heavy:bool):
	if n.mission and not n.hostile and not n.cop: return
	n.strike(dmg*(1.0 if not n.boss else 0.4),global_position,heavy and not n.boss); g.cam.shake=maxf(g.cam.shake,0.45 if heavy else 0.25); Env.buzz(45 if heavy else 25); fighting=4.0; p.jolt(0.09 if heavy else 0.05); n.p.jolt(0.09 if heavy else 0.05)
	if n.cop: g.heat.crime("cop",global_position,n)
	elif not n.hostile: g.heat.crime("fight",global_position,n); g.people.panic(global_position,16.0)
func shoot():
	var f=g.cam.flat(); var best=null; var bs=1e9
	for n in g.get_tree().get_nodes_in_group("npcs"):
		if n.state in ["down","stun"] or n.follow or (n.mission and not n.hostile): continue
		var d=n.global_position-global_position; var l=d.length()
		if l>17.0 or l<0.4: continue
		var a=f.dot(d/l)
		if a<0.45 or not g.los(global_position+Vector3(0,1.4,0),n.global_position+Vector3(0,1.2,0)): continue
		var s=l*(1.6-a)*(0.35 if n.hostile or n.state=="fight" else (0.7 if n.cop else 1.6))
		if s<bs: bs=s; best=n
	charge=0.0; fighting=4.0; aim_t=0.7; aim_at=best; p.hand("pistol"); p.replay("aim",1.0,0.05); g.audio.at("zap",global_position)
	var a0=global_position+Vector3(0,1.42,0); var a1=best.global_position+Vector3(0,1.15,0) if best else a0+f*12.0
	if best: var d=best.global_position-global_position; yaw=atan2(d.x,d.z)
	Fx.arc(a0+Vector3(sin(yaw),0,cos(yaw))*0.6,a1)
	if best:
		best.zap()
		if best.cop: g.heat.crime("cop",global_position,best)
		elif not best.hostile: g.heat.crime("zap",global_position,best)
	g.people.panic(global_position,20.0); get_tree().create_timer(1.6,false).timeout.connect(func(): if aim_t<=0.0 and p.kit=="pistol": p.hand(""))
func hurt(d:float,from:Vector3):
	if god or down and down_t<0.3 or g.over: return
	hp-=d; regen_t=6.0; g.hud.flash_hurt(d); Env.buzz(60)
	if hp<=0.0: hp=0.0; g.knocked(); return
	if not car and d<0.3 and enter_t<=0.0 and not down: p.flinch(1.3)
func fall(v:Vector3):
	if god or car: return
	down=true; down_t=0.0; enter_t=0.0; vel=v; p.hand(""); p.replay("knock",1.1,0.05)
func _fallen(dt):
	down_t+=dt; vel.y-=14.0*dt; velocity=vel; move_and_slide()
	if is_on_floor(): vel=vel.move_toward(Vector3.ZERO,9.0*dt); vel.y=-0.5
	if g.over: return
	if down_t>1.5 and not p.rising(): p.rise(1.5)
	elif p.rising() and not p.busy(): down=false; p.play("idle")
	_water(dt)
# ------------------------------------------------ cars
func nearest_car(r:=3.4)->Car:
	var best:Car=null; var bd=r
	for c in get_tree().get_nodes_in_group("cars"):
		if c.health<=0.02 or c.has_meta("locked") or c.global_basis.y.y<0.4: continue
		var l=c.global_transform.affine_inverse()*global_position; var d=Vector2(maxf(0,absf(l.x)-c.m.dims[0]*0.5),maxf(0,absf(l.z)-c.m.dims[2]*0.5)).length()
		if d<bd and absf(l.y)<2.2: bd=d; best=c
	return best
func try_enter():
	var c=nearest_car()
	if c==null or c.speed>9.0 or (c.lane and c.lane.v>7.0): return
	begin_enter(c)
func begin_enter(c:Car):
	enter_car=c; enter_t=0.75; vel=Vector3.ZERO; p.hand("")
	if c.occupant!="" or c.lane!=null or c in g.heat.units: # someone is driving it
		var cop=c.kind=="police"; var L=c.lane; g.traffic.cars.erase(c); g.heat.units.erase(c); c.lane=null; c.ai=false; c.siren=false; c.occupant=""; c.stolen=true
		if L: c.enter_physics(c.global_basis.z*minf(L.v,2.0))
		if c.sdriver: c.sdriver.queue_free(); c.sdriver=null
		var n
		if cop: n=g.heat.officer(c.door(1.0 if c.kind=="police" else -1.0))
		else: n=g.people.passer(c.door(1.0)); n.info.brave=randf()<0.3
		n.fall((c.global_basis.x)*2.0+Vector3(0,1.0,0),false); g.audio.at("door",c.global_position); g.heat.crime("police_car" if cop else "steal",global_position,n)
	elif c.parked and not c.has_meta("mine"): c.stolen=true; g.heat.crime("steal_parked",global_position,null)
	c.parked=false; c.throttle=0.0; c.brake=1.0; g.traffic.parked.erase(c)
	if c.has_meta("slot"): g.traffic.used.erase(c.get_meta("slot"))
	p.play("enter",1.0,0.12); g.audio.at("door",c.global_position)
func _entering(dt):
	enter_t-=dt
	if not is_instance_valid(enter_car): enter_t=0.0; return
	var s=-1.0; var l=enter_car.global_transform.affine_inverse()*global_position
	if l.x>0 and enter_car.kind!="rick": s=1.0
	var d=enter_car.door(s); var q=global_position.lerp(d,1.0-exp(-9.0*dt)); global_position=Vector3(q.x,global_position.y,q.z); var to=enter_car.global_position-global_position; yaw=lerp_angle(yaw,atan2(to.x,to.z),1.0-exp(-12*dt)); p.rotation.y=yaw
	if enter_t<=0.0: sit(enter_car)
func sit(c:Car):
	car=c; last_car=c; c.driver=self; c.lane=null; c.ai=false; c.occupant=""; c.parked=false; g.traffic.cars.erase(c); g.traffic.parked.erase(c); c.enter_physics(Vector3.ZERO); c.can_sleep=false; enter_t=0.0; down=false; col.disabled=true; collision_layer=0; g.audio.at("door",c.global_position)
	if c.has_meta("mine"): c.tune={engine=Env.save.car.engine,brakes=Env.save.car.brakes,tyres=Env.save.car.tyres}
	Player.seat_in(p,c,0); g.on_enter(c)
static func seat_in(who:Person,c:Car,i:int): # 0 driver, 1 front passenger, 2/3 rear
	who.reparent(c,false); var s=c.seat(); var q=s
	if i==1: q=Vector3(-s.x if absf(s.x)>0.1 else 0.0,s.y,s.z if c.kind!="rick" else s.z-0.95)
	if i>=2: q=Vector3((0.36 if i==2 else -0.36),s.y+0.02,s.z-(0.95 if c.kind not in ["bus","coupe"] else 1.8))
	who.position=q-Vector3(0,who.hip-0.10,0.06); who.rotation=Vector3.ZERO; who.play("drive" if i==0 else ("ride" if c.kind!="rick" else "sit"),1.0,0.0); who.reset_physics_interpolation()
func _drive(dt):
	if not is_instance_valid(car): car=null; g.world.gset("g_head",Vector4()); g.washed(); return
	global_position=car.global_position; var c=car; var v=c.fwd_speed
	var hz=c.global_basis.z; g.world.gset("g_head",Vector4(c.global_position.x+hz.x*c.m.dims[2]*0.5,c.global_position.y,c.global_position.z+hz.z*c.m.dims[2]*0.5,g.world.night)); g.world.gset("g_headdir",Vector3(hz.x,0,hz.z).normalized())
	if locked or g.over: c.throttle=0; c.brake=1.0; c.steer=0; c.handbrake=true
	else:
		c.steer=-clampf(Inp.move.x,-1,1); var gas=Inp.on("gas"); var br=Inp.on("brake"); c.handbrake=Inp.on("hand"); c.throttle=0; c.brake=0
		if gas and v<-1.5 or br and not gas and v>1.2: c.brake=1.0
		elif gas: c.throttle=1.0
		elif br: c.throttle=-1.0
		if Inp.on("horn"): c.horn()
		if Inp.tap("car"):
			var mv=c.linear_velocity; var sp=c.speed; leave_car()
			if sp>=5.5: fall(mv*0.45+Vector3(0,2.2,0)); hurt(clampf((sp-5.5)*0.012,0.04,0.3),c.global_position) # jump out of a moving car
			return
	p.play("drive_l" if c.steer>0.35 else ("drive_r" if c.steer<-0.35 else "drive"),1.0,0.25); Env.save.stats.dist+=c.speed*dt; c.lights(g.world.is_dark() or g.world.rain>0.4)
	if g.world.wet>0.4 and c.speed>9.0 and c.grounded>=3 and Engine.get_physics_frames()%(9 if Env.cfg.quality<2 else 5)==0:
		for i in [2,3]:
			Fx.splash(c.wheels[i].n.global_position-Vector3(0,c.m.r*0.9,0),-c.global_basis.z*2.0+c.global_basis.x*(1.4 if i==3 else -1.4))
	if c.slip>0.35 and c.grounded>=2 and Engine.get_physics_frames()%6==0 and g.world.wet<0.5: Fx.dust(c.wheels[2+randi()%2].n.global_position-Vector3(0,c.m.r*0.8,0),Color(0.75,0.74,0.72,0.22))
	if c.health<=0.03: Env.say("The engine is dead. Get out and find another ride."); c.health=0.02
	_water(dt)
func leave_car(force:=false):
	g.world.gset("g_head",Vector4())
	var c=car; car=null; c.driver=null; c.can_sleep=true; c.throttle=0; c.steer=0; c.brake=1.0; c.handbrake=false; col.disabled=false; collision_layer=8; p.reparent(self,false); p.position=Vector3.ZERO; var out=c.door(-1.0); var h=Vector3(0,1.0,0); var ok=false
	for s in [-1.0,1.0]:
		var d=c.door(s); var q=PhysicsShapeQueryParameters3D.new(); q.shape=col.shape; q.transform=Transform3D(Basis(),d+Vector3(0,1.05,0)); q.collision_mask=1|2; q.exclude=[c.get_rid()]
		if get_world_3d().direct_space_state.intersect_shape(q,1).is_empty(): out=d; ok=true; break
	if not ok: out=c.global_position+Vector3(0,c.m.dims[1]+0.1,0)
	global_position=out+Vector3(0,0.12,0); yaw=atan2(c.global_basis.z.x,c.global_basis.z.z); p.rotation=Vector3(0,yaw,0); vel=c.linear_velocity*0.5; reset_physics_interpolation(); p.reset_physics_interpolation(); p.play("idle")
	if not force: g.audio.at("door",c.global_position)
	if not c.mission and c not in g.traffic.parked and not c.has_meta("mine"): g.traffic.parked.append(c)
	g.on_exit(c)

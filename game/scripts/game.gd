class_name Game extends Node3D
# Ties the systems together: interactions, collisions with people, routes, respawns, collectibles, saving.
signal over_done
var world:World; var roads:Roads; var player:Player; var cam:Cam; var traffic:Traffic; var people:People; var heat:Heat; var story:Story; var audio; var hud; var booting:=true; var over:=false; var prompt={}; var waypoint=null; var route:PackedVector3Array=PackedVector3Array(); var rt:=0.0; var save_t:=30.0; var spots:Array=[]; var lanterns:Array=[]; var mycar:Car; var poi={}; var marks:Array=[]; var played:=0.0; var strike_at:=0.0; var wedge:=0.0; var tut={}; var talk_n=null
func _arc(t:float)->Vector3: # road spot along Marine Arc
	var l=[]
	for i in roads.edges.size():
		if roads.edges[i].cls=="arc" and roads.edges[i].len>30: l.append(i)
	var i=l[int(t*l.size())%l.size()]; var q=roads.at(i,roads.edges[i].len*fmod(t*l.size(),1.0)); return Vector3(q[0].x,0,q[0].y)
func v3(k:String,y:=0.0)->Vector3: var q=world.city.poi[k]; return Vector3(q.x,y+q.get("y",0.0),q.z)
func setup(w:World,a,h):
	Env.game=self; world=w; audio=a; hud=h; roads=Roads.new(); roads.setup(w.city); poi=w.city.poi
	cam=Cam.new(); cam.g=self; add_child(cam); player=Player.new(); add_child(player); player.setup(self); people=People.new(); add_child(people); people.setup(self); traffic=Traffic.new(); add_child(traffic); traffic.setup(self); heat=Heat.new(); add_child(heat); heat.setup(self); story=Story.new(); add_child(story); story.setup(self); cam.current=true
	world.hour=Env.save.hour; world.day=Env.save.day; make_lanterns(); build_spots(); player.has_gun=Env.save.mission>=7
	var st=front("home",3.0); player.warp(st[0],st[1]+PI)
	if Env.save.mission==0 and Env.save.done.is_empty(): var b=front("busstation",2.0); player.warp(b[0],b[1]); world.hour=17.4
	else: spawn_mycar(roadside("home"),roadside_yaw("home"))
	cam.snap()
func ready_to_play(): booting=false
func front(k:String,out:=2.0)->Array: # standing spot on the pavement in front of a door, and the yaw facing the street
	var q=poi[k]; var d=Vector2(q.x-q.dx,q.z-q.dz).normalized(); return [Vector3(q.dx+d.x*out,0.15,q.dz+d.y*out),atan2(d.x,d.y)]
func roadside(k:String)->Vector3: var q=poi[k]; return Vector3(q.x,0.0,q.z)
func roadside_yaw(k:String)->float: return poi[k].yaw+PI*0.5
func roadside_dir(p:Vector3)->Vector3: var n=roads.nearest(p); var q=roads.at(n[0],n[1]); var h:Vector2=q[1]; var side=Vector2(p.x,p.z)-q[0]; return Vector3(h.x,0,h.y) if roads.left(h).dot(side)>0 else Vector3(-h.x,0,-h.y)
func curb(p:Vector3,back:=0.0)->Array: # parking spot at the left kerb near p: [position, direction]
	var n=roads.nearest(p); var e=roads.edges[n[0]]; var q=roads.at(n[0],n[1]); var h:Vector2=q[1]; var d=0 if roads.left(h).dot(Vector2(p.x,p.z)-q[0])>0 else 1; var s=clampf(n[1] if d==0 else e.len-n[1],roads.ends(n[0],d)[0]+4.0,roads.ends(n[0],d)[1]-4.0)-back; var l=roads.lane_at(n[0],d,0,s,e.hw-roads.lane_off(n[0],0)-1.15); return [Vector3(l[0].x,l[0].y,l[0].z),Vector3(l[1].x,0,l[1].y)]
func spawn_mycar(p:Vector3,_y:=0.0)->Car:
	if player.car and player.car==mycar: player.leave_car(true)
	if is_instance_valid(mycar): mycar.queue_free()
	var c=Env.save.car; var a=curb(p); traffic.clear_near(a[0]+a[1]*7.0,17.0); mycar=Car.make(c.kind,Color(c.paint[0],c.paint[1],c.paint[2])); add_child(mycar); mycar.place(a[0]+Vector3(0,0.1,0),a[1]); mycar.set_meta("mine",true); mycar.mission=true; mycar.health=maxf(0.4,c.health); mycar.repair() if mycar.health>0.9 else mycar.hurt(0.0); mycar.hold(); return mycar
func move_mycar(p:Vector3,d:Vector3): # make room when a mission vehicle needs the player's parking spot
	if is_instance_valid(mycar) and mycar!=player.car and mycar.global_position.distance_to(p)<9.0:
		var a=curb(p,13.0); mycar.enter_physics(Vector3.ZERO); mycar.place(a[0]+Vector3(0,0.1,0),a[1] if a[1].length()>0.1 else d); mycar.hold()
func los(a:Vector3,b:Vector3)->bool: return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a,b,1)).is_empty()
func _physics_process(dt):
	Inp.poll(player.car!=null)
	if booting: return
	played+=dt; Env.save.stats.played+=dt; RenderingServer.global_shader_parameter_set("g_player",player.pos()); _runover(); _prompt(); _gps(dt); _lanterns(); save_t-=dt
	if save_t<0.0: save_t=30.0; persist()
	_tutor()
	if Inp.tap("view"): cam.view=(cam.view+1)%3
	Inp.done.call_deferred()
func persist():
	Env.save.hour=world.hour; Env.save.day=world.day
	if is_instance_valid(mycar): Env.save.car.health=mycar.health
	Env.store()
func movers()->Array:
	var l:Array=traffic.cars+heat.units+get_tree().get_nodes_in_group("racers")
	if player.car and player.car not in l: l.append(player.car)
	elif is_instance_valid(player.last_car) and not player.last_car.freeze and player.last_car not in l: l.append(player.last_car)
	return l
func _runover():
	var ns=get_tree().get_nodes_in_group("npcs")
	for c in movers():
		if not is_instance_valid(c): continue
		var v:Vector3=c.last_v if c.freeze else c.linear_velocity; var s=v.length()
		if s<2.6: continue
		for n in ns:
			if n.state=="down" and n.t<1.0 or absf(n.global_position.x-c.global_position.x)>6.5 or absf(n.global_position.z-c.global_position.z)>6.5: continue
			if not c.inside(n.global_position,0.12): continue
			if n.follow or (n.mission and not n.hostile): n.global_position+=c.global_basis.x*(0.3 if (c.global_transform.affine_inverse()*n.global_position).x>0 else -0.3); continue
			var side=(n.global_position-c.global_position); side.y=0
			if n.state=="down": continue
			n.hp-=s*0.11; n.fall(v*0.55+side.normalized()*2.0+Vector3(0,2.4+s*0.10,0),s>9.0); audio.at("thud",n.global_position)
			if c==player.car:
				c.linear_velocity*=0.93; cam.shake=maxf(cam.shake,0.4)
				if not n.hostile: heat.crime("runover",n.global_position,n); people.panic(n.global_position,24.0)
				story.on_hit_person()
			elif c.lane and c.freeze: c.lane.v*=0.3; c.lane.stop=2.0
		if player.car==null and not player.down and player.enter_t<=0.0 and s>3.2 and c!=player.enter_car and c.inside(player.global_position,0.10): player.hurt(clampf((s-3.0)*0.035,0.03,0.6),c.global_position); player.fall(v*0.5+Vector3(0,2.6,0)); audio.at("thud",player.global_position); cam.shake=0.6
func on_crash(c:Car,o,f:float):
	var me=c==player.car or (o is Car and o==player.car)
	if me or c.global_position.distance_to(player.pos())<70.0: audio.at("crash" if f>5.0 else "bump",c.global_position,linear_to_db(clampf(f/9.0,0.25,1.2)))
	if f>4.5: Fx.sparks(c.global_position+Vector3(0,0.6,0)+c.global_basis.z*c.m.dims[2]*0.45*(1.0 if c.fwd_speed>=0 else -1.0))
	if c==player.car:
		cam.shake=clampf(maxf(cam.shake,f*0.07),0,1.1); Env.buzz(int(clampf(f*9,20,140))); story.on_crash(f)
		if f>14.0: player.hurt((f-13.0)*0.02,c.global_position-c.global_basis.z)
		if o is Car:
			if o.kind=="police" and o.siren and f>3.5: heat.crime("ram",c.global_position,null)
			elif o.lane:
				o.lane.angry=2.5; o.honk_t=0; o.horn()
				if f>7.0: heat.crime("crash",c.global_position,null)
func on_enter(c:Car):
	audio.engine(c); cam.idle=9.0; hud.relayout(); story.on_enter(c)
	if c.has_meta("mine"): return
	if c.kind in ["taxi","ambulance","bus"] and story.active=="" and c.kind not in tut: tut[c.kind]=true; Env.say({"taxi":"Taxi shifts start at the Clock Tower rank","ambulance":"Rescue shifts start at City Hospital","bus":"Bus shifts start at the Bus Station"}[c.kind])
func on_exit(c:Car): audio.engine(null); hud.relayout(); story.on_exit(c)
# ---------------------------------------------- things you can do here
func build_spots():
	for s in spots:
		if is_instance_valid(s.get("node")):
			s.node.queue_free()
	spots.clear()
	add_spot("garage",roadside("garage"),4.5,"RANE MOTORS","Open garage",Color(1.0,0.62,0.14),func(): hud.open_garage(),"wrench")
	add_spot("taxi",curb(v3("clocktower"))[0],3.6,"TAXI SHIFT","Start taxi shift",Color(0.98,0.78,0.12),func(): story.start_job("taxi"),"taxi")
	add_spot("courier",roadside("ledger"),3.6,"BAY LEDGER COURIER","Start courier run",Color(0.45,0.75,0.95),func(): story.start_job("courier"),"box")
	add_spot("rescue",roadside("hospital"),3.6,"RESCUE SHIFT","Start rescue shift",Color(0.95,0.35,0.35),func(): story.start_job("rescue"),"cross")
	add_spot("bus",roadside("busstation"),3.6,"BUS SHIFT","Start bus shift",Color(0.35,0.80,0.62),func(): story.start_job("bus"),"bus")
	add_spot("race",roadside("fuel_palm"),3.6,"MARINE ARC SPRINT","Start street race",Color(0.95,0.45,0.75),func(): story.start_job("race"),"flag")
func add_spot(id:String,p:Vector3,r:float,title:String,text:String,c:Color,cb:Callable,icon:String):
	var m=Fx.marker(c,r*0.55,2.6); add_child(m); m.global_position=p+Vector3(0,1.32,0); spots.append({id=id,pos=p,r=r,title=title,text=text,cb=cb,node=m,icon=icon,col=c})
func _prompt():
	prompt={}; var pp=player.pos()
	if over or player.locked or player.down or player.enter_t>0.0: _spots(false); return
	_spots(story.active=="")
	for u in story.uses:
		if pp.distance_to(u.pos)<u.r and (not u.get("foot",true) or player.car==null): prompt={text=u.text,cb=u.cb}; break
	var c=player.car # a vehicle that is properly wedged can be put back on the road
	if c and not player.locked and c.throttle!=0.0 and c.speed<0.9: wedge+=get_physics_process_delta_time() if Engine.is_in_physics_frame() else get_process_delta_time()
	elif c==null or c.speed>2.5: wedge=0.0
	if prompt.is_empty() and wedge>3.0: prompt={text="Free the car",cb=func(): wedge=0.0; player.car.recover(true)}
	if prompt.is_empty() and story.active=="":
		var m=story.next_mission()
		if m and pp.distance_to(m.pos)<4.6 and player.speed()<4.0: prompt={text="Start: "+m.title,cb=func(): story.start(m.i)}
		for s in spots:
			if prompt.is_empty() and Vector2(pp.x-s.pos.x,pp.z-s.pos.z).length()<s.r and player.speed()<5.0:
				prompt={text=s.text,cb=s.cb}
	if prompt.is_empty() and player.car==null and player.fighting<=0.0:
		var n=people.near(pp,2.3,func(n): return n.state in ["work","walk","idle"] and not n.hostile and n.info.lines.size()>0)
		if n: prompt={text="Talk to "+n.info.name.split(" ")[0],cb=talk.bind(n)}
	if prompt.size() and Inp.tap("use"): Inp.hit.erase("use"); prompt.cb.call()
func _spots(on:bool): for s in spots: s.node.visible=on and s.pos.distance_to(cam.global_position)<160.0
func talk(n):
	n.after=n.state if n.state!="idle" else "walk"; n.state="talk"; n.t=0; n.talk_t=4.6; var i=int(n.info.get("li",randi()%n.info.lines.size())); n.info.li=(i+1)%n.info.lines.size(); hud.subtitle(n.info.name+", "+n.info.job,n.info.lines[i],4.6); audio.at("mumble_f" if n.info.arch.ends_with("_f") else "mumble_m",n.global_position)
	if not n.info.has("key"): return
	if n.info.key not in Env.save.met and float(n.info.key) not in Env.save.met: Env.save.met.append(n.info.key); Env.save.rep=int(Env.save.rep)+1; if Env.save.met.size() in [5,15,30,50]: Env.pay(100*Env.save.met.size()/5,"%d neighbours met"%Env.save.met.size())
func _gps(dt):
	rt-=dt
	if rt>0.0: return
	rt=0.8; var goal=story.target_pos()
	if goal==null: goal=waypoint
	if waypoint!=null and player.pos().distance_to(waypoint)<14.0: waypoint=null; Env.say("Waypoint reached")
	if goal==null or player.pos().distance_to(goal)<18.0: route=PackedVector3Array(); return
	route=roads.route(player.pos(),goal,false)
# ---------------------------------------------- collectibles: 20 paper lanterns
func make_lanterns():
	var P=[]; var c=v3("clocktower"); P.append(c+Vector3(-9,1.1,6)); P.append(v3("lighthouse")+Vector3(6,1.1,6)); P.append(v3("viewpoint")+Vector3(0,1.1,3)); P.append(v3("park")+Vector3(10,1.1,14)); P.append(v3("dock_yard")+Vector3(4,1.1,36))
	for i in 15: var id=(i*53+17)%maxi(1,roads.foot.get_point_count()); P.append(roads.foot.get_point_position(id)+Vector3(1.6 if i%2 else -1.6,1.0,1.4 if i%3 else -1.4))
	for i in P.size():
		if i in Env.save.lanterns or float(i) in Env.save.lanterns: lanterns.append(null); continue
		var n=Node3D.new(); var m=MeshInstance3D.new(); var s=SphereMesh.new(); s.radius=0.24; s.height=0.52; s.radial_segments=12; s.rings=6; m.mesh=s; var t=StandardMaterial3D.new(); t.albedo_color=Color(1,0.55,0.18); t.emission_enabled=true; t.emission=Color(1,0.42,0.10); t.emission_energy_multiplier=2.6; m.material_override=t; n.add_child(m); add_child(n); n.global_position=P[i]; n.set_meta("p",P[i]); lanterns.append(n)
func _lanterns():
	if Engine.get_physics_frames()%6: return
	var pp=player.pos()+Vector3(0,0.9,0)
	for i in lanterns.size():
		var n=lanterns[i]
		if n==null: continue
		var d=n.global_position.distance_to(pp); n.visible=d<120.0
		if d<1.7 or player.car and d<3.0:
			lanterns[i]=null; n.queue_free(); Env.save.lanterns.append(i); audio.ui("lantern"); Env.pay(150,"Paper lantern %d of 20"%Env.save.lanterns.size())
			if Env.save.lanterns.size()==20: Env.pay(5000,"All lanterns found")
# ---------------------------------------------- setbacks
func knocked(): Env.save.stats.knocked+=1; setback("KNOCKED OUT","hospital",0.10,"Treatment at City Hospital")
func detained(): Env.save.stats.detained+=1; setback("DETAINED","police",0.15,"Fine paid at the police station")
func washed(): # fell in the sea: put the player (and car) back on the nearest road
	var c=player.car; await hud.fade(1.0,0.35)
	if c and is_instance_valid(c): c.recover(true)
	else: player.warp(roads.side_point(player.safe),player.yaw)
	audio.ui("splash"); hud.fade(0.0,0.5)
func setback(title:String,where:String,cut:float,why:String):
	if over: return
	over=true; player.locked=true; Engine.time_scale=0.35; audio.ui("fail"); hud.big(title,Color(0.93,0.33,0.30)); var had=story.active
	if player.car==null: player.p.replay("faceplant" if title=="KNOCKED OUT" else "handsup")
	await get_tree().create_timer(2.6,true,false,true).timeout
	Engine.time_scale=1.0; await hud.fade(1.0,0.5); story.fail(title.capitalize()); heat.wipe(); over=false; player.down=false; player.hp=1.0; player.fighting=0.0
	var f=front(where,3.0); player.warp(f[0],f[1]); player.p.play("idle"); player.locked=false; var cost=mini(int(Env.save.money*cut),2000)
	world.hour=fmod(world.hour+1.0,24.0); traffic.clear_near(f[0],18.0)
	if had=="" and cost>0: Env.pay(-cost,why)
	if not is_instance_valid(mycar) or mycar.health<0.1 or mycar.global_position.distance_to(player.global_position)>60.0: spawn_mycar(f[0])
	hud.fade(0.0,0.6); persist(); over_done.emit()
func _tutor():
	if hud==null: return
	if played>2.0 and not tut.has("move") and Env.save.mission==0: tut["move"]=true; hud.tip("Left thumb to move, right thumb to look around")
	if player.car and not tut.has("drive"): tut["drive"]=true; if Env.save.mission<=1: hud.tip("Steer on the left. Accelerate and brake on the right. Traffic keeps to the left.")
	if heat.level>0 and not tut.has("heat"): tut["heat"]=true; hud.tip("Break line of sight and stay out of the search area until the lights stop.")
func _exit_tree():
	if Env.game==self: Env.game=null

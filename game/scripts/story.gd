class_name Story extends Node
# Missions and shift work, written as short scripts. Every helper returns false when the mission ends early, so scripts simply unwind.
signal finished(id,ok)
var g; var active:=""; var token:=0; var objective:=""; var target=null; var marker:MeshInstance3D; var timer:=-1.0; var timer_label:=""; var failed:=""; var uses:Array=[]; var made:Array=[]; var bar=null; var hint={}; var count_txt:=""; var last_start:=-1; var job:=""; var score:=0; var patient:=-1.0; var crash_cb=null; var skip:=false; var cut:=false; var need:Car=null; var tm:=0.0
const NAMES={"K":"Kabir","T":"Tara","J":"Joss","M":"Meher","N":"Inspector Kulkarni","D":"Dev Malhar","B":"Biscuit","G":"Malhar's man","V":"Vendor"}
const LIST=[["First Rain","busstation"],["Tea Round","garage"],["Loan Day","garage"],["Red Line","fuel_palm"],["Night Ambulance","hospital"],["Paper Trail","cafe"],["Dock Nine","ledger"],["The Long Bus","busstation"],["Broadcast","cafe"],["Open the Gates","garage"]]
const PAY=[300,450,700,900,1000,1100,1500,1600,2000,5000]
func setup(game): g=game
func next_mission():
	var i=int(Env.save.mission)
	if i>=LIST.size(): return null
	return {i=i,title=LIST[i][0],pos=g.front("busstation",2.0)[0] if i==0 else g.roadside(LIST[i][1])}
func target_pos():
	if active!="": return null if target==null else (target if target is Vector3 else (target.global_position if is_instance_valid(target) else null))
	var m=next_mission(); return m.pos if m and g.waypoint==null else null
func _physics_process(dt):
	if g==null or g.booting: return
	tm+=dt
	if timer>0.0 and not cut:
		timer=maxf(0,timer-dt)
		if timer<=0.0: fail("Out of time")
	if active!="" and need!=null:
		if not is_instance_valid(need) or need.health<=0.03: fail("The vehicle was wrecked")
	var tp=target_pos()
	if tp==null or cut:
		if marker:
			marker.visible=false
	else:
		if marker==null: marker=Fx.marker(Color(1.0,0.66,0.16),1.7,7.0); g.add_child(marker)
		marker.visible=true; marker.global_position=tp+Vector3(0,3.5 if target==null or target is Vector3 else 5.0,0)
	if skip and Inp.tap("use"): skip=false
func start(i:int):
	if active!="": return
	last_start=i; _begin(LIST[i][0]); g.hud.big(LIST[i][0].to_upper(),Color(1,0.72,0.25),"MISSION %d"%(i+1)); g.audio.ui("start"); g.heat.wipe(); var ok=await call("m%d"%i)
	await _end(ok)
	if ok:
		if Env.save.mission==i: Env.save.mission=i+1
		if LIST[i][0] not in Env.save.done: Env.save.done.append(LIST[i][0])
		Env.save.score=int(Env.save.score)+1000*(i+1); g.audio.ui("pass"); g.hud.big("MISSION PASSED",Color(0.45,0.90,0.70),LIST[i][0]); Env.pay(PAY[i]); g.persist(); finished.emit(LIST[i][0],true)
		if i==9: g.hud.ending()
	else: finished.emit(LIST[i][0],false); g.hud.mission_failed(LIST[i][0],failed,func(): retry(i))
func retry(i:int):
	var p=next_mission(); var at=g.roadside(LIST[i][1]); var f=g.front(LIST[i][1],2.5); g.heat.wipe(); g.player.hp=1.0; g.player.warp(f[0],f[1])
	if i>0: g.spawn_mycar(at)
	await get_tree().physics_frame; start(i)
func _begin(n:String): active=n; token+=1; failed=""; objective=""; target=null; timer=-1.0; uses.clear(); bar=null; hint={}; count_txt=""; need=null; g.waypoint=null
func _end(_ok:bool):
	g.cam.unframe(); g.player.locked=false; cut=false; skip=false; g.hud.cinema(false); g.heat.lock_level=-1; g.heat.enabled=true; g.world.weather_locked=false; g.traffic.density=1.0; crash_cb=null; patient=-1.0; g.audio.mood("")
	for n in made:
		if not is_instance_valid(n): continue
		if n is Car:
			n.mission=false; n.siren=false; n.remove_from_group("racers")
			if n.has_meta("locked"): n.remove_meta("locked")
			if n==g.player.car or n.has_meta("mine"): continue
			n.ai=false; g.traffic.parked.append(n)
		elif n is Npc:
			if n.has_meta("in"): # still aboard: the body belongs to the vehicle now
				if is_instance_valid(n.p): n.p.queue_free()
				n.queue_free(); continue
			if n.hostile and n.state=="down": n.dead=true
			get_tree().create_timer(6.0,false).timeout.connect(n.queue_free)
		else: n.queue_free()
	if g.player.car: g.player.car.siren=false
	g.player.p.hand(""); made.clear(); active=""; job=""; objective=""; target=null; timer=-1.0; uses.clear(); bar=null; hint={}; count_txt=""; need=null; g.route=PackedVector3Array()
func fail(why:String): if active!="" and failed=="": failed=why
func on_hit_person(): if patient>=0: patient=maxf(0,patient-0.05)
func on_crash(f:float): if crash_cb and f>3.0: crash_cb.call(f)
func on_enter(_c): pass
func on_exit(_c): pass
# ------------------------------------------------------------- script helpers
func wait(cond:Callable)->bool:
	var my=token
	while true:
		await get_tree().physics_frame
		if not is_inside_tree() or my!=token or failed!="": return false
		if get_tree().paused: continue
		if cond.call(): return true
	return false
func secs(t:float)->bool: var e=tm+t; return await wait(func(): return tm>=e)
func set_obj(text:String,tgt=null,h:={}): objective=text; target=tgt; hint=h; g.rt=0.0
func goto(p:Vector3,text:String,r:=5.0,mode:="any",stop:=false)->bool: # mode: any, foot, car
	set_obj(text,p,{type="goto",pos=p,r=r,mode=mode,stop=stop}); return await wait(func(): var d=g.player.pos()-p; return Vector2(d.x,d.z).length()<r and absf(d.y)<5.0 and (mode=="any" or (mode=="foot")==(g.player.car==null)) and (not stop or g.player.speed()<1.5) and (need==null or g.player.car==need or mode=="foot"))
func use(p:Vector3,text:String,obj:String,r:=2.4)->bool:
	set_obj(obj,p,{type="use",pos=p,r=r}); var done=[false]; uses.append({pos=p,r=r,text=text,cb=func(): done[0]=true}); var ok=await wait(func(): return done[0]); uses.clear(); return ok
func board(c:Car,text:String)->bool: set_obj(text,c,{type="board",car=c}); return await wait(func(): return g.player.car==c)
func car(kind:String,p:Vector3,dir=null,col=null,locked:=false)->Car:
	var a=[p,dir] if dir!=null else g.curb(p); g.traffic.clear_near(a[0]+a[1]*8.0,20.0); g.move_mycar(a[0],a[1]); var c=Car.make(kind,col); g.add_child(c); c.place(a[0]+Vector3(0,0.12,0),a[1]); c.mission=true; c.hold(); made.append(c)
	if locked: c.set_meta("locked",true)
	return c
func npc(arch:String,nm:String,p:Vector3,yaw:=0.0,st:="idle")->Npc: var n=g.people.special(arch,nm,p,yaw,st); made.append(n); return n
func thug(p:Vector3,opt:={})->Npc:
	var n=npc(opt.get("arch","goon"),opt.get("name","Malhar's man"),p,randf()*TAU); n.hostile=true; n.hp=opt.get("hp",0.9); n.gun=opt.get("gun",false); n.tag=opt.get("tag",""); n.boss=opt.get("boss",false); n.foe=g.player; n.state=opt.get("st","fight"); return n
func fight(list:Array,text:String)->bool:
	var tot=list.size(); target=null; hint={type="fight",foes=list}; objective=text
	return await wait(func():
		var up=list.filter(func(n): return is_instance_valid(n) and not (n.state=="down" and n.hp<=0.0)); count_txt="%d of %d down"%[tot-up.size(),tot]
		if up.size(): target=up[0]
		if up.is_empty(): count_txt=""
		return up.is_empty())
func lines(l:Array,a=null,b=null)->bool: # conversation. With two people it is framed as a scene, otherwise it plays as a call while you move
	var scene=a!=null; cut=scene; var P=g.player
	if scene:
		g.hud.cinema(true); P.locked=true
		if P.car: P.car.brake=1.0
	for i in l.size():
		var who=l[i][0]; var txt=l[i][1]; var dur=clampf(1.4+txt.length()*0.052,2.2,7.0); g.hud.subtitle(NAMES.get(who,who),txt,dur,not scene and who!="K")
		if scene:
			var me=P.p; var o=a; var pp=P.global_position if P.car==null else P.car.global_position
			if P.car==null and is_instance_valid(o): var d=o.global_position-pp; P.yaw=atan2(d.x,d.z); o.yaw=atan2(-d.x,-d.z); if o.state not in ["idle"]: o.state="idle"
			var sp=who=="K"; me.play("talk" if sp and P.car==null else (me.cur if P.car else "listen")); _pose(a,not sp and (b==null or who!=b.get_meta("sp","")),b); if b and is_instance_valid(b): _pose(b,who==b.get_meta("sp","?"))
			var tgt=(b if b and who==b.get_meta("sp","?") else o); var A=tgt.global_position if not sp else pp; var B=pp if not sp else tgt.global_position; var dir=(B-A); dir.y=0; dir=dir.normalized() if dir.length()>0.1 else Vector3(0,0,1); var side=dir.cross(Vector3.UP); var high=1.56 if sp or not is_instance_valid(tgt) else tgt.p.height*0.90; var from=A+dir*2.05+side*0.75+Vector3(0,high+0.04,0); if i%3==2: from=A+dir*3.3+side*2.0+Vector3(0,1.75,0)
			var hq=PhysicsRayQueryParameters3D.create(A+Vector3(0,high,0),from,1); var hit=g.get_world_3d().direct_space_state.intersect_ray(hq); if hit: from=(A+Vector3(0,high,0)).lerp(hit.position,0.85)
			g.cam.frame(from,A+Vector3(0,high-0.03,0),42.0)
		elif who!="K": g.audio.ui("radio_click")
		skip=true; var e=tm+dur; var ok=await wait(func(): return tm>=e or not skip); skip=false
		if not ok: g.hud.cinema(false); g.cam.unframe(); P.locked=false; cut=false; return false
	if scene: g.hud.cinema(false); g.cam.unframe(); P.locked=false; cut=false; P.p.play("idle") if P.car==null else null
	g.hud.subtitle("","",0.0); return true
func _pose(n,sp:bool,_b=null): if n and is_instance_valid(n): n.state="scene"; n.p.play("talk" if sp else "listen",1.0,0.25)
func seat(n:Npc,c:Car,i:int): # put a person in the car
	n.state="seated"; n.yaw=0.0; n.collision_layer=0; n.set_meta("in",c); Player.seat_in(n.p,c,i)
func unseat(n:Npc,p:Vector3): n.p.reparent(n,false); n.p.position=Vector3.ZERO; n.p.rotation=Vector3.ZERO; n.collision_layer=4; n.global_position=p; n.state="idle"; n.remove_meta("in"); n.reset_physics_interpolation(); n.p.reset_physics_interpolation()
func pick_up(n:Npc,c:Car,i:int,text:String,nm:="")->bool:
	if not await goto(n.global_position,text,8.5,"car",true): return false
	n.state="walk"; n.path=[[c.door(1.0 if i!=1 else 1.0),false,-1]]; n.pi=0; n.spd=2.4; var e=tm+4.0; if not await wait(func(): return n.pi>=1 or tm>e or n.dist(c.global_position)<2.0): return false
	g.audio.at("door",c.global_position); seat(n,c,i); return true
func drop(n:Npc,c:Car): g.audio.at("door",c.global_position); unseat(n,c.door(1.0)+Vector3(0,0.14,0))
func racer(c:Car,path:PackedVector3Array,v:float,who:="goon"): # computer driver for a mission car
	c.ai=true; c.add_to_group("racers"); c.occupant=who; c.set_meta("path",path); c.set_meta("pi",0); c.set_meta("v",v); c.enter_physics(Vector3.ZERO); c.can_sleep=false; var d=Person.make(who); g.add_child(d); Player.seat_in(d,c,0); c.sdriver=d; _drive_ai(c,token)
func _drive_ai(c:Car,my:int):
	while true:
		await get_tree().physics_frame
		if not is_instance_valid(c) or not is_inside_tree() or my!=token or not c.is_in_group("racers"): return
		if get_tree().paused: continue
		if c.health<=0.05: c.throttle=0; c.brake=1.0; continue
		var path=c.get_meta("path"); var v=float(c.get_meta("v")); var i=int(c.get_meta("pi"))
		if c.has_meta("hunt"):
			var P=g.player; var d=c.global_position.distance_to(P.pos()); var off=float(c.get_meta("off",0.0))-1.0/60.0; var pin=float(c.get_meta("pin",0.0))
			pin=pin+1.0/60.0 if d<8.0 and P.speed()<2.5 else maxf(0.0,pin-1.0/60.0) # do not pin a stopped player for ever: back away and line up again
			if pin>1.6: pin=0.0; off=4.5
			c.set_meta("off",off); c.set_meta("pin",pin)
			if off>0.0: c.steer=0.35; c.throttle=-0.8 if d<22.0 and off>1.6 else 0.0; c.brake=0.0 if c.throttle!=0.0 else 1.0; continue
			if d<32.0 and g.los(c.global_position+Vector3(0,1,0),P.pos()+Vector3(0,1,0)): Driver.steer(c,P.pos()+(P.car.linear_velocity*0.5 if P.car else Vector3.ZERO),(P.speed()+7.0) if d>5.0 else P.speed()+3.0); continue
			if Engine.get_physics_frames()%70==0 or path.is_empty(): path=g.roads.route(c.global_position,P.pos()); c.set_meta("path",path); i=0
			if path.is_empty(): continue
		if i>=path.size()-1 and c.global_position.distance_to(path[-1])<9.0 and not c.has_meta("hunt"): c.throttle=0; c.brake=1.0; c.set_meta("done",true); continue
		c.set_meta("pi",Driver.follow(c,path,i,v)); var G=g.traffic.gap(c,null,7.0+c.speed*0.9)
		if G[0]<2.5+c.speed*(0.55 if c.has_meta("calm") else 0.28) and c.speed>G[1]+1.0 and c.throttle>=0.0: c.throttle=0.0; c.brake=0.9
func join(pts:Array)->PackedVector3Array:
	var r=PackedVector3Array()
	for i in range(1,pts.size()):
		var h=Vector3.ZERO if r.size()<2 else (r[-1]-r[-2]).normalized(); r.append_array(g.roads.route(r[-1] if r.size() else pts[0],pts[i],true,h))
	return r
func at_poi(k:String)->Vector3: return g.roadside(k)
func weather(k:int): g.world.weather_locked=true; g.world.set_weather(k,true)
# ------------------------------------------------------------- the ten missions
func m0()->bool:
	weather(1); var c:Car=g.spawn_mycar(at_poi("busstation")); need=null
	if not await lines([["T","Kabir? Tell me that is your bus that just pulled in."],["K","Eleven hours. Two punctures. One goat. I am here, Tara."],["T","The red hatchback outside the station is yours. Key is on the front tyre."],["K","On the tyre. Very secure."],["T","Nobody steals from Rane Motors. Come home, bhai."]]): return false
	if not await board(c,"Get into the red hatchback"): return false
	need=c; weather(2)
	if not await lines([["T","Keep left, and mind the buses. They do not mind you."]]): return false
	if not await goto(at_poi("garage"),"Drive to Rane Motors",7.0,"car",true): return false
	need=null; var f=g.front("garage",1.6); var t=npc("tara","Tara",f[0],f[1]); g.hud.tip("Tap the door button to get out")
	if not await goto(f[0],"Meet Tara at the garage door",3.0,"foot"): return false
	return await lines([["T","Six years. You drive an ambulance for a whole city and cannot visit one sister."],["K","I am visiting now."],["T","Good. Because this came today. Notice to vacate. All of Lantern Market."],["K","Malhar Marine. Who is Malhar?"],["T","Dev Malhar owns the port. Now he wants the street behind it."],["T","And every evening, when the rain comes, the water stands a little higher. Funny, no?"],["K","Not very. I will stay a while."]],t)
func m1()->bool:
	weather(1); var f=g.front("garage",1.6); var t=npc("tara","Tara",f[0],f[1])
	if not await goto(f[0],"Talk to Tara",3.0,"foot"): return false
	if not await lines([["T","The market has no gas today. Pipe is flooded. So we carry the tea."],["K","I have carried worse."],["T","Three stops. Smile. They remember you as the boy who fell in the lake."]],t): return false
	var st=[]; for d in g.people.list: if d.job in ["tea maker","fruit seller","flower seller"] and Vector2(d.pos.x-g.poi.market.x,d.pos.z-g.poi.market.z).length()<70.0: st.append(d.pos)
	st=[st[0],st[st.size()/2],st[-1]]; g.player.p.hand("box"); var say_=[["V","Kabir Rane! You still owe me for a mango."],["V","Your sister is the only one who still brings change."],["V","Don't look now. Those two are not here for tea."]]
	for i in 3:
		var fr=(Vector3(g.poi.market.x,0.15,g.poi.market.z)-st[i]).normalized()*1.9; if not await goto(st[i]+fr,"Deliver tea to the market stalls (%d of 3)"%(i+1),2.6,"foot"): return false
		if not await lines([say_[i]]): return false
	g.player.p.hand(""); var q=g.player.global_position; var a=thug(q+Vector3(5,0,2)); var b=thug(q+Vector3(6,0,-2)); a.state="idle"; b.state="idle"; a.set_meta("sp","G")
	if not await lines([["G","Tea time is over. Sign the paper, uncle, or we fold the stall ourselves."],["K","He is a customer. Get in the queue."]],a): return false
	a.state="fight"; b.state="fight"; g.hud.tip("Tap the fist to strike. Three quick taps end in a kick.")
	if not await fight([a,b],"Send Malhar's men away"): return false
	return await lines([["V","The boy from the lake learned to swim."],["T","I heard shouting. Are you all right?"],["K","Tea is delivered. Two extra customers."]])
func m2()->bool:
	weather(1); var v:Car=car("van",g.v3("fuel_mill"),null,Color(0.12,0.13,0.15),true)
	if not await lines([["T","Malhar's collector is at the Mill Road pump. White notices, black van."],["T","If those papers reach the court tonight, eleven families are out by morning."],["K","Then they do not reach the court."]]): return false
	if not await goto(v.global_position,"Drive to the Mill Road pump",38.0,"car"): return false
	need=g.player.car; racer(v,join([v.global_position,g.v3("police"),g.v3("park"),g.v3("cafe"),g.v3("hospital"),g.v3("ledger"),g.v3("fuel_mill")]),12.5); g.audio.mood("chase"); g.heat.enabled=false
	set_obj("Ram the van until it stops",v,{type="chase",car=v}); bar={label="VAN",get=func(): return clampf((v.health-0.35)/0.65,0,1) if is_instance_valid(v) else 0.0}
	v.crashed.connect(func(f,o): if o==g.player.car: v.hurt(0.05+f*0.012))
	if not await wait(func():
		if v.global_position.distance_to(g.player.pos())>260.0 or v.has_meta("done"): fail("The van got away")
		return v.health<=0.35): return false
	bar=null; v.remove_from_group("racers"); v.throttle=0; v.brake=1.0; g.audio.mood(""); need=null
	if not await wait(func(): return v.speed<0.8): return false
	if not await use(v.door(1.0),"Take the notices","Take the notices from the van",3.0): return false
	return await lines([["K","Got them. Eleven notices. All dated tomorrow."],["T","Tomorrow? The hearing is next month."],["K","Somebody knows the answer before the question."],["T","Bring them home. We burn them under the kettle."]])
func circuit()->PackedVector3Array: return join([g.v3("fuel_palm"),g._arc(0.06),g._arc(0.3),g._arc(0.55),g._arc(0.8),g.v3("market"),g.v3("park"),g.v3("fuel_palm")])
func run_race(rivals:Array,path:PackedVector3Array,cps:int)->int: # returns finishing place, 0 when failed
	var marks=[]; for i in range(1,cps+1): marks.append(path[int((path.size()-1)*float(i)/cps)])
	g.player.locked=true
	for s in ["3","2","1"]:
		g.hud.big(s,Color(1,0.72,0.25)); g.audio.ui("beep"); if not await secs(0.9): return 0
	g.hud.big("GO",Color(0.45,0.90,0.70)); g.audio.ui("go"); g.player.locked=false
	for r in rivals: racer(r[0],path,r[1],r[2])
	for i in marks.size():
		set_obj("Checkpoint %d of %d"%[i+1,marks.size()],marks[i],{type="goto",pos=marks[i],r=13.0,mode="car",stop=false,fast=true})
		if not await wait(func():
			var pl=1
			for r in rivals:
				if is_instance_valid(r[0]) and float(r[0].get_meta("pi",0))/path.size()>_prog(path):
					pl+=1
			count_txt="Place %d of %d"%[pl,rivals.size()+1]; return Vector2(g.player.pos().x-marks[i].x,g.player.pos().z-marks[i].z).length()<13.0): return 0
		g.audio.ui("beep")
	var place=1
	for r in rivals:
		if r[0].has_meta("done"):
			place+=1
	count_txt=""; return place
func _prog(path)->float:
	var b=0; var bd=1e9; var pp=g.player.pos()
	for i in range(0,path.size(),2): var d=path[i].distance_squared_to(pp); if d<bd: bd=d; b=i
	return float(b)/path.size()
func m3()->bool:
	weather(0); var a=g.curb(at_poi("fuel_palm"),9.0); var c:Car=car("coupe",a[0],a[1],Color(0.75,0.20,0.03),true); var f=g.front("fuel_palm",3.0); var b=npc("bruno","Biscuit",a[0]+Vector3(a[1].z,0,-a[1].x)*2.6,0)
	if not await goto(b.global_position,"Find Biscuit at the Palm pump",3.2,"foot"): return false
	if not await lines([["B","Rane! I heard you hit a Malhar van. With a hatchback. I nearly cried."],["K","They say nobody knows the port roads like you."],["B","They say correctly. Beat me round the Arc and I will draw you a map."],["K","And if I lose?"],["B","Then you buy the biscuits. For life."]],b): return false
	need=g.mycar; if not await board(g.mycar,"Get into your car"): return false
	var path=circuit(); seat(b,c,1); b.p.visible=false; g.heat.enabled=false; g.audio.mood("chase"); g.player.car.place(a[0]+a[1]*9.0+Vector3(0,0.2,0),a[1]) if g.player.car.global_position.distance_to(a[0])>18.0 else null
	var pl=await run_race([[c,20.5,"bruno"]],path,9)
	if pl==0: return false
	if pl>1: fail("Biscuit won the race"); return false
	b.p.visible=true; unseat(b,g.player.car.door(1.0)+Vector3(0,0.1,0)); need=null; g.audio.mood("")
	return await lines([["B","My tyres were cold. The road was wet. The moon was in my eyes."],["K","It is five in the evening."],["B","Exactly! Fine. Dock Nine. Malhar brings pumps in at night. Big ones."],["K","Pumps? He is the one flooding us."],["B","Then ask yourself which way they point, brother."]])
func m4()->bool:
	g.world.hour=21.5; weather(3); var a:Car=car("ambulance",at_poi("hospital")); var f=g.front("hospital",2.0); var n=npc("casual_f","Nurse Farida",f[0],f[1]); n.set_meta("sp","F")
	if not await goto(f[0],"Speak to the nurse at City Hospital",3.0,"foot"): return false
	if not await lines([["Nurse Farida","Two drivers sick, one stuck in the flood. You are Kabir? Number seven?"],["K","I stopped driving number seven."],["Nurse Farida","Three calls. No one else. Please."],["K","Give me the key."]],n): return false
	if not await board(a,"Get into the ambulance"): return false
	need=a; a.siren=true; g.heat.enabled=false; patient=1.0; bar={label="PATIENT",get=func(): return patient}; crash_cb=func(f): patient=maxf(0,patient-(f-2.0)*0.018); if patient<=0.0: fail("The ride was too rough for the patient")
	var where=[g.v3("market"),g.v3("park"),g.v3("cafe")]; var who=[["elder_f","Hansa Koli"],["docker","Anil Tandel"],["casual_f","Priya Nair"]]; timer=240.0; timer_label="TIME"
	for i in 3:
		var s=g.curb(where[i]); var p=npc(who[i][0],who[i][1],g.roads.side_point(s[0]),0.0); p.state="scene"; p.p.play("sit")
		if not await pick_up(p,a,2,"Reach %s (%d of 3)"%[who[i][1],i+1]): return false
		patient=1.0; timer+=20.0
		if not await goto(at_poi("hospital"),"Bring %s to the hospital. Drive gently."%who[i][1].split(" ")[0],8.0,"car",true): return false
		drop(p,a); g.audio.ui("cash"); timer+=55.0; p.go(f[0],1.5)
	bar=null; timer=-1.0; a.siren=false; need=null
	return await lines([["Nurse Farida","Three out of three. The flood on Lantern Road, is it always that deep?"],["K","It never was. The tide gate should have opened at six."],["Nurse Farida","My cousin works there. He says the order was to keep it shut."]])
func m5()->bool:
	g.world.hour=16.0; weather(1); var f=g.front("cafe",1.8); var m=npc("meher","Meher",f[0],f[1])
	if not await goto(f[0],"Meet the journalist at the café",3.0,"foot"): return false
	if not await lines([["M","Meher Daruwala, The Bay Ledger. You are the man with eleven burnt notices."],["K","I do not know what you mean."],["M","Good answer. Malhar's accountant leaves the office at four with a folder."],["M","Stay far enough that he feels alone. Close enough that he is not."]],m): return false
	var s=g.curb(at_poi("malhar")); var t:Car=car("sedan",s[0],s[1],Color(0.08,0.08,0.09),true)
	if not await goto(t.global_position,"Drive to the Malhar tower",45.0,"car"): return false
	var sus=[0.0]; g.heat.enabled=false; racer(t,join([t.global_position,g.v3("ledger"),g.v3("park"),g.v3("fuel_mill"),g.v3("dock9")]),9.5,"office_m"); t.set_meta("calm",true); set_obj("Follow the accountant without being noticed",t,{type="tail",car=t}); bar={label="SUSPICION",get=func(): return sus[0],bad=true}
	if not await wait(func():
		var d=t.global_position.distance_to(g.player.pos()); var dt=1.0/60.0; sus[0]=clampf(sus[0]+(dt*0.16 if d<14.0 else -dt*0.07),0,1); count_txt="%d m"%int(d)
		if sus[0]>=1.0: fail("The accountant noticed you")
		if d>190.0: fail("You lost the accountant")
		return t.has_meta("done")): return false
	bar=null; count_txt=""; var p=g.roads.side_point(t.global_position+t.global_basis.z*-24.0)
	if not await use(p,"Take the photo","Take a photo of the handover",3.0): return false
	g.hud.flash(Color(1,1,1,0.9)); g.audio.ui("shutter"); g.player.p.hand("phone"); g.player.p.replay("phone")
	if not await lines([["K","Got it. He handed the folder to a man at Dock Nine."],["M","Send it. That is the tide gate schedule. He is not selling land, Kabir."],["M","He is making it worthless first."]]): return false
	g.player.p.hand(""); return true
func m6()->bool:
	g.world.hour=22.0; weather(2); var f=g.front("ledger",1.8); var m=npc("meher","Meher",f[0],f[1])
	if not await goto(f[0],"Meet Meher at The Bay Ledger",3.0,"foot"): return false
	if not await lines([["M","A photo is a story. A ledger is a case. It is in the yard office at Dock Nine."],["K","And the men with it?"],["M","Biscuit left you this. Stun pistol. It is loud, not deadly. Do not get fond of it."]],m): return false
	g.player.has_gun=true; g.hud.relayout(); g.hud.tip("Tap the bolt to fire the stun pistol. It aims for you and needs a moment to charge.")
	var gate=g.v3("dock9"); if not await goto(gate,"Go to Dock Nine",16.0): return false
	var y=g.v3("dock_yard"); var l=[]; for i in 5: l.append(thug(y+Vector3(-14+i*6,0.1,(-6 if i%2 else 7)),{gun=i==3,tag="baton" if i==1 else "",st="idle"}))
	if not await goto(y,"Get into the container yard",24.0,"foot"): return false
	g.audio.mood("chase"); for n in l: n.state="fight"
	if not await fight(l,"Deal with the yard guards"): return false
	if not await use(y+Vector3(2,0,4),"Take the ledger","Take the ledger from the yard office",3.0): return false
	if not await lines([["K","I have it. And I have company."],["M","Malhar called the police himself. He calls you a thief. Lose them, Kabir!"]]): return false
	g.heat.force(3); var esc=g.heat.escaped_sig; set_obj("Lose the police",null,{type="escape"})
	if not await wait(func(): return g.heat.escaped_sig>esc or g.heat.level==0): return false
	g.audio.mood(""); if not await goto(at_poi("ledger"),"Bring the ledger to Meher",7.0): return false
	return await lines([["N","Mr. Rane. Inspector Kulkarni. Do not hang up, I am the one who called off the last car."],["K","Why?"],["N","Because the complaint came before the theft. I dislike it when paper is faster than people."],["N","Find me one thing he cannot buy back, and I will walk into his office myself."]])
func m7()->bool:
	g.world.hour=18.6; weather(3); var b:Car=car("bus",at_poi("busstation"),null,Color(0.05,0.28,0.34))
	if not await lines([["T","Kabir, the water is at the garage step. The whole market is on the roofs."],["K","How many?"],["T","Forty. Maybe more. And one bus with no driver."],["K","It has a driver."]]): return false
	if not await board(b,"Take the bus from the Bus Station"): return false
	need=b; g.heat.enabled=false; g.traffic.density=0.45; timer=430.0; timer_label="WATER RISING"; var stops=[g.v3("market"),g.v3("garage"),g.v3("cafe"),g.v3("home")]; var on=0
	for i in 4:
		var s=g.curb(stops[i]); var fam=[]; for k in 4: var sp=g.roads.side_point(s[0])+Vector3(k*0.9-1.3,0,k*0.4); var n=npc(["elder_f","vendor_m","casual_f","casual_m"][k],"Neighbour",sp,randf()*6); n.state="scene"; n.p.play(["wave","wave","idle","cheer"][k]); fam.append(n)
		if not await goto(s[0],"Pick up the families (stop %d of 4)"%(i+1),9.0,"car",true): return false
		g.player.locked=true; for n in fam: n.path=[[b.door(1.0),false,-1]]; n.pi=0; n.spd=2.6; n.state="walk"
		var e=tm+3.6; if not await wait(func(): return tm>e): return false
		for n in fam: n.queue_free(); made.erase(n)
		on+=11; count_txt="%d people aboard"%on; g.player.locked=false; g.audio.ui("cash"); timer+=12.0
	if not await goto(at_poi("hospital"),"Take everyone to the hospital on high ground",10.0,"car",true): return false
	timer=-1.0; need=null
	return await lines([["T","Forty four. I counted twice."],["K","And the garage?"],["T","Under water to the bench. Your mug floated out like a little boat."],["K","Then tomorrow we tell the whole city why."]])
func m8()->bool:
	g.world.hour=19.4; weather(2); var f=g.front("cafe",1.8); var m=npc("meher","Meher",f[0],f[1]); var j=npc("joss","Joss",f[0]+Vector3(0.9,0,1.0),f[1]); j.set_meta("sp","J")
	if not await goto(f[0],"Meet Meher and Joss at the café",3.2,"foot"): return false
	if not await lines([["M","The printers will not touch it. Malhar owns the paper mill."],["J","He does not own my lighthouse. That old mast reaches every radio in the bay."],["K","Then you talk, and I drive."]],m,j): return false
	if not await board(g.mycar,"Get into your car"): return false
	g.mycar.repair(); need=g.mycar; seat(m,g.mycar,1); seat(j,g.mycar,2); g.heat.enabled=false; g.audio.mood("chase"); var L=g.v3("lighthouse")
	var spw=func(at:Vector3,col): var s=g.curb(at); var c=car("suv",s[0],s[1],col,true); racer(c,PackedVector3Array(),21.0); c.set_meta("hunt",true); return c
	set_obj("Drive to the lighthouse",L,{type="goto",pos=L,r=16.0,mode="car",stop=true})
	if not await goto(g._arc(0.75),"Drive to the lighthouse",60.0,"car"): return false
	var h1=spw.call(g.player.pos()-g.player.fwd()*70.0,Color(0.05,0.05,0.06)); if not await lines([["J","Black car. Two of them. They drive like they own the road."],["M","They do own the road. That is chapter three."]]): return false
	var h2=spw.call(g.player.pos()-g.player.fwd()*80.0,Color(0.05,0.05,0.06))
	if not await goto(L,"Reach the lighthouse. Shake off the black cars.",18.0,"car",true): return false
	need=null; for c in [h1,h2]: if is_instance_valid(c): c.remove_from_group("racers"); if not g.cam.sees(c.global_position): c.queue_free(); made.erase(c)
	drop(m,g.mycar); drop(j,g.mycar); m.follow=null; m.go(L+Vector3(4,0,-4),2.4); j.go(L+Vector3(5,0,-3),2.4)
	if not await lines([["J","Two minutes to warm the valves. Keep them off the door!"]]): return false
	for w in 2:
		g.player.hp=1.0; var l=[]; for i in 3: var a=TAU*i/3.0; l.append(thug(L+Vector3(cos(a)*13.0,0.6,sin(a)*13.0),{gun=i==0 and w==1,tag="baton" if i==2 else ""}))
		if not await fight(l,"Protect the broadcast (wave %d of 2)"%(w+1)): return false
	g.audio.mood(""); return await lines([["M","This is Meher Daruwala, speaking from the Varsha lighthouse."],["M","The flood in Lantern Market was not rain. It was ordered. I will now read the orders."],["J","Listen. Every radio in the bay. You can hear it from here."],["K","So can he."]])
func m9()->bool:
	g.world.hour=18.9; weather(3); g.world.gate_open=0.0; var T=g.v3("tidegate_road")
	if not await lines([["T","He has gone to the gate himself. If he breaks the wheel, it stays shut for the whole season."],["N","My cars are stuck behind the water. You will be there first. Do not be stupid."],["K","That is two different requests, Inspector."]]): return false
	g.heat.enabled=false; g.audio.mood("chase"); timer=200.0; timer_label="TIDE"
	if not await goto(T,"Drive to the tide gate",20.0): return false
	timer=-1.0; var C=g.roads.side_point(T); var l=[]; for i in 4: l.append(thug(C+Vector3(cos(i*1.5)*7.0,0.1,sin(i*1.5)*7.0),{gun=i==0,tag="baton" if i==1 else ""}))
	if not await fight(l,"Get past Malhar's guards"): return false
	var d=thug(C+Vector3(3,0.1,3),{arch="dev",name="Dev Malhar",hp=1.7,boss=true,st="idle"}); d.set_meta("sp","D")
	if not await lines([["D","You could have named a price, Rane. Everyone in that market had one."],["K","They told me. A new roof. A dry floor. Their own street."],["D","That is not a price. That is a problem."]],d): return false
	d.state="fight"; bar={label="DEV MALHAR",get=func(): return clampf(d.hp/1.7,0,1) if is_instance_valid(d) else 0.0,bad=true}
	if not await fight([d],"Stop Dev Malhar"): return false
	bar=null; var w=g.roads.side_point(g.v3("tidegate")); if not await use(w,"Turn the wheel","Open the tide gates",4.0): return false
	g.player.locked=true; g.hud.cinema(true); g.player.p.replay("wrench"); cut=true; var tg=g.v3("tidegate"); var out=Vector3(sin(g.poi.tidegate.yaw),0,cos(g.poi.tidegate.yaw)); g.cam.global_position=tg+out*30.0+Vector3(6,9,0); g.cam.frame(tg+out*26.0+Vector3(4,7,0),tg+Vector3(0,2,0),50.0); g.audio.ui("gate")
	if not await wait(func(): g.world.gate_open=minf(1.0,g.world.gate_open+1.0/60.0/6.5); return g.world.gate_open>=1.0): return false
	g.world.set_weather(1,true); g.audio.mood(""); g.cam.unframe(); g.player.locked=false; g.hud.cinema(false); cut=false; var pp=g.player.global_position; var n=npc("nandini","Inspector Kulkarni",g.roads.side_point(pp+Vector3(4,0,2)),0)
	n.global_position=pp+Vector3(sin(g.player.yaw),0,cos(g.player.yaw))*1.9
	return await lines([["N","Dev Malhar, you are under arrest. Flooding a city. I had to look up the section."],["K","The market?"],["N","Water is going down. Your sister is already shouting at someone to move their scooter."],["K","Then everything is normal."],["N","Go home, Mr. Rane. Drive slowly. It is a wet road."]],n)
# ------------------------------------------------------------- shift work: endless runs against the clock, with high scores
const JOBS={"taxi":{t="TAXI SHIFT",car="taxi",a="Pick up %s",b="Take %s to %s",add=1.0,fare=60},"courier":{t="COURIER RUN",car="pickup",a="Collect the parcel for %s",b="Deliver %s's parcel to %s",add=0.85,fare=70},"rescue":{t="RESCUE SHIFT",car="ambulance",a="Reach %s",b="Bring %s to %s",add=0.9,fare=90},"bus":{t="BUS SHIFT",car="bus",a="Stop for %s",b="Drive %s to %s",add=1.5,fare=80}}
const PLACES={"market":"Lantern Market","hospital":"City Hospital","ledger":"The Bay Ledger","malhar":"the glass towers","busstation":"the Bus Station","cafe":"the café","home":"Palm Terrace","garage":"Rane Motors","fuel_mill":"Mill Road","fuel_palm":"the Palm pump","police":"the police station"}
func start_job(k:String):
	if active!="": return
	if k=="race": _race_job(); return
	var J=JOBS[k]; _begin(J.t); job=k; score=0; g.heat.wipe(); g.audio.ui("start"); g.hud.big(J.t,Color(1,0.72,0.25)); var ok=await _shift(k,J); var s=score; var why=failed; await _end(ok); shift_over(k,J.t,s,why)
func _shift(k:String,J)->bool:
	var c:Car=g.player.car
	if c==null or c.kind!=J.car: c=car(J.car,g.player.pos()); if not await board(c,"Get into the "+{"taxi":"taxi","pickup":"pickup","ambulance":"ambulance","bus":"bus"}[J.car]): return false
	g.heat.enabled=false; need=c; c.siren=k=="rescue"; timer=110.0; timer_label="TIME"; var n=0; patient=1.0; crash_cb=func(f): timer=maxf(0.1,timer-minf(f*0.15,2.5))
	while true:
		var pp=g.player.pos(); var id=randi()%g.roads.edges.size(); var spot=pp
		for q in 40:
			id=randi()%g.roads.edges.size(); var e=g.roads.edges[id]; var l=g.roads.lane_at(id,randi()%2,0,e.len*0.5); var d=l[0].distance_to(pp); if e.cls!="ghat" and e.cls!="dock" and d>70.0 and d<260.0: spot=l[0]; break
		var s=g.curb(spot); var d1=g.people.identity(["office clerk","reporter","shopkeeper","fisherman","nurse"].pick_random()); if n==0: timer+=g.roads.length(g.roads.route(pp,s[0],true,c.global_basis.z))/9.0 # the first stop may be across town
		var p=npc(d1.arch,d1.name,g.roads.side_point(s[0]),0.0); if d1.has("top"): p.p.tint(d1.top,d1.bot)
		p.state="scene"; p.p.play("wave" if k!="rescue" else "sit"); var nm=d1.name.split(" ")[0]
		if k=="courier":
			p.p.play("carry"); p.p.hand("box"); if not await goto(s[0],J.a%nm,7.0,"car",true): return false
			p.p.hand(""); p.p.play("wave"); g.audio.ui("beep"); get_tree().create_timer(5.0,false).timeout.connect(p.queue_free)
		elif not await pick_up(p,c,2,J.a%(nm if k!="bus" else "the passengers")): return false
		var ks=PLACES.keys(); var dest="hospital"; if k!="rescue": while true: dest=ks.pick_random(); if g.roadside(dest).distance_to(g.player.pos())>120.0: break
		var D=g.curb(g.roadside(dest))[0]; var dist=g.roads.length(g.roads.route(g.player.pos(),D,true,c.global_basis.z)); timer+=(18.0+dist/9.0)*J.add*maxf(0.62,1.0-n*0.035)
		if not await goto(D,J.b%[nm if k!="bus" else "everyone",PLACES[dest]],8.0,"car",true): return false
		n+=1; var gain=int((J.fare+dist*0.25)*(1.0+0.10*minf(n,10))); score+=gain; Env.pay(gain,"Fare %d"%n); g.audio.ui("cash"); Env.save.stats.jobs+=1; count_txt="Score %d"%score
		if k!="courier": drop(p,c); made.erase(p); p.mission=false; p.info.lines=["Thank you!"]; p.go(g.roads.side_point(p.global_position),1.4,p.queue_free); get_tree().create_timer(9.0,false).timeout.connect(p.queue_free)
	return true
func shift_over(k:String,title:String,s:int,why:String):
	var rec=Env.best(k,s); Env.save.score=int(Env.save.score)+s; g.persist(); finished.emit(k,true); g.audio.ui("pass" if rec else "fail"); g.hud.game_over(title,why if why!="" else "Shift finished",s,int(Env.save.best[k]),rec,func(): start_job(k))
func _race_job():
	_begin("MARINE ARC SPRINT"); job="race"; score=0; g.heat.wipe(); g.heat.enabled=false; var a=g.curb(g.roadside("fuel_palm"),9.0)
	if g.player.car==null: var c=car("coupe",a[0]+a[1]*9.0,a[1]); if not await board(c,"Get into the coupe"): var w=failed; await _end(false); shift_over("race","MARINE ARC SPRINT",0,w); return
	need=g.player.car; g.player.car.place(a[0]+a[1]*9.0+Vector3(0,0.25,0),a[1]); var rv=[]; for i in 3: rv.append([car(["coupe","sedan","suv"][i],a[0]-a[1]*(i*7.5),a[1],null,true),[21.5,19.5,18.5][i],["bruno","casual_m","jogger_f"][i]])
	g.audio.mood("chase"); var t0=tm; var pl=await run_race(rv,circuit(),9); var tt=tm-t0; var s=0
	if pl>0: s=maxi(0,int(6000-tt*20.0))+[0,3000,1500,750,0][pl]; Env.pay([0,1200,500,200,50][pl],["","First","Second","Third","Fourth"][pl]+" place")
	var why=failed if pl==0 else "%s place in %d:%02d"%[["","First","Second","Third","Fourth"][pl],int(tt)/60,int(tt)%60]; await _end(pl>0); shift_over("race","MARINE ARC SPRINT",s,why)

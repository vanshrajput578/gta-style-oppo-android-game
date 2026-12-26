class_name Heat extends Node
# Police response. A crime only counts when somebody sees it: officers report at once, bystanders need a few seconds on the phone.
var g; var pts:=0.0; var level:=0; var units:Array=[]; var cops:Array=[]; var last_seen:=Vector3.ZERO; var seen:=false; var lost:=0.0; var search:=0.0; var bust:=0.0; var spawn_t:=0.0; var calls:Array=[]; var tick:=0.0; var lock_level:=-1; var enabled:=true; var still:=0.0; var escaped_sig:=0
const TH=[0.0,1.0,3.0,6.5,11.0,17.0]
const COST={"fight":1.0,"zap":1.1,"steal":1.2,"steal_parked":0.8,"runover":1.6,"cop":2.6,"police_car":3.2,"ram":1.3,"crash":0.35}
const WHY={"fight":"Assault reported","zap":"Stun weapon reported","steal":"Car theft reported","steal_parked":"Car theft reported","runover":"Hit and run reported","cop":"Officer attacked","police_car":"Police car stolen","ram":"Police car rammed","crash":"Dangerous driving reported"}
func setup(game): g=game
func crime(kind:String,pos:Vector3,victim):
	if not enabled or lock_level>=0 and level>=lock_level: return
	var w=COST[kind]
	if kind in ["cop","police_car","ram"]: add(w,kind,pos); return
	for c in cops+g.people.bodies.filter(func(b): return b.cop):
		if is_instance_valid(c) and c.state!="down" and c.global_position.distance_to(pos)<45.0 and g.los(c.global_position+Vector3(0,1.6,0),pos+Vector3(0,1.4,0)):
			add(w,kind,pos); return
	if level>0 and seen: add(w,kind,pos); return
	var wit=g.people.near(pos,28.0,func(n): return n!=victim and not n.hostile and not n.mission and n.state in ["walk","work","idle","flee","cower","talk"] and g.los(n.global_position+Vector3(0,1.5,0),pos+Vector3(0,1.3,0)))
	if wit and calls.size()<3: calls.append({n=wit,t=3.2,w=w,kind=kind,pos=pos})
func add(w:float,kind:String,pos:Vector3):
	pts+=w; last_seen=pos; lost=0.0; var nl=0
	for i in 6:
		if pts>=TH[i]:
			nl=i
	if nl>level:
		if level==0: spawn_t=1.2
		level=nl; Env.say(WHY[kind],"heat"); g.audio.ui("heat"); Env.buzz(80); search=10.0+level*5.0
func force(l:int): pts=TH[l]; level=l; last_seen=g.player.pos(); lost=0.0; search=10.0+l*5.0; spawn_t=0.4
func clear(quiet:=false):
	if level>0 and not quiet: Env.save.heat_escaped=int(Env.save.heat_escaped)+1; Env.say("You lost the police","good"); g.audio.ui("clear"); escaped_sig+=1
	pts=0.0; level=0; bust=0.0; calls.clear()
	for u in units:
		if is_instance_valid(u):
			u.siren=false; u.set_meta("leave",true)
	for c in cops:
		if is_instance_valid(c):
			c.foe=null; c.state="walk"; c.go(c.global_position+Vector3(randf_range(-60,60),0,randf_range(-60,60)),1.6)
func wipe():
	clear(true)
	for u in units+cops:
		if is_instance_valid(u): u.queue_free()
	units.clear(); cops.clear()
func officer(p:Vector3)->Npc:
	var n=Npc.make({arch="cop",name="Constable",job="constable",lines=["Move along."],brave=false}); n.cop=true; n.hp=1.5; g.add_child(n); n.global_position=p; n.reset_physics_interpolation(); n.foe=g.player; n.state="fight"; n.gun=level>=3; n.tag="baton" if level==2 else ""; cops.append(n); return n
func count()->int: return [0,1,2,3,4,5][level] if Env.cfg.quality>0 else [0,1,2,2,3,3][level]
func spawn_unit():
	var pp=g.player.pos(); var R=g.roads
	for k in 24:
		var i=randi()%R.edges.size(); var e=R.edges[i]
		if e.cls=="ghat" and pp.y<8.0: continue
		var d=randi()%2; var s=randf_range(R.ends(i,d)[0],R.ends(i,d)[1]); var q=R.lane_at(i,d,0,s); var ds=q[0].distance_to(pp)
		if ds<65.0 or ds>165.0 or g.cam.sees(q[0]+Vector3(0,1,0)): continue
		var c=Car.make("police"); g.add_child(c); c.place(q[0]+Vector3(0,0.35,0),Vector3(q[1].x,0,q[1].y)); c.ai=true; c.siren=true; c.occupant="police"; c.mission=true; c.tune={engine=1+level/2,brakes=2,tyres=2}; units.append(c); return
func _physics_process(dt):
	if not g: return
	for c in calls.duplicate():
		if not is_instance_valid(c.n) or c.n.state in ["down","stun"]: calls.erase(c); continue
		c.t-=dt
		if c.n.state in ["work","idle","walk"]: c.n.state="talk"; c.n.after="walk"; c.n.talk_t=0.0
		if c.t<=0.0: calls.erase(c); add(c.w,c.kind,c.pos)
	units=units.filter(func(u): return is_instance_valid(u)); cops=cops.filter(func(u): return is_instance_valid(u)); var P=g.player; var pp=P.pos()
	for u in units.duplicate():
		if u.has_meta("leave"):
			units.erase(u); u.ai=false; u.mission=false; u.remove_meta("leave"); var n=g.roads.nearest_lane(u.global_position,Vector2(u.global_basis.z.x,u.global_basis.z.z)); u.lane={e=n[0],d=n[1],l=0,s=n[3],v=maxf(0,u.fwd_speed),turn=null,next=null,wait=0.0,vmax=10.0,stuck=0.0,wake=0.0,stop=0.0}; u.ai=true; g.traffic.cars.append(u)
	for c in cops.duplicate():
		if c.global_position.distance_to(pp)>75.0 and not g.cam.sees(c.global_position) or level==0 and c.global_position.distance_to(pp)>40.0:
			cops.erase(c); c.queue_free()
	if level==0: bust=0.0; return
	tick-=dt
	if tick<=0.0:
		tick=0.25; seen=false; var eye=pp+Vector3(0,1.3,0)
		for u in units:
			if u.global_position.distance_to(pp)<75.0 and g.los(u.global_position+Vector3(0,1.6,0),eye):
				seen=true; break
		if not seen:
			for c in cops:
				if c.state!="down" and c.global_position.distance_to(pp)<45.0 and g.los(c.global_position+Vector3(0,1.6,0),eye):
					seen=true; break
	if seen: last_seen=pp; lost=0.0; search=10.0+level*5.0
	else:
		lost+=dt
		if lost>3.0: search-=dt
		if search<=0.0 and lock_level<0: clear(); return
	spawn_t-=dt
	if spawn_t<=0.0 and units.size()<count(): spawn_t=2.2; spawn_unit()
	still=still+dt if P.speed()<1.6 else 0.0
	for u in units: _unit(u,P,pp,dt)
	# detain
	var near_=0
	for c in cops:
		if c.state=="fight" and c.global_position.distance_to(P.global_position)<(1.9 if not P.car else 3.0):
			near_+=1
	if near_>0 and P.fighting<=0.0 and not P.down and (P.speed()<2.2): bust+=dt*(0.42 if not P.car else 0.30)*minf(near_,2)
	else: bust=maxf(0,bust-dt*0.6)
	if bust>=1.0 and not g.over: bust=0.0; g.detained()
func _unit(u:Car,P,pp:Vector3,dt:float):
	var d=u.global_position.distance_to(pp); var known=pp if seen else last_seen; var on_foot=P.car==null or still>1.0
	if d>230.0 and not g.cam.sees(u.global_position): units.erase(u); u.queue_free(); return
	if u.has_meta("crew"): # crew is out of the car
		u.throttle=0; u.brake=1.0; u.steer=0; var alive=cops.filter(func(c): return c.get_meta("unit",null)==u)
		if P.car and P.speed()>6.0 and d>16.0 or not on_foot and d>30.0:
			for c in alive: cops.erase(c); c.queue_free()
			u.remove_meta("crew")
		elif alive.is_empty(): u.remove_meta("crew"); u.set_meta("rest",4.0)
		return
	if u.has_meta("rest"): u.set_meta("rest",float(u.get_meta("rest"))-dt); if u.get_meta("rest")<=0.0: u.remove_meta("rest")
	if on_foot and seen and d<15.0 and not u.has_meta("rest"):
		u.throttle=0; u.brake=1.0
		if u.speed<2.0:
			u.set_meta("crew",true)
			for s in ([1.0,-1.0] if level>1 else [1.0]): var o=officer(u.door(s)+Vector3(0,0.15,0)); o.set_meta("unit",u)
			g.audio.at("door",u.global_position)
		return
	var top=[0,15,19,23,27,31][level]
	if seen and P.car and d<38.0 and g.los(u.global_position+Vector3(0,1,0),pp+Vector3(0,1,0)):
		var lead=pp+P.car.linear_velocity*clampf(d/28.0,0.1,0.8); var side=u.global_basis.x*(1.8 if units.find(u)%2==0 else -1.8)*(1.0 if level<3 else 0.3); Driver.steer(u,lead+side,maxf(P.car.speed+(4.0 if level<3 else 8.0),6.0) if d>7.0 or level>=3 else P.car.speed); return
	var rt=float(u.get_meta("rt",0.0))-dt
	if rt<=0.0 or not u.has_meta("path"):
		rt=1.6; var goal=known if seen or lost<4.0 else last_seen+Vector3(randf_range(-70,70),0,randf_range(-70,70)); u.set_meta("path",g.roads.route(u.global_position,goal)); u.set_meta("pi",0)
	u.set_meta("rt",rt); var path=u.get_meta("path")
	if path.size()==0: return
	u.set_meta("pi",Driver.follow(u,path,int(u.get_meta("pi",0)),top if d>25 else top*0.7))
	if d<20.0 and int(u.get_meta("pi"))>=path.size()-1 and not seen: u.brake=0.6

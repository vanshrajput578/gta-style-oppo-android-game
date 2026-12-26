extends Node
# Automatic player: finishes missions and shifts through the normal input layer. Args: m<i> for missions, j<name> for shifts.
var m; var g; var e; var path=PackedVector3Array(); var pi=0; var goal=Vector3.INF; var foot=[]; var fi=0; var stuck=0.0; var last=Vector3.ZERO; var t=0.0; var rep=0.0; var res=null; var esc=null; var back=0.0; var retries=0; var idle=0.0
func _ready(): process_priority=-50; process_physics_priority=-50; process_mode=Node.PROCESS_MODE_ALWAYS; run.call_deferred()
func run():
	e=get_node("/root/Env"); Inp.bot=true; m=load("res://main.tscn").instantiate(); get_tree().root.add_child(m); get_tree().current_scene=m; RenderingServer.render_loop_enabled=false
	while m.ui==null or m.ui.cur in ["splash",""]: await get_tree().process_frame
	e.cfg.consent=true; e.cfg.quality=1; e.wipe(); e.save.mission=1; m.ui.close(); m.play(false)
	while m.busy: await get_tree().process_frame
	g=m.game; var bad=0
	for a in " ".join(OS.get_cmdline_user_args()).split(" ",false):
		if a[0]=="m":
			var i=int(a.substr(1)); e.save.mission=i; g.player.has_gun=i>=7; var ok=false; var t0=t; var why=""
			for k in 3:
				var f=g.front(g.story.LIST[i][1],2.5); g.heat.wipe(); g.player.hp=1.0; g.player.warp(f[0],f[1]); g.spawn_mycar(g.roadside(g.story.LIST[i][1])); reset(); res=null; retries=k
				var cb=func(n,o): res=[n,o,g.story.failed]
				g.story.finished.connect(cb,CONNECT_ONE_SHOT); g.story.start(i); var lim=t+700.0
				while res==null and t<lim: await get_tree().physics_frame
				if res==null: why="stuck at '%s' pos %s"%[g.story.objective,g.player.pos()]; g.story.fail("timeout")
				else: ok=res[1]; why=res[2]
				for q in 30: await get_tree().physics_frame
				if g.over: await g.over_done
				if m.ui.modal(): m.ui.resume()
				if ok: break
				print("  try %d of %s failed: %s"%[k+1,g.story.LIST[i][0],why])
			print("%s mission %d %s  %.0f s, tries %d, money %d"%["PASS" if ok else "FAIL",i+1,g.story.LIST[i][0],t-t0,retries+1,int(e.save.money)]); if not ok: bad+=1
		else:
			var k=a.substr(1); var f=[g.roadside({"taxi":"cafe","courier":"ledger","rescue":"hospital","bus":"busstation","race":"fuel_palm"}[k])+Vector3(0,0.2,0),0.0]; g.heat.wipe(); g.player.warp(f[0],0.0); reset(); g.story.start_job(k); var t0=t
			while m.ui.cur!="over" and t<t0+900.0: await get_tree().physics_frame
			var r=m.ui.res; var ok=m.ui.cur=="over" and r.s>0 and int(e.save.best[k])>=r.s; print("%s shift %s  score %s best %d, %s, %.0f s"%["PASS" if ok else "FAIL",k,r.get("s","-"),int(e.save.best[k]),r.get("why","-"),t-t0]); if not ok: bad+=1
			if m.ui.modal(): m.ui.resume()
	print("DONE bad=%d"%bad); get_tree().quit(bad)
func reset(): path=PackedVector3Array(); foot=[]; goal=Vector3.INF; stuck=0; esc=null; back=0
func _physics_process(dt):
	if g==null or not is_instance_valid(g): return
	if get_tree().paused: return
	t+=dt; Inp.held.clear(); Inp.move=Vector2.ZERO; var P=g.player; var s=g.story; rep-=dt
	if rep<0: rep=float(OS.get_environment("REP")) if OS.has_environment("REP") else 60.0; print("   t=%.0f %s | %s | pos %s to %s car %s v %.1f hp %.2f heat %d timer %.0f stuck %.1f back %.1f foot %d/%d %s"%[t,s.active,s.objective,P.pos().snappedf(0.1),s.hint.get("pos",Vector3.ZERO).snappedf(0.1),P.car.kind if P.car else "-",P.speed(),P.hp,g.heat.level,s.timer,stuck,back,fi,foot.size(),(" down %s lock %s modal %s foes "%[P.down,P.locked,m.ui.cur]+str(s.hint.foes.map(func(n): return [n.state,snappedf(n.hp,0.01),n.global_position.snappedf(0.1),n.p.cur] if is_instance_valid(n) else "gone"))) if s.hint.get("type","")=="fight" else ""])
	idle=idle+dt if s.active=="" and not m.ui.modal() else 0.0
	if idle>25.0: print("FAIL watchdog: no mission running"); set_physics_process(false); get_tree().quit(9)
	if g.over or P.down: return
	if s.skip and Engine.get_physics_frames()%20==0: Inp.hit["use"]=true
	if g.prompt.get("text","")=="Free the car" and g.wedge>4.0: Inp.hit["use"]=true; path=PackedVector3Array()
	var h=s.hint
	if P.locked or h.is_empty(): 
		if P.car and not P.locked: brake()
		return
	match h.type:
		"goto":
			if h.mode=="foot": on_foot(h.pos,h.r)
			elif h.mode=="car" or P.car or P.pos().distance_to(h.pos)>90.0: by_car(h.pos,h.r,h.stop,23.0 if h.get("fast",false) else 15.0)
			else: walk(h.pos,h.r*0.5)
		"board": board(h.car)
		"use":
			on_foot(h.pos,h.r)
			if g.prompt.size() and P.car==null: Inp.hit["use"]=true
		"fight":
			if P.car: leave(); return
			var b=null; var bd=1e9
			for n in h.foes:
				if is_instance_valid(n) and not (n.state=="down" and n.hp<=0):
					var d=n.global_position.distance_to(P.global_position); if d<bd: bd=d; b=n
			if b:
				if bd>1.4:
					steer_to(b.global_position)
					if bd>6.0: Inp.held.run=true
				elif Engine.get_physics_frames()%24==0: Inp.hit["attack"]=true
				if P.has_gun and bd<14 and P.charge>=1.0 and b.state!="down": Inp.hit["gun"]=true
		"chase":
			if P.car==null: board(g.mycar); return
			if is_instance_valid(h.car): by_car(h.car.global_position+h.car.linear_velocity*0.6,0.5,false,h.car.speed+9.0,true)
		"tail":
			if P.car==null: board(g.mycar); return
			var d=h.car.global_position.distance_to(P.pos()); by_car(h.car.global_position,1.0,false,clampf((d-28.0)*0.6,0.0,17.0)+0.01,true)
		"escape":
			if P.car==null: 
				var c=P.nearest_car(60.0)
				if c: board(c)
				else: steer_to(P.pos()+g.cam.flat()*20)
				return
			if esc==null or P.pos().distance_to(esc)<40.0: esc=g.v3(["fuel_palm","viewpoint","cafe","lighthouse","busstation","market"].pick_random())
			by_car(esc,20.0,false,24.0)
func brake(): Inp.held.brake=g.player.car.fwd_speed>0.8; Inp.held.hand=true
func leave(): 
	if g.player.car.speed>1.5: brake()
	else: Inp.hit["car"]=true
func on_foot(p:Vector3,r:float):
	var P=g.player
	if P.car:
		if P.pos().distance_to(p)<30.0: leave()
		else: by_car(p,16.0,true,14.0)
	elif P.pos().distance_to(p)>140.0 and is_instance_valid(g.mycar) and g.mycar.global_position.distance_to(P.pos())<40.0: board(g.mycar)
	else: walk(p,r*0.5)
func board(c):
	var P=g.player
	if P.car==c: return
	if P.car: leave(); return
	if not is_instance_valid(c): return
	var d=c.door(-1.0)
	if P.global_position.distance_to(d)<1.6 or P.nearest_car(2.2)==c:
		if Engine.get_physics_frames()%30==0 and P.enter_t<=0: Inp.hit["car"]=true
	else: walk(d,0.5)
func steer_to(p:Vector3): # camera-relative stick direction
	var d=p-g.player.pos(); var f=g.cam.flat(); var r=Vector3(-cos(g.cam.yaw),0,sin(g.cam.yaw)); d.y=0; d=d.normalized(); Inp.move=Vector2(d.dot(r),d.dot(f)); var P=g.player
	if P.pos().distance_to(last)<0.03: stuck+=1.0/60
	else: stuck=maxf(0,stuck-0.05)
	last=P.pos()
	if stuck>0.7: Inp.move=Inp.move.rotated(1.3 if int(t*0.5)%2 else -1.3); if stuck>0.9 and Engine.get_physics_frames()%50==0: Inp.hit["jump"]=true
	if stuck>2.0: stuck=0
var gpath=[]; var gi=0; var ggoal=Vector3.INF; var gt=0.0
func grid(a:Vector3,b:Vector3)->Array: # real obstacle avoidance: A* over what a person can physically stand on
	var A=AStarGrid2D.new(); var lo=Vector2i(floori(minf(a.x,b.x)-26),floori(minf(a.z,b.z)-26)); var hi=Vector2i(ceili(maxf(a.x,b.x)+26),ceili(maxf(a.z,b.z)+26)); A.region=Rect2i(lo,hi-lo); A.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES; A.update()
	var sh=CylinderShape3D.new(); sh.radius=0.42; sh.height=1.0; var q=PhysicsShapeQueryParameters3D.new(); q.shape=sh; q.collision_mask=1|2; var sp=g.get_world_3d().direct_space_state
	for x in range(lo.x,hi.x):
		for z in range(lo.y,hi.y):
			q.transform=Transform3D(Basis(),Vector3(x,1.05,z))
			if sp.intersect_shape(q,1).size(): A.set_point_solid(Vector2i(x,z))
	var f=Vector2i(roundi(a.x),roundi(a.z)); var t2=Vector2i(roundi(b.x),roundi(b.z)); A.set_point_solid(f,false); A.set_point_solid(t2,false); var r=[]
	for c in A.get_id_path(f,t2,true): r.append(Vector3(c.x,b.y,c.y))
	return r
func walk(p:Vector3,r:float):
	var P=g.player; var here=P.global_position
	if here.distance_to(p)<maxf(r,0.5): return
	var tgt=p
	if here.distance_to(p)>75.0: # long trips: along the pavements
		if goal.distance_to(p)>2.0 or foot.is_empty(): goal=p; foot=g.roads.walk(here,p); fi=0
		while fi<foot.size()-1 and Vector2(foot[fi][0].x-here.x,foot[fi][0].z-here.z).length()<3.0: fi+=1
		tgt=foot[fi][0]
	gt-=1.0/60
	if gpath.is_empty() or ggoal.distance_to(tgt)>1.0 or gt<0: ggoal=tgt; gpath=grid(here,tgt); gi=0; gt=6.0
	while gi<gpath.size()-1 and Vector2(gpath[gi].x-here.x,gpath[gi].z-here.z).length()<0.9: gi+=1
	steer_to(gpath[gi] if gpath.size()>1 and gi<gpath.size()-1 else tgt); Inp.held.run=true
func by_car(p:Vector3,r:float,stop:bool,v:float,live:=false):
	var P=g.player
	if P.car==null: board(g.story.need if g.story.need!=null and is_instance_valid(g.story.need) else g.mycar); return
	var c=P.car; var d=Vector2(p.x-P.pos().x,p.z-P.pos().z).length()
	if stop and d<r*0.8: brake(); return
	if c.health<=0.03: leave(); return
	if goal.distance_to(p)>(18.0 if live else 2.0) or path.is_empty(): goal=p; path=g.roads.route(P.pos(),p,true,c.global_basis.z); path.append(Vector3(p.x,0,p.z)); pi=0
	if stop: v=minf(v,maxf(2.5,sqrt(2*3.0*maxf(0,d-r*0.5))))
	if live and d<16.0 and v>3: Driver.steer(c,p,v)
	else: pi=Driver.follow(c,path,pi,v)
	var G=g.traffic.gap(c,null,6.0+c.speed*1.3) if not live else [99.0,0.0]
	if G[0]<5.0+c.speed*0.8 and c.speed>G[1]+1.0 and c.throttle>=0: c.throttle=0; c.brake=1.0
	if G[0]<3.0 and c.speed<0.7 and c.throttle>=0:
		back+=1.0/60
		if back>5.0: back=-2.5
	if back<0: back+=1.0/60; Inp.held.brake=true; Inp.move.x=0.6; return
	stuck+=1.0/60 # moved less than two metres in four seconds although it wants to drive: back out and plan again
	if c.global_position.distance_to(last)>2.0: last=c.global_position; stuck=0
	if G[0]<4.0 and G[1]<0.5 and stuck<9.0: pass
	elif stuck>4.0: stuck=0; path=PackedVector3Array(); back=-2.6
	Inp.move.x=-c.steer; Inp.held.gas=c.throttle>0.12; Inp.held.brake=c.throttle<-0.1 or c.brake>0.25
	if DisplayServer.get_name()=="headless" and OS.has_environment("DBG") and rep>float(OS.get_environment("REP"))-0.02: print("      gap ",G," thr ",c.throttle," brk ",c.brake," hp ",snappedf(c.health,0.01)," wedge ",snappedf(g.wedge,0.1)," path ",path.size()," pi ",pi," grounded ",c.grounded," up ",snappedf(c.global_basis.y.y,0.01)," NEARCARS ",get_tree().get_nodes_in_group("cars").filter(func(o): return o!=c and o.global_position.distance_to(c.global_position)<14.0).map(func(o): return [o.kind,(c.global_transform.affine_inverse()*o.global_position).snappedf(0.1),"P" if o.parked else ("L" if o.lane!=null else ""),"frz" if o.freeze else "phys",snappedf(o.speed,0.1)])," wants ",(c.global_transform.affine_inverse()*path[mini(pi,path.size()-1)]).snappedf(0.1) if path.size() else "")
	if not Inp.held.gas: Inp.held.erase("gas")
	if not Inp.held.brake: Inp.held.erase("brake")

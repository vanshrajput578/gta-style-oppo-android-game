class_name Traffic extends Node
# Ambient traffic: lane following, gaps, signals, junction curves, buses, parked cars. Cars near trouble switch to real physics.
var g; var cars:Array=[]; var parked:Array=[]; var tick:=0.0; var ptick:=0.0; var R:Roads; var enabled:=true; var used={}; var occ={}; var density:=1.0
const MIX=["hatch","hatch","sedan","sedan","taxi","taxi","rick","rick","rick","suv","van","truck","pickup","bus","coupe","sedan"]
func setup(game):
	g=game; R=g.roads; var ls=g.world.city.parked # keep the kerb free in front of places that matter
	for i in ls.size():
		for k in g.poi:
			var q=g.poi[k]
			if Vector2(ls[i][0]-q.x,ls[i][1]-q.z).length()<17.0: used[i]=true
func hot(c,o)->bool: # is something about to touch this kinematic car?
	if o==null or o==c or not is_instance_valid(o) or o.freeze: return false
	var r=o.global_position-c.global_position; var reach=(o.m.dims[2]+c.m.dims[2])*0.5+0.6; var l=r.length()
	if l>reach+4.0: return false
	var rv=o.linear_velocity-c.last_v; return l<reach+maxf(0.0,-rv.dot(r/maxf(l,0.01)))*0.12 and (rv.length()>0.7 or o.throttle!=0.0)
func add(kind:String,e:int,d:int,l:int,s:float)->Car:
	var c=Car.make(kind); g.add_child(c); c.hold(); c.lane={e=e,d=d,l=mini(l,R.edges[e].lanes-1),s=s,v=5.0,turn=null,next=null,wait=0.0,vmax=randf_range(8.5,12.0)*(0.75 if kind in ["bus","truck","rick"] else 1.0),stuck=0.0,wake=0.0,stop=0.0}; pose(c); c.reset_physics_interpolation(); c.occupant="driver"; cars.append(c); rick_driver(c); return c
func rick_driver(c):
	if c.kind=="rick" and not c.sdriver: c.sdriver=Person.make("vendor_m",Color(0.66,0.56,0.34),Color(0.5,0.42,0.28)); c.add_child(c.sdriver); c.sdriver.position=c.seat()-Vector3(0,c.sdriver.hip*1.0-0.10,0.06); c.sdriver.play("drive")
func pose(c):
	var L=c.lane; var p:Vector3; var h:Vector2
	if L.turn: var T=L.turn; var u=clampf(L.s/T.len,0,1); p=T.a.bezier_interpolate(T.b,T.c,T.d,u); var q=T.a.bezier_derivative(T.b,T.c,T.d,maxf(0.01,minf(u,0.99))); h=Vector2(q.x,q.z).normalized()
	else: var q=R.lane_at(L.e,L.d,L.l,L.s); p=q[0]; h=q[1]
	var y=p.y if R.edges[L.e].cls=="ghat" else 0.0
	c.global_transform=Transform3D(Basis.looking_at(Vector3(-h.x,0,-h.y),Vector3.UP),Vector3(p.x,y,p.z)); c.last_v=c.global_basis.z*L.v
func crossing_busy(e:int,a:Vector3,b:Vector3)->bool:
	var m=(a+b)*0.5
	for c in cars+([g.player.car] if g.player.car else []):
		if c.last_v.length()<=1.5: continue
		var d=m-c.global_position
		if d.length()<16.0 and d.normalized().dot(c.global_basis.z)>0.6: return true
	return false
func gap(c,L,look:float)->Array: # distance and speed of whatever is ahead
	var best=look; var bv=0.0; var inv=c.global_transform.affine_inverse(); var hl=c.m.dims[2]*0.5; var hw=c.m.dims[0]*0.5
	for o in occ.get(cell(c.global_position),[]):
		if o==c or not is_instance_valid(o): continue
		var l=inv*o.global_position
		if l.z<0.0 or l.z>look+8.0 or absf(l.y)>3.0: continue
		var ow=(o.m.dims[0]*0.5 if o is Car else 0.35); var ol=(o.m.dims[2]*0.5 if o is Car else 0.35)
		if o is Car: var al=absf(o.global_basis.z.dot(c.global_basis.z)); ow=lerpf(ol,ow,al); ol=lerpf(o.m.dims[0]*0.5,ol,al)
		if absf(l.x)>hw+ow+0.12: continue
		var d=l.z-hl-ol
		if d<best: best=maxf(d,0.0); bv=maxf(0.0,(o.last_v if o is Car else Vector3.ZERO).dot(c.global_basis.z))
	return [best,bv]
func cell(p:Vector3)->Vector2i: return Vector2i(floori(p.x/40.0),floori(p.z/40.0))
func index():
	occ.clear(); var all:Array=cars.duplicate(); all.append_array(g.get_tree().get_nodes_in_group("racers")); all.append_array(g.heat.units)
	if g.player.car: all.append(g.player.car)
	else: all.append(g.player)
	for p in parked:
		if is_instance_valid(p): all.append(p)
	for n in g.get_tree().get_nodes_in_group("npcs"):
		if n.global_position.y<0.09 or n.state=="down" or n.state=="fight": all.append(n)
	for o in all:
		if not is_instance_valid(o): continue
		var k=cell(o.global_position)
		for i in range(-1,2):
			for j in range(-1,2): occ.get_or_add(k+Vector2i(i,j),[]).append(o)
func _physics_process(dt):
	if not g: return
	index(); var pc=g.player.car; var pp:Vector3=g.player.pos(); var act:Array=g.get_tree().get_nodes_in_group("racers")+g.heat.units
	if pc: act.append(pc)
	for c in parked+([g.mycar] if is_instance_valid(g.mycar) and g.mycar!=pc else []):
		if is_instance_valid(c) and c.freeze:
			for o in act:
				if hot(c,o):
					c.enter_physics(Vector3.ZERO); break
	for c in cars.duplicate():
		if not is_instance_valid(c): cars.erase(c); continue
		var L=c.lane
		if L==null: cars.erase(c); continue
		if c.freeze:
			# switch to physics just before something can touch it
			var h=false
			for o in act:
				if hot(c,o):
					h=true; break
			if h: c.enter_physics(c.last_v); c.ai=true; L.wake=0.0
			else: advance(c,L,dt)
		else: awake(c,L,dt)
	tick-=dt; ptick-=dt
	if tick<=0.0: tick=0.25; populate(pp)
	if ptick<=0.0: ptick=0.6; park(pp)
func advance(c,L,dt):
	if L.stop>0.0: L.stop-=dt; L.v=0.0; c.brake=1.0; c.last_v=Vector3.ZERO; return
	var look=9.0+L.v*2.2; var G=gap(c,L,look); var v0=L.vmax*(0.82 if g.world.rain>0.5 else 1.0); var lim=look; var e=R.ends(L.e,L.d)
	if L.turn: v0=minf(v0,6.2 if L.turn.sharp else 9.0)
	else:
		var left_=e[1]-L.s
		if L.next==null: L.next=choose(L)
		if L.next==null: v0=0.0
		else:
			if absf(L.next[2])>0.5: v0=minf(v0,sqrt(5.5*5.5+2*2.2*maxf(0,left_)))
			var k=Vector2i(L.e,1 if L.d==0 else 0)
			if R.sig.has(k) and left_>-0.5: 
				var st=g.world.signal_state(k.x,k.y,g.world.sigt)
				if st==0 or st==1 and left_>L.v*1.1: lim=minf(lim,maxf(0.0,left_-c.m.dims[2]*0.5+1.0))
	var s=minf(G[0],lim); var dv=L.v-(G[1] if G[0]<=lim else 0.0); var ss=2.0+maxf(0.0,L.v*1.05+L.v*dv/(2.0*sqrt(2.4*3.6))); var a=2.4*(1.0-pow(L.v/maxf(v0,0.1),4.0)-pow(ss/maxf(s,0.3),2.0)) if s<look else 2.4*(1.0-pow(L.v/maxf(v0,0.1),4.0)); a=clampf(a,-9.0,2.4); L.v=maxf(0.0,L.v+a*dt); c.brake=1.0 if a<-0.8 or L.v<0.2 else 0.0; L.s+=L.v*dt; c.steer=signf(L.next[2]) if L.next and absf(L.next[2])>0.5 and (L.turn or e[1]-L.s<24.0) else 0.0
	L.stuck=L.stuck+dt if L.v<0.3 else 0.0
	if L.stuck>5.0 and G[0]<4.0 and randf()<dt*0.25: c.horn()
	if L.turn:
		if L.s>=L.turn.len: L.s=R.ends(L.next[0],L.next[1])[0]+(L.s-L.turn.len); L.e=L.next[0]; L.d=L.next[1]; L.l=L.turn.l; L.turn=null; L.next=null
	elif L.s>=e[1] and L.next:
		var n=L.next; var A=R.lane_at(L.e,L.d,L.l,e[1]); var l2=0 if n[2]<-0.5 else (R.edges[n[0]].lanes-1 if n[2]>0.5 else mini(L.l,R.edges[n[0]].lanes-1)); var B=R.lane_at(n[0],n[1],l2,R.ends(n[0],n[1])[0]); var ds=A[0].distance_to(B[0]); var k=ds*0.42
		L.turn={a=A[0],b=A[0]+Vector3(A[1].x,0,A[1].y)*k,c=B[0]-Vector3(B[1].x,0,B[1].y)*k,d=B[0],len=maxf(1.0,ds*(1.0+0.12*absf(n[2]))),sharp=absf(n[2])>0.5,l=l2}; L.s-=e[1]
	if c.kind=="bus" and not L.turn and L.get("served",-1)!=L.e and L.s>R.edges[L.e].len*0.5 and R.edges[L.e].lanes==2: L.served=L.e; L.stop=5.0
	pose(c)
func choose(L):
	var x=R.exits(L.e,L.d); x=x.filter(func(q): return absf(q[2])<2.6)
	if x.is_empty(): return null
	if L.has("route") and L.route.size():
		for q in x:
			if q[0]==L.route[0]: L.route.pop_front(); return q
	return x.pick_random()
func awake(c,L,dt): # physics-driven car under its own driver
	L.wake+=dt
	if c.health<=0.05 or L.get("angry",0.0)>0.0:
		L.angry=L.get("angry",0.0)-dt; c.throttle=0; c.brake=1.0
		if randf()<dt*0.5: c.horn()
		if c.health<=0.05: leave(c)
		return
	if L.turn: L.e=L.next[0]; L.d=L.next[1]; L.l=L.turn.l; L.turn=null; L.next=null
	var n=R.nearest_lane(c.global_position,Vector2(c.global_basis.z.x,c.global_basis.z.z)); var ed=R.edges[n[0]]; var here=R.lane_at(n[0],n[1],mini(L.l,ed.lanes-1),n[3]); var tg=R.lane_at(n[0],n[1],mini(L.l,ed.lanes-1),n[3]+7.0)
	var G=gap(c,L,14.0); Driver.steer(c,tg[0],minf(6.5,G[0]*0.8))
	if G[0]<1.5: c.brake=1.0; c.throttle=0.0
	var off=Vector2(c.global_position.x-here[0].x,c.global_position.z-here[0].z).length(); var al=Vector2(c.global_basis.z.x,c.global_basis.z.z).normalized().dot(here[1]); var pc=g.player.car
	if L.wake>1.6 and off<0.7 and al>0.985 and c.grounded>=3 and (pc==null or pc.global_position.distance_to(c.global_position)>9.0) and n[3]>R.ends(n[0],n[1])[0] and n[3]<R.ends(n[0],n[1])[1]: L.e=n[0]; L.d=n[1]; L.l=mini(L.l,ed.lanes-1); L.s=n[3]; L.v=maxf(0,c.fwd_speed); L.next=null; c.ai=false; c.hold(); pose(c)
	elif L.wake>14.0 and c.speed<0.6 and not g.cam.sees(c.global_position): remove(c)
func leave(c): # the driver gives up on a wrecked car
	c.lane=null; c.ai=false; c.occupant=""
	if c.sdriver: c.sdriver.queue_free(); c.sdriver=null
	cars.erase(c); parked.append(c); var n=g.people.passer(c.door()); n.scare(c.global_position)
func remove(c):
	cars.erase(c)
	if is_instance_valid(c): c.queue_free()
func populate(pp:Vector3):
	for c in cars.duplicate():
		var d=c.global_position.distance_to(pp)
		if d>210.0 or d>95.0 and not g.cam.sees(c.global_position) and c.lane.stuck>16.0: remove(c)
	if not enabled: return
	var want=int([9,16,26][Env.cfg.quality]*density*(0.45 if g.world.hour<5.5 or g.world.hour>23.3 else 1.0))
	if cars.size()>=want: return
	for k in 10:
		var i=randi()%R.edges.size(); var e=R.edges[i]
		if e.cls=="ghat" or e.len<40: continue
		var d=randi()%2; var s=randf_range(R.ends(i,d)[0],R.ends(i,d)[1]); var l=randi()%e.lanes; var q=R.lane_at(i,d,l,s); var ds=q[0].distance_to(pp)
		if ds<(38.0 if g.booting else 80.0) or ds>185.0: continue
		if not g.booting and ds<150.0 and g.cam.sees(q[0]+Vector3(0,1,0)): continue
		var ok=true
		for c in cars:
			if c.global_position.distance_to(q[0])<16.0: ok=false; break
		if not ok: continue
		var kind=MIX.pick_random()
		if e.cls=="dock": kind=["truck","truck","van","pickup"].pick_random()
		if kind=="bus" and e.lanes<2: kind="rick"
		add(kind,i,d,l,s)
		if not g.booting: break
func park(pp:Vector3):
	var ls=g.world.city.parked; var lim=[60.0,75.0,95.0][Env.cfg.quality]; var mx=[8,13,20][Env.cfg.quality]
	for c in parked.duplicate():
		if not is_instance_valid(c): parked.erase(c); continue
		if c==g.player.car or c.mission: parked.erase(c); continue
		if c.global_position.distance_to(pp)>lim+20.0 and c!=g.player.last_car: parked.erase(c); used.erase(c.get_meta("slot",-1)); c.queue_free()
	if parked.size()>=mx: return
	for i in ls.size():
		var q=ls[i]
		if used.has(i) or absf(q[0]-pp.x)>lim or absf(q[1]-pp.z)>lim: continue
		var p=Vector3(q[0],0,q[1]); var d=p.distance_to(pp)
		if d>lim or d<30.0 and not g.booting: continue
		used[i]=true; var c=Car.make(["hatch","sedan","rick","hatch","suv","van","pickup","sedan","taxi","coupe"][(i*7)%10] if (i*7)%10!=9 or i%3==0 else "hatch"); g.add_child(c); c.place(p,Vector3(sin(q[2]),0,cos(q[2]))); c.hold(); c.parked=true; c.set_meta("slot",i); parked.append(c)
		if parked.size()>=mx or not g.booting: return
func clear_near(p:Vector3,r:float):
	for c in cars.duplicate():
		if c.global_position.distance_to(p)<r: remove(c)
	for c in parked.duplicate():
		if is_instance_valid(c) and c.global_position.distance_to(p)<r and c!=g.player.last_car: parked.erase(c); c.queue_free()

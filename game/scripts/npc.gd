class_name Npc extends CharacterBody3D
# One citizen (or officer, or thug) while they are close enough to be seen.
var info:={}; var p:Person; var state:="idle"; var path:Array=[]; var pi:=0; var spd:=1.35; var yaw:=0.0; var t:=0.0; var hp:=1.0; var foe=null; var cd:=0.0; var vel:=Vector3.ZERO; var dest_cb=null; var anim_i:=0; var after:="walk"; var home_pos:=Vector3.ZERO; var hostile:=false; var cop:=false; var boss:=false; var mission:=false; var seen_t:=0.0; var talk_t:=0.0; var follow=null; var work:={}; var downs:=0; var gun:=false; var dead:=false; var stuck:=0.0; var tag:=""; var shove:=0.0
signal downed(n)
static func make(i:Dictionary)->Npc:
	var n=Npc.new(); n.info=i; n.p=Person.make(i.arch,i.get("top"),i.get("bot")); n.add_child(n.p); var c=CollisionShape3D.new(); var s=CapsuleShape3D.new(); s.radius=0.27; s.height=1.7; c.shape=s; c.position.y=0.86; n.add_child(c); n.collision_layer=4; n.collision_mask=1|2; n.floor_snap_length=0.4; n.yaw=randf()*TAU; return n
func _ready(): add_to_group("npcs"); p.rotation.y=yaw
func face(q:Vector3,dt:float,k:=8.0): var d=q-global_position; if Vector2(d.x,d.z).length()>0.05: yaw=lerp_angle(yaw,atan2(d.x,d.z),1.0-exp(-k*dt))
func dist(q:Vector3)->float: return Vector2(q.x-global_position.x,q.z-global_position.z).length()
func go(to:Vector3,speed:=1.35,cb=null): path=Env.game.roads.walk(global_position,to); pi=0; spd=speed; state="walk"; dest_cb=cb
func do_work(w:Dictionary): work=w; state="work"; t=0.0; anim_i=0; p.hand(w.get("item",""))
func _physics_process(dt):
	var g=Env.game; if not g: return
	if not is_instance_valid(p): queue_free(); return # was sitting in a car that no longer exists
	cd=maxf(0,cd-dt); talk_t=maxf(0,talk_t-dt); t+=dt
	match state:
		"idle": p.play("idle")
		"walk": _walk(dt,g)
		"work": _work(dt,g)
		"talk": p.play("talk" if fmod(t,6.0)<3.4 else "listen"); face(g.player.global_position,dt); if talk_t<=0.0: state=after; t=0
		"flee": _flee(dt,g)
		"cower": p.play("handsup"); if t>5.0: state="flee"; t=0; path=[]
		"down": _down(dt,g)
		"stun": p.play("shock",1.0,0.05); p.mesh.set_instance_shader_parameter("hurt",maxf(0,1.0-t*1.4)); if t>0.75: p.mesh.set_instance_shader_parameter("hurt",0.0); fall(Vector3.ZERO,false)
		"fight": _fight(dt,g)
		"follow": _follow(dt,g)
	p.rotation.y=yaw
func _walk(dt,g):
	if pi>=path.size():
		var cb=dest_cb; dest_cb=null; state="idle"; if cb: cb.call()
		return
	var q=path[pi]; var to:Vector3=q[0]; var d=dist(to); var wait=false
	if q[1] and q[2]>=0: # zebra crossing: wait for a gap, then go
		var prev=path[pi-1][0] if pi>0 else global_position
		if dist(prev)<1.2 and g.traffic.crossing_busy(int(q[2]),global_position,to): wait=true
	var pl=g.player; if not wait and pl.car==null: var rel=pl.global_position-global_position; var f=Vector3(sin(yaw),0,cos(yaw)); if rel.length()<1.1 and rel.dot(f)>0.2: shove=0.6
	shove=maxf(0,shove-dt)
	if wait: p.play("idle"); face(to,dt); return
	if d<0.35: pi+=1; return
	face(to,dt,7.0); var s=spd*(0.35 if shove>0 else 1.0); var dir=Vector3(to.x-global_position.x,0,to.z-global_position.z).normalized(); var side=Vector3(dir.z,0,-dir.x)*(0.9 if shove>0 else 0.0)
	global_position+=(dir+side)*minf(s*dt,d); var gy=0.13 if absf(to.y)<1.0 else g.world.height_at(global_position.x,global_position.z)+0.1; if q[1]: gy=0.02
	global_position.y=lerpf(global_position.y,gy,1.0-exp(-9*dt)); var carry=p.kit=="box"
	if spd>3.6: p.pace("run",spd)
	else: p.pace("walk_carry" if carry else "walk",s)
func _work(dt,g):
	var a=work.get("anims",["idle"]); var n=int(t/work.get("each",7.0))%a.size(); p.play(a[n],work.get("rate",1.0),0.35)
	if work.has("yaw"): yaw=lerp_angle(yaw,work.yaw+work.get("sway",0.0)*sin(t*0.3),1.0-exp(-4*dt))
	if work.has("beat"): # sweeps or patrols along a short beat
		var o=work.beat; var k=pingpong(t*work.get("bspd",0.35),1.0); var q=(work.pos as Vector3).lerp(o,k); var mv=q-global_position; mv.y=0; if mv.length()>0.02: yaw=lerp_angle(yaw,atan2(mv.x,mv.z),1.0-exp(-3*dt)); global_position+=mv.limit_length(1.4*dt)
	var pl=g.player; if pl.car==null and talk_t<=0 and dist(pl.global_position)<2.0 and not work.has("beat"): var d=pl.global_position-global_position; p.skel.set_bone_pose_rotation(5,Quaternion(Vector3.UP,clampf(angle_difference(yaw,atan2(d.x,d.z)),-1.1,1.1)))
func move_on(): # finished with an errand stop
	if state=="work" and info.get("errand"): p.hand(""); Env.game.people.place(info,self)
func scare(from:Vector3,hard:=false):
	if state in ["down","stun","fight"] or cop or hostile or mission: return
	if hard and randf()<0.25: state="cower"; t=0; p.hand(""); return
	state="flee"; t=0; p.hand(""); path=[]; vel=(global_position-from); vel.y=0
func _flee(dt,g):
	if path.is_empty() or pi>=path.size():
		if t>9.0: state="walk"; path=[]; pi=0; dest_cb=info.get("resume"); return
		var a=vel.normalized() if vel.length()>0.1 else Vector3(randf()-0.5,0,randf()-0.5).normalized(); path=g.roads.walk(global_position,global_position+a*70.0+Vector3(randf()-0.5,0,randf()-0.5)*30.0); pi=0
		for q in path: q[1]=false
	var to:Vector3=path[pi][0]; if dist(to)<0.6: pi+=1; return
	face(to,dt,10); var d=Vector3(to.x-global_position.x,0,to.z-global_position.z).normalized(); global_position+=d*4.7*dt; global_position.y=lerpf(global_position.y,0.13,0.2); p.play("panic",1.0)
	if t>14.0: state="walk"; dest_cb=info.get("resume"); path=[]; pi=0
func fall(v:Vector3,front:=false):
	if state=="down": vel+=v*0.5; return
	state="down"; t=0; vel=v; downs+=1; p.hand(""); p.replay("faceplant" if front else "knock"); downed.emit(self)
func _down(dt,g):
	vel.y=clampf(vel.y-16.0*dt,-25.0,5.5); velocity=vel; move_and_slide(); vel=velocity
	if is_on_floor(): vel=vel.move_toward(Vector3.ZERO,9.0*dt); vel.y=-0.5
	if dead: return
	var up=5.0 if not cop else 6.5
	if hostile and not boss: up=1e9 if hp<=0.0 else 2.2
	if t>up and not p.rising(): p.rise(1.2)
	elif p.rising() and not p.busy():
		if hostile or cop: state="fight" if foe else "idle"; hp=maxf(hp,0.6 if cop else 0.05)
		else: state="flee"; t=4.0; path=[]
func strike(dmg:float,from:Vector3,heavy:=false):
	if state=="down": return
	var g=Env.game; hp-=dmg; g.audio.at("punch",global_position); var away=(global_position-from); away.y=0; away=away.normalized()
	if hp<=0.0 or heavy and randf()<0.5: fall(away*(4.2 if heavy else 2.6)+Vector3(0,2.0,0))
	else: p.flinch(); global_position+=away*0.18; cd=maxf(cd,0.45); yaw=atan2(-away.x,-away.z)
	if not hostile and not cop and not mission: # some people fight back
		if info.get("brave",false) and state!="fight": foe=g.player; state="fight"; t=0
		elif state!="down": state="flee"; vel=away; t=0; path=[]
func zap():
	if state in ["down","stun"]: return
	hp-=0.55 if boss else 1.2; state="stun"; t=0; p.hand("")
func _fight(dt,g):
	if foe==null or not is_instance_valid(foe): state="idle"; return
	var pl=foe; var q:Vector3=pl.global_position; var d=dist(q)
	if pl==g.player and (pl.down or (pl.car!=null and not cop)): p.play("idle"); return
	if not hostile and not cop and d>14.0: foe=null; state="walk"; path=[]; pi=0; dest_cb=info.get("resume"); return
	face(q,dt,9); var v=Vector3.ZERO; var f=Vector3(sin(yaw),0,cos(yaw)); var reach=1.25; var want=reach
	if gun: want=8.5 if d>4 else 5.0; p.hand("pistol")
	elif boss or tag=="baton": p.hand("baton")
	# keep apart from friends
	for o in g.get_tree().get_nodes_in_group("npcs"):
		if o!=self and o.state=="fight":
			var r=global_position-o.global_position; r.y=0; var l=r.length(); if l<1.2 and l>0.01: v+=r/l*(1.2-l)*2.0
	if d>want: v+=f*(4.4 if d>5 else 3.0)*(1.0 if not boss else 1.15)
	elif d<want*0.55: v-=f*1.4
	else:
		if p.acting(): pass
		elif cd<=0.0:
			if gun:
				if g.los(global_position+Vector3(0,1.4,0),q+Vector3(0,1.1,0)): cd=randf_range(1.8,3.0); p.replay("aim"); Fx.arc(global_position+f*0.6+Vector3(0,1.42,0),q+Vector3(randf()-0.5,1.1,randf()-0.5)*0.4+Vector3(0,0.7,0)); g.audio.at("zap",global_position); if randf()<(0.62 if not pl.running else 0.38): pl.hurt(0.16,global_position)
			elif cop and pl==g.player and pl.fighting<=0.0: pass # tries to detain, see Heat
			elif pl==g.player and g.played<g.strike_at: pass # one at a time: a crowd takes turns
			else: cd=randf_range(0.9,1.6)*(0.75 if boss else 1.0); g.strike_at=g.played+(1.25 if Env.save.mission<4 else 0.8); var mv=["punch_l","punch_r","hook","kick","kick_round" if boss or cop else "punch_r"].pick_random(); p.replay(mv); get_tree().create_timer(Person.HIT[mv],false).timeout.connect(_land.bind(pl))
	var moving=v.length()>0.5; vel.y=vel.y-14*dt if not is_on_floor() else -0.5; velocity=Vector3(v.x,vel.y,v.z); move_and_slide()
	if not p.acting():
		if moving: p.pace("run" if v.length()>3.4 else "aim_walk" if gun else "walk",v.length())
		else: p.play("aim" if gun else "fight")
	if moving and get_real_velocity().length()<0.4: stuck+=dt
	else: stuck=0
	if stuck>1.6: stuck=0; global_position=g.roads.side_point(global_position) if d>12 and not g.cam.sees(global_position) else global_position+Vector3(-f.z,0,f.x)*0.6
func _land(pl):
	if state!="fight" or not is_instance_valid(pl) or dist(pl.global_position)>1.75: return
	if pl==Env.game.player: pl.hurt((0.055 if Env.save.mission<4 else 0.07)*(1.7 if boss else 1.0)*(1.25 if tag=="baton" else 1.0),global_position)
	else: pl.strike(0.3,global_position)
func _follow(dt,g):
	var q:Vector3=follow.global_position; var d=dist(q); var v=Vector3.ZERO
	if d>2.2: face(q,dt); v=Vector3(sin(yaw),0,cos(yaw))*(5.0 if d>6 else (3.2 if d>3.5 else 1.6))
	vel.y=vel.y-14*dt if not is_on_floor() else -0.5; velocity=Vector3(v.x,vel.y,v.z); move_and_slide()
	if v==Vector3.ZERO: p.play("idle")
	else: p.pace("run" if v.length()>2.5 else "walk",v.length())
	if d>40.0: global_position=q-Vector3(sin(g.player.yaw),0,cos(g.player.yaw))*4.0

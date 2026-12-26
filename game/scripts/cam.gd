class_name Cam extends Camera3D
# Third-person camera: orbit on foot, chase in cars, framed shots for conversations.
var g; var yaw:=0.0; var pitch:=-0.16; var dist:=3.6; var idle:=9.0; var shake:=0.0; var shot={}; var cur:=3.6; var view:=0; var sm:=Vector3.ZERO; var kick:=0.0; var fly_t:=0.0; var pos_s:=Vector3.ZERO
func _init(): physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF; far=2200.0; near=0.12; fov=62.0; process_priority=50
func snap(): var p=g.player; yaw=p.yaw if not p.car else atan2(p.car.global_basis.z.x,p.car.global_basis.z.z); pitch=-0.16; idle=9.0; sm=p.pos(); cur=3.0
func flat()->Vector3: return Vector3(sin(yaw),0,cos(yaw))
func sees(q:Vector3)->bool: return is_position_in_frustum(q) and global_position.distance_to(q)<190.0
func frame(a:Vector3,b:Vector3,f:=46.0): shot={a=a,b=b,f=f}
func unframe(): shot={}
func _process(dt):
	if not g or not g.player: return
	var P=g.player; shake=maxf(0,shake-dt*1.6); var vs=get_viewport().get_visible_rect().size; var tall=vs.y>vs.x; keep_aspect=Camera3D.KEEP_WIDTH if tall else Camera3D.KEEP_HEIGHT
	if shot.size():
		var w=1.0-exp(-6.0*dt); global_position=global_position.lerp(shot.a,w) if global_position.distance_to(shot.a)<14.0 else shot.a; var q=Transform3D(Basis(),global_position).looking_at(shot.b).basis; basis=basis.orthonormalized().slerp(q,w); fov=lerpf(fov,shot.f*(1.0 if not tall else 0.86),w); Inp.look=Vector2.ZERO; return
	var lk=Inp.look*Env.cfg.sens*0.0042; Inp.look=Vector2.ZERO
	if lk.length()>0.0002: idle=0.0
	else: idle+=dt
	yaw-=lk.x; pitch=clampf(pitch-lk.y*(-1.0 if Env.cfg.invert else 1.0),-1.15,0.55); var piv:Vector3; var want:float; var f=62.0
	if P.car:
		var c=P.car; var t=c.get_global_transform_interpolated(); var v=c.linear_velocity; var h=atan2(t.basis.z.x,t.basis.z.z)
		if c.speed>4.0 and v.dot(t.basis.z)>0: h=lerp_angle(h,atan2(v.x,v.z),0.35)
		if idle>1.1: yaw=lerp_angle(yaw,h,1.0-exp(-(2.2+minf(c.speed,25.0)*0.10)*dt)); pitch=lerpf(pitch,-0.17,1.0-exp(-2.0*dt))
		var L=c.m.dims[2]; piv=t.origin+Vector3(0,c.m.dims[1]*0.78+0.45,0); want=(L*0.95+2.1)*[1.0,1.45,0.72][view]*(1.25 if tall else 1.0); f=62.0+clampf(c.speed*0.62,0,20)+(6.0 if c.boosted>0 else 0.0)
	else:
		var t=P.get_global_transform_interpolated(); piv=t.origin+Vector3(0,1.52,0)+Vector3(-cos(yaw),0,sin(yaw))*(0.34 if P.aim_t>0 else 0.18); want=(3.3 if P.aim_t<=0 else 2.3)*[1.0,1.5,0.7][view]*(1.15 if tall else 1.0); f=60.0+(5.0 if P.running else 0.0)
		if idle>2.2 and P.speed()>1.0: yaw=lerp_angle(yaw,P.yaw,1.0-exp(-0.9*dt)*1.0) if absf(angle_difference(yaw,P.yaw))<2.4 else yaw; pitch=lerpf(pitch,-0.14,1.0-exp(-0.8*dt))
	var d=Vector3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch)); var ex=[P.get_rid()]
	if P.car: ex.append(P.car.get_rid())
	var q=PhysicsRayQueryParameters3D.create(piv,piv-d*(want+0.35),1); q.exclude=ex; var hit=get_world_3d().direct_space_state.intersect_ray(q); var L2=want
	if hit: L2=maxf(0.7,piv.distance_to(hit.position)-0.35)
	cur=L2 if L2<cur else lerpf(cur,L2,1.0-exp(-4.0*dt)); var pos=piv-d*cur; pos.y=maxf(pos.y,g.world.height_at(pos.x,pos.z)+0.25 if pos.y<8 else -1.2); pos.y=maxf(pos.y,-1.25)
	global_position=pos; look_at(piv+d*2.0+Vector3(0,0.05,0)); fov=lerpf(fov,f*(1.0 if not tall else 0.92),1.0-exp(-5.0*dt))
	if shake>0.0: var t=Time.get_ticks_msec()*0.001; rotation+=Vector3(sin(t*47.0),sin(t*39.0+1.0),sin(t*53.0+2.0)*0.6)*shake*shake*0.05

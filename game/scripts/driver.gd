class_name Driver extends RefCounted
# Shared steering and speed control for computer drivers.
static func steer(c:Car,to:Vector3,v:float):
	var l=c.global_transform.affine_inverse()*to; var a=atan2(l.x,maxf(l.z,0.01)) if l.z>0.0 else signf(l.x)*1.4; var lim=lerpf(0.62,0.10,clampf(absf(c.fwd_speed)/42.0,0,1)); c.steer=clampf(a*1.5/lim,-1,1); var turn=clampf(absf(a)*1.6,0,1); var want=v*(1.0-0.55*turn); var d=want-c.fwd_speed
	c.throttle=clampf(d*0.45,0,1); c.brake=clampf(-d*0.22,0,1) if d<-1.0 else 0.0; c.handbrake=false
static func follow(c:Car,path:PackedVector3Array,i:int,v:float,look:=7.0)->int: # pure pursuit along a polyline, returns new index
	var p=c.global_position; var n=path.size()
	while i<n-1 and Vector2(path[i].x-p.x,path[i].z-p.z).length()<look+c.speed*0.30: i+=1
	var bend=0.0
	for k in range(i,mini(i+5,n-2)):
		var a=(path[k+1]-path[k]); var b=(path[k+2]-path[k+1])
		if a.length()>0.5 and b.length()>0.5: bend=maxf(bend,a.angle_to(b)/(1.0+0.35*(k-i)))
	var vv=v/(1.0+bend*2.6*clampf(v/16.0,0.3,1.6)); steer(c,path[i],vv)
	if c.speed<0.8: c.set_meta("jam",float(c.get_meta("jam",0.0))+1.0/60.0)
	else: c.set_meta("jam",maxf(0.0,float(c.get_meta("jam",0.0))-0.05))
	var j=float(c.get_meta("jam",0.0))
	if j>1.0: c.throttle=-0.9; c.brake=0.0; c.steer=-c.steer; if j>2.1: c.set_meta("jam",-0.6)
	return i

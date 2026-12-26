extends "res://tools/build_city.gd"
# characters, animation library, vehicles
const BN=["pelvis","spine_01","spine_02","spine_03","neck_01","head","clavicle_l","upperarm_l","lowerarm_l","hand_l","fingers_l","thigh_l","calf_l","foot_l","ball_l","clavicle_r","upperarm_r","lowerarm_r","hand_r","fingers_r","thigh_r","calf_r","foot_r","ball_r"]
func _init():
	var a=OS.get_cmdline_user_args(); if a.is_empty() or "anims" in a: anims()
	for f in DirAccess.get_files_at("res://assets/chars"):
			if f.ends_with(".bin") and (a.is_empty() or "chars" in a or "char:"+f.trim_suffix(".bin") in a):
				character(f.trim_suffix(".bin"))
	if a.is_empty() or "cars" in a: cars()
	quit()
func character(n:String): load("res://tools/build_chars.gd").character(n)
# ---------------------------------------------------------------- animation authoring
# degrees; +x on a leg/arm swings it backwards, -x forwards; knee flex +x, elbow flex -x; character faces +z, left is +x
var lib:AnimationLibrary
func bp(p,c,w): var d=absf(fposmod(p-c+0.5,1.0)-0.5); return exp(-(d*d)/(w*w))
func clip(name:String,len:float,loop:bool,fn:Callable,keys:=0):
	var a=Animation.new(); a.length=len; a.loop_mode=Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE; var n=keys if keys>0 else maxi(2,int(len*16.0)); var tr={}
	for b in BN: var t=a.add_track(Animation.TYPE_ROTATION_3D); a.track_set_path(t,"Skel:"+b); tr[b]=t
	var tp=a.add_track(Animation.TYPE_POSITION_3D); a.track_set_path(tp,"Skel"); var trr=a.add_track(Animation.TYPE_ROTATION_3D); a.track_set_path(trr,"Skel"); var last={}
	for k in n+1:
		var p=float(k)/n; var d:Dictionary=fn.call(p)
		for b in BN:
			var e:Vector3=d.get(b,Vector3.ZERO); var q=Quaternion.from_euler(e*PI/180.0); if last.has(b) and last[b].dot(q)<0: q=-q
			last[b]=q; a.rotation_track_insert_key(tr[b],p*len,q)
		a.position_track_insert_key(tp,p*len,d.get("pos",Vector3.ZERO)); a.rotation_track_insert_key(trr,p*len,Quaternion.from_euler((d.get("rot",Vector3.ZERO) as Vector3)*PI/180.0))
	for b in BN: # drop constant tracks to one key
		var t=tr[b]; var c=true; var q0=a.track_get_key_value(t,0)
		for k in a.track_get_key_count(t):
			if absf(a.track_get_key_value(t,k).dot(q0))<0.99999:
				c=false
		if c:
			while a.track_get_key_count(t)>1:
				a.track_remove_key(t,1)
	lib.add_animation(name,a)
func V(x,y=0.0,z=0.0): return Vector3(x,y,z)
func S(p,k=1.0,o=0.0): return sin(TAU*(p*k+o))
func leg(d,s,thigh,knee,foot,ty=0.0,tz=0.0): d["thigh"+s]=V(thigh,ty,tz); d["calf"+s]=V(knee); d["foot"+s]=V(foot)
func arm(d,s,x,elbow,z=0.0,y=0.0,ey=0.0,hx=0.0): var g=1.0 if s=="_l" else -1.0; d["upperarm"+s]=V(x,y*g,z*g); d["lowerarm"+s]=V(-elbow,ey*g,0.0); d["hand"+s]=V(hx)
func gait(p,st,kn,run,lean,armx,elb,ar=true)->Dictionary:
	var d={}
	for s in ["_l","_r"]:
		var q=fposmod(p+(0.0 if s=="_l" else 0.5),1.0); var th=-(st*0.14+st*cos(TAU*q))+(-10.0*bp(q,0.80,0.12) if run else 0.0); var k=(7.0+10.0*bp(q,0.12,0.08)+kn*bp(q,0.72,0.135)); var ft=-8.0*bp(q,0.0,0.07)+(24.0 if not run else 32.0)*bp(q,0.57,0.07)-th*0.12-k*0.10; leg(d,s,th,k,ft); d["ball"+s]=V(-22.0*bp(q,0.55,0.06))
		if ar: arm(d,s,armx*cos(TAU*q)+(4.0 if not run else 8.0),elb+(-10.0 if not run else -18.0)*cos(TAU*q),6.0 if not run else 10.0,0.0,-18.0 if run else -6.0)
	d["pelvis"]=V(lean*0.4,-6.0*cos(TAU*p)*(1.6 if run else 1.0),2.6*sin(TAU*p)); d["spine_01"]=V(lean*0.3,3.0*cos(TAU*p),-1.5*sin(TAU*p)); d["spine_02"]=V(lean*0.3,5.0*cos(TAU*p),-1.0*sin(TAU*p)); d["spine_03"]=V(0,4.5*cos(TAU*p)); d["neck_01"]=V(-lean*0.4,-3.0*cos(TAU*p)); d["head"]=V(-lean*0.35,-3.0*cos(TAU*p)); d["pos"]=V(0.012*sin(TAU*p),(-0.030+0.016*cos(TAU*(2.0*p-0.5))) if not run else (-0.055+0.045*cos(TAU*(2.0*p-0.72))),0.0); return d
func stand(p,k=1.0)->Dictionary: var b=S(p); var d={"spine_02":V(1.2*b*k),"spine_03":V(0.8*b*k),"clavicle_l":V(0,0,1.2*b),"clavicle_r":V(0,0,-1.2*b),"head":V(-1.0*b,3.0*S(p,1,0.2)),"pelvis":V(0,0,1.2),"spine_01":V(0,0,-1.2)}; leg(d,"_l",-2,3,-1,8.0,1.0); leg(d,"_r",-1,2,-1,-8.0,-1.5); arm(d,"_l",2.0+b,10,5); arm(d,"_r",2.0-b,10,5); return d
func sit(d:Dictionary,kn=82.0,th=-84.0): leg(d,"_l",th,kn,2,6.0); leg(d,"_r",th,kn,2,-6.0); return d
func mixd(a,b,t): var r={}; for k in a.keys()+b.keys(): r[k]=(a.get(k,Vector3.ZERO) as Vector3).lerp(b.get(k,Vector3.ZERO),t); return r
func seq(p,keys): # [[time, pose],...] smooth blend
	for i in range(1,keys.size()):
		if p<=keys[i][0]:
			var t=inverse_lerp(keys[i-1][0],keys[i][0],p); return mixd(keys[i-1][1],keys[i][1],t*t*(3.0-2.0*t))
	return keys[-1][1]
func fight()->Dictionary: var d=stand(0.0); leg(d,"_l",-22,24,-4,18.0); leg(d,"_r",14,22,-10,-26.0); arm(d,"_l",-52,96,8.0,0,-22); arm(d,"_r",-42,108,10.0,0,-26); d["spine_01"]=V(6,-14); d["spine_02"]=V(5,-10); d["head"]=V(-4,20); d["pos"]=V(0,-0.055); return d
func anims():
	lib=AnimationLibrary.new(); clip("idle",3.6,true,func(p): return stand(p)); clip("walk",1.06,true,func(p): return gait(p,25.0,54.0,false,4.0,20.0,16.0)); clip("run",0.66,true,func(p): return gait(p,42.0,92.0,true,13.0,40.0,82.0)); clip("sprint",0.54,true,func(p): return gait(p,52.0,112.0,true,20.0,54.0,92.0))
	clip("panic",0.56,true,func(p): var d=gait(p,48.0,104.0,true,16.0,10.0,60.0,false); arm(d,"_l",-120+12*S(p),70,22); arm(d,"_r",-120-12*S(p),70,22); return d)
	clip("walk_carry",1.1,true,func(p): var d=gait(p,22.0,50.0,false,-3.0,0.0,0.0,false); arm(d,"_l",-34,62,2.0,0,-8); arm(d,"_r",-34,62,2.0,0,-8); return d)
	clip("carry",2.4,true,func(p): var d=stand(p); arm(d,"_l",-34,62,2.0,0,-8); arm(d,"_r",-34,62,2.0,0,-8); d["spine_02"]=V(-4); return d)
	clip("aim",2.0,true,func(p): var d=fight(); arm(d,"_r",-84+S(p),6,2.0,-14.0); arm(d,"_l",-74+S(p),32,-6.0,-26.0,-24); d["spine_01"]=V(3,-8); d["spine_02"]=V(2,-4); d["head"]=V(0,10); return d)
	clip("aim_walk",1.0,true,func(p): var d=gait(p,22.0,48.0,false,5.0,0.0,0.0,false); arm(d,"_r",-84,6,2.0,-14.0); arm(d,"_l",-74,32,-6.0,-26.0,-24); return d)
	clip("jump",0.7,false,func(p): return seq(p,[[0.0,_crouch(26.0)],[0.25,_air(1.0)],[1.0,_air(0.6)]])); clip("fall",0.8,true,func(p): var d=_air(0.7); arm(d,"_l",-20+10*S(p),30,58+8*S(p)); arm(d,"_r",-20-10*S(p),30,58-8*S(p)); return d); clip("land",0.36,false,func(p): return seq(p,[[0.0,_crouch(44.0)],[1.0,stand(0.0)]]))
	for s in ["_l","_r"]:
		var g=1.0 if s=="_l" else -1.0; clip("punch"+s,0.42,false,func(p): var f=fight(); var w=f.duplicate(); w["upperarm"+s]=V(-20,0,14*g); w["lowerarm"+s]=V(-122); w["spine_02"]=V(4,18*g-10); var h=f.duplicate(); arm(h,s,-88,4,-2.0,-10.0); h["spine_01"]=V(8,-20*g-6); h["spine_02"]=V(7,-22*g-4); h["pelvis"]=V(4,-14*g); h["pos"]=V(0,-0.07,0.06); return seq(p,[[0.0,f],[0.22,w],[0.42,h],[0.55,h],[1.0,f]]))
	clip("kick",0.6,false,func(p): var f=fight(); var w=f.duplicate(); leg(w,"_r",-70,96,10); var h=f.duplicate(); leg(h,"_r",-86,10,-20); leg(h,"_l",6,12,-6); h["spine_01"]=V(-14); h["spine_02"]=V(-10); return seq(p,[[0.0,f],[0.3,w],[0.46,h],[0.58,h],[1.0,f]])); clip("fight",1.1,true,func(p): var d=fight(); d["pos"]=V(0.01*S(p),-0.055+0.012*S(p,2)); d["spine_02"]=V(5+1.5*S(p,2),-10+2*S(p)); return d)
	clip("hit",0.42,false,func(p): var f=fight(); var h=f.duplicate(); h["spine_01"]=V(-14,16); h["spine_02"]=V(-12,14); h["head"]=V(-20,26); h["pos"]=V(0,-0.05,-0.06); return seq(p,[[0.0,f],[0.25,h],[1.0,f]]))
	clip("shock",0.5,true,func(p): var d=_crouch(20.0); arm(d,"_l",-30+9*S(p,5),100,16+6*S(p,7)); arm(d,"_r",-30+9*S(p,6),100,16+6*S(p,4)); d["head"]=V(-16+6*S(p,8),6*S(p,5)); d["spine_02"]=V(-6+5*S(p,7),4*S(p,9)); return d,22)
	clip("knock",0.95,false,func(p): var l=_lying(); return seq(p,[[0.0,fight()],[0.25,_fallmid()],[0.62,l],[0.72,mixd(l,_fallmid(),0.06)],[1.0,l]])); clip("lying",2.0,true,func(p): var d=_lying(); d["spine_02"]=V(1.5*S(p)); return d); clip("getup",1.2,false,func(p): return seq(p,[[0.0,_lying()],[0.45,_kneel()],[1.0,stand(0.0)]])); clip("faceplant",0.9,false,func(p): var l=_lying(); l["rot"]=V(86); l["pos"]=V(0,0.13,-0.6); arm(l,"_l",-140,60,30); arm(l,"_r",-150,50,24); return seq(p,[[0.0,gait(0.2,40,80,true,12,40,80)],[0.6,l],[1.0,l]]))
	clip("drive",3.0,true,func(p): var d=sit({}, 62.0,-76.0); arm(d,"_l",-54+S(p),44,-2,-6.0,-14,8); arm(d,"_r",-54-S(p),44,-2,-6.0,-14,8); d["spine_01"]=V(-8); d["spine_02"]=V(-3); d["head"]=V(6,4*S(p)); return d); clip("drive_l",0.6,false,func(p): return _steer(1.0)); clip("drive_r",0.6,false,func(p): return _steer(-1.0)); clip("ride",3.0,true,func(p): var d=sit({},84.0,-80.0); arm(d,"_l",-46,40,6.0,0,-6); arm(d,"_r",-46,40,6.0,0,-6); d["head"]=V(0,8*S(p)); return d)
	clip("sit",4.0,true,func(p): var d=sit({}); arm(d,"_l",-26,40,4.0,0,-18); arm(d,"_r",-26,40,4.0,0,-18); d["spine_01"]=V(4+S(p)); d["head"]=V(4,14*S(p)); return d); clip("sit_phone",4.0,true,func(p): var d=sit({}); arm(d,"_l",-26,40,4.0,0,-18); arm(d,"_r",-34,96,2.0,0,-22); d["spine_02"]=V(12); d["head"]=V(24+2*S(p)); return d)
	clip("enter",0.7,false,func(p): return seq(p,[[0.0,stand(0.0)],[0.45,mixd(stand(0.0),_crouch(60.0),0.9)],[1.0,_steer(0.0)]]))
	clip("talk",3.2,true,func(p): var d=stand(p); arm(d,"_r",-34-16*S(p,2),76+18*S(p,3),10,0,-10+16*S(p,2)); arm(d,"_l",-18-10*S(p,1,0.3),58+14*S(p,2,0.2),8,0,-14); d["head"]=V(3*S(p,3),6*S(p,1)); d["spine_02"]=V(2,4*S(p)); return d); clip("listen",3.6,true,func(p): var d=stand(p); arm(d,"_l",-20,86,2,0,-52); arm(d,"_r",-24,82,2,0,-56); d["head"]=V(4*maxf(0,S(p,2)),-4); return d)
	clip("phone",3.4,true,func(p): var d=stand(p); arm(d,"_r",-46,134,26,0,-18); d["head"]=V(4+2*S(p,2),-6,-8); arm(d,"_l",4,18+8*S(p),6); return d); clip("text",3.4,true,func(p): var d=stand(p); arm(d,"_r",-30,92,0,0,-24); arm(d,"_l",-28,90,0,0,-28); d["head"]=V(26+2*S(p)); d["neck_01"]=V(10); return d)
	clip("sweep",1.7,true,func(p): var d=stand(p); arm(d,"_l",-46+8*S(p),34,2,16*S(p),-20); arm(d,"_r",-30+8*S(p),56,4,16*S(p),-26); d["spine_01"]=V(12,12*S(p)); d["spine_02"]=V(8,14*S(p)); d["head"]=V(12,-14*S(p)); leg(d,"_l",-14,14,0,8); leg(d,"_r",10,10,-6,-8); return d); clip("cook",1.4,true,func(p): var d=stand(p); arm(d,"_r",-42+8*S(p),62+10*S(p,1,0.25),6,12*S(p,1,0.25),-16); arm(d,"_l",-32,64,8,0,-12); d["spine_01"]=V(8); d["head"]=V(18,4*S(p)); return d)
	clip("counter",3.0,true,func(p): var d=stand(p); arm(d,"_r",-38-14*S(p),54+12*S(p,2),6,20*S(p),-8); arm(d,"_l",-36,46,8,0,-8); d["spine_01"]=V(6,6*S(p)); d["head"]=V(10+6*S(p),12*S(p,1,0.2)); return d); clip("wrench",1.2,true,func(p): var d=_crouch(70.0); d["pos"]=V(0,-0.34,0); arm(d,"_r",-68+14*S(p),50-12*S(p),4,8*S(p),-10); arm(d,"_l",-58,54,6,0,-14); d["head"]=V(6); return d)
	clip("engine",1.6,true,func(p): var d=stand(p); d["spine_01"]=V(26); d["spine_02"]=V(18); d["head"]=V(4,6*S(p)); arm(d,"_r",-62+10*S(p,2),40-12*S(p,2),4,0,-10); arm(d,"_l",-66,30,10,0,-8); leg(d,"_l",-20,18,2,8); leg(d,"_r",-8,10,0,-8); return d); clip("hammer",0.9,true,func(p): var d=stand(p); var k=pow(0.5+0.5*S(p),2.0); arm(d,"_r",-50-70*k,40+60*k,8,0,-8); arm(d,"_l",-46,44,8,0,-16); d["spine_01"]=V(16-8*k); d["head"]=V(14); return d)
	clip("type",1.0,true,func(p): var d=stand(p); arm(d,"_l",-36+3*S(p,3),66,2,0,-10,4*S(p,4)); arm(d,"_r",-36-3*S(p,3),66,2,0,-10,4*S(p,5)); d["head"]=V(12); return d); clip("guard",4.0,true,func(p): var d=stand(p); arm(d,"_l",24,30,8,0,30); arm(d,"_r",24,30,8,0,30); d["spine_03"]=V(-4); d["head"]=V(0,24*S(p)); return d); clip("traffic",3.0,true,func(p): var d=stand(p); var k=clampf(S(p)*2.0,-1,1); arm(d,"_r",-88,4,-4.0-30.0*k,0,0,-60); arm(d,"_l",-20-60*maxf(0,-k),20,50*maxf(0,-k)+6); d["head"]=V(0,20*k); return d)
	clip("tea",4.0,true,func(p): var d=stand(p); var k=clampf(S(p)*2.4,0,1); arm(d,"_r",-30-22*k,84+40*k,4,0,-20); d["head"]=V(4-12*k); return d); clip("lean",4.0,true,func(p): var d=stand(p); d["rot"]=V(-7); d["pos"]=V(0,0,0.10); arm(d,"_l",-20,86,2,0,-52); arm(d,"_r",-24,82,2,0,-56); leg(d,"_r",-46,86,20,-4); d["head"]=V(6,16*S(p)); return d); clip("fish",5.0,true,func(p): var d=stand(p); arm(d,"_r",-46+3*S(p),52,2,0,-12); arm(d,"_l",-54+3*S(p),40,2,0,-20); d["head"]=V(8,6*S(p)); return d)
	clip("cheer",1.0,true,func(p): var d=stand(p); arm(d,"_l",-160+14*S(p,2),24,12); arm(d,"_r",-160-14*S(p,2),24,12); d["pos"]=V(0,0.03*absf(S(p)),0); return d); clip("wave",1.6,true,func(p): var d=stand(p); arm(d,"_r",-150,36+10*S(p,2),24,0,16*S(p,2)); return d); clip("handsup",2.0,true,func(p): var d=stand(p); arm(d,"_l",-140,60+3*S(p),30); arm(d,"_r",-140,60-3*S(p),30); return d); clip("stretch",3.0,true,func(p): var d=stand(p); d["spine_01"]=V(0,0,14*S(p)); d["spine_02"]=V(0,0,12*S(p)); arm(d,"_l",-10,70,30,0,60); arm(d,"_r",-164,20,10); return d); clip("busk",1.2,true,func(p): var d=stand(p); arm(d,"_l",-52,70,26,0,-30); arm(d,"_r",-30+4*S(p,4),84,8,0,-46); d["head"]=V(8+3*S(p,2),-10); d["spine_02"]=V(3*S(p,2),4*S(p)); return d); clip("paint",2.2,true,func(p): var d=stand(p); arm(d,"_r",-96+22*S(p),26,4,14*S(p,1,0.25)); arm(d,"_l",-20,60,8,0,-10); d["head"]=V(-8+5*S(p)); return d); clip("dance",1.0,true,func(p): var d=stand(p); arm(d,"_l",-80+26*S(p),70,20); arm(d,"_r",-80-26*S(p),70,20); d["pelvis"]=V(0,10*S(p),5*S(p)); d["spine_02"]=V(0,-14*S(p),-6*S(p)); leg(d,"_l",-14+10*S(p),22-8*S(p),0,10); leg(d,"_r",-14-10*S(p),22+8*S(p),0,-10); d["pos"]=V(0.03*S(p),-0.035+0.02*S(p,2)); return d)
	mocap(); save(lib,"anims.res"); print("clips ",lib.get_animation_list().size())
func mocap(): # real movement from blender/mocap.py replaces the hand-made versions; standing jobs borrow its legs and breathing
	var J=JSON.parse_string(FileAccess.get_file_as_string("res://tools/mocap.json"))
	for n in J:
		var c=J[n]; var a=Animation.new(); a.length=c.len; a.loop_mode=Animation.LOOP_LINEAR if c.loop else Animation.LOOP_NONE; var m=c.pos.size()
		for b in BN:
			var t=a.add_track(Animation.TYPE_ROTATION_3D); a.track_set_path(t,"Skel:"+b)
			for k in m: var q=c.q[b][k]; a.rotation_track_insert_key(t,c.len*k/(m-1),Quaternion(q[0],q[1],q[2],q[3]).normalized())
			var still=true
			for k in m:
				if absf(a.track_get_key_value(t,0).dot(a.track_get_key_value(t,k)))<0.999995:
					still=false
			if still:
				while a.track_get_key_count(t)>1:
					a.track_remove_key(t,1)
		var tp=a.add_track(Animation.TYPE_POSITION_3D); a.track_set_path(tp,"Skel")
		for k in m: a.position_track_insert_key(tp,c.len*k/(m-1),Vector3(c.pos[k][0],c.pos[k][1],c.pos[k][2]))
		var tr=a.add_track(Animation.TYPE_ROTATION_3D); a.track_set_path(tr,"Skel"); a.rotation_track_insert_key(tr,0.0,Quaternion.IDENTITY)
		if lib.has_animation(n): lib.remove_animation(n)
		lib.add_animation(n,a)
	for n in ["talk","listen","phone","text","cook","counter","type","guard","traffic","tea","cheer","wave","handsup","busk","paint"]: _legs(n,"idle")
	_legs("aim_walk","walk_b")
	for n in lib.get_animation_list(): # relaxed or gripping fingers for the hand-made clips
		if not J.has(n):
			for s in ["_l","_r"]:
				var a:Animation=lib.get_animation(n); var t=a.find_track("Skel:fingers"+s,Animation.TYPE_ROTATION_3D); var c=70.0 if n in ["drive","drive_l","drive_r","ride","sweep","hammer","wrench","fish","busk","paint"] or (n.begins_with("aim") and s=="_r") else 24.0
				while a.track_get_key_count(t)>0: a.track_remove_key(t,0)
				a.rotation_track_insert_key(t,0.0,Quaternion.from_euler(Vector3(0,0,deg_to_rad(-c if s=="_l" else c))))
func _legs(n,src): # lower body of src, time-stretched to a whole number of cycles
	var a:Animation=lib.get_animation(n); var s:Animation=lib.get_animation(src); var cyc=maxi(1,roundi(a.length/s.length)); var steps=maxi(8,int(a.length*20))
	for b in ["Skel:pelvis","Skel:thigh_l","Skel:calf_l","Skel:foot_l","Skel:ball_l","Skel:thigh_r","Skel:calf_r","Skel:foot_r","Skel:ball_r","Skel"]:
		for ty in ([Animation.TYPE_ROTATION_3D] if b!="Skel" else [Animation.TYPE_POSITION_3D]):
			var t=a.find_track(b,ty); var u=s.find_track(b,ty); while a.track_get_key_count(t)>0: a.track_remove_key(t,0)
			for k in steps+1:
				var at=fmod(s.length*cyc*k/steps,s.length) if k<steps else 0.0
				if ty==Animation.TYPE_ROTATION_3D: a.rotation_track_insert_key(t,a.length*k/steps,s.rotation_track_interpolate(u,at))
				else: a.position_track_insert_key(t,a.length*k/steps,s.position_track_interpolate(u,at))
func _crouch(k): var d={}; leg(d,"_l",-k*1.05,k*1.7,-k*0.6,8); leg(d,"_r",-k*0.75,k*1.55,-k*0.75,-8); d["spine_01"]=V(k*0.35); d["spine_02"]=V(k*0.2); d["head"]=V(-k*0.3); arm(d,"_l",k*0.2,30,14); arm(d,"_r",k*0.2,30,14); d["pos"]=V(0,-0.0000620*k*k,0); return d
func _air(k): var d={}; leg(d,"_l",-46*k,60*k,14); leg(d,"_r",12*k,36*k,22); arm(d,"_l",-40*k,50,34*k); arm(d,"_r",24*k,50,34*k); d["spine_01"]=V(6); return d
func _fallmid(): var d={}; leg(d,"_l",-40,40,0,8); leg(d,"_r",-30,50,0,-8); arm(d,"_l",-70,30,40); arm(d,"_r",-60,30,46); d["spine_01"]=V(14); d["head"]=V(20); d["rot"]=V(-46); d["pos"]=V(0,-0.12,0.30); return d
func _lying(): var d={}; leg(d,"_l",-6,10,10,14,8); leg(d,"_r",-16,30,14,-10,-10); arm(d,"_l",-14,24,52); arm(d,"_r",-30,40,64); d["head"]=V(6,24); d["rot"]=V(-88); d["pos"]=V(0,0.12,0.85); return d
func _kneel(): var d={}; leg(d,"_l",-88,96,0,6); leg(d,"_r",6,92,30,-6); arm(d,"_l",-46,30,12); arm(d,"_r",-30,20,14); d["spine_01"]=V(26); d["spine_02"]=V(14); d["pos"]=V(0,-0.44,0.1); return d
func _steer(k): var d=sit({},62.0,-76.0); arm(d,"_l",-54-20*k,44+18*k,-2,-6.0-10*k,-14,8); arm(d,"_r",-54+20*k,44-18*k,-2,-6.0+10*k,-14,8); d["spine_01"]=V(-8,0,3*k); d["spine_02"]=V(-3); d["head"]=V(6,14*k); return d
const CAR_LOD=[0.0,0.021,0.046,0.105] # world size of one screen pixel at which each lighter level takes over
func cars(src:="res://assets/models/",dst:=OUT):
	var meta=JSON.parse_string(FileAccess.get_file_as_string(src+"vehicles.json")); var d=rd(src+"vehicles.bin"); var ms={}
	for k in ["car","glass"]:
		var m=ShaderMaterial.new(); m.shader=load("res://shaders/car.gdshader" if k=="car" else "res://shaders/car_glass.gdshader")
		for t in ["detail","ui","env"]: m.set_shader_parameter("t_"+t,load("res://assets/tex/car_%s.png"%t))
		if k=="glass": m.render_priority=1
		var e=ResourceSaver.save(m,dst+"mat_%s.tres"%k); assert(e==OK); m.take_over_path(dst+"mat_%s.tres"%k); ms[k]=m
	for n in meta:
		var c=ImporterMesh.new(); car_surface(c,d,n,"body",ms.car); car_surface(c,d,n,"glass",ms.glass); var w=ImporterMesh.new(); car_surface(w,d,n,"wheel",ms.car)
		for q in [[c,"car_"],[w,"wheel_"]]: var r=q[0].get_mesh(); var p=dst+q[1]+n+".res"; r.take_over_path(p); var e=ResourceSaver.save(r,p,ResourceSaver.FLAG_COMPRESS); assert(e==OK)
	var f=FileAccess.open(dst+"cars.json",FileAccess.WRITE); f.store_string(JSON.stringify(meta)); f.close(); print("vehicles ",meta.size())
func car_surface(im:ImporterMesh,d:Dictionary,n:String,k:String,m:Material): # four modelled levels of detail share one vertex buffer
	var a=[]; a.resize(Mesh.ARRAY_MAX); var p=PackedVector3Array(); var nn=PackedVector3Array(); var uv=PackedVector2Array(); var uv2=PackedVector2Array(); var c=PackedColorArray(); var first=PackedInt32Array(); var lods={}
	for q in 4:
		var s=d["%s:%s:%d"%[n,k,q]]; var o=p.size(); var ix=PackedInt32Array(s.i)
		if o>0: for i in ix.size(): ix[i]+=o
		p.append_array(s.p); nn.append_array(s.n); uv.append_array(s.uv); uv2.append_array(s.k); c.append_array(s.c)
		if q==0: first=ix
		else: lods[CAR_LOD[q]]=ix
	a[0]=p; a[1]=nn; a[Mesh.ARRAY_TEX_UV]=uv; a[Mesh.ARRAY_TEX_UV2]=uv2; a[Mesh.ARRAY_COLOR]=c; a[Mesh.ARRAY_INDEX]=first; im.add_surface(Mesh.PRIMITIVE_TRIANGLES,a,[],lods,m,k)

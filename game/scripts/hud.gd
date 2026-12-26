class_name Hud extends Control
# Everything on screen while playing: map dial, status, touch controls, subtitles, banners.
const INK=Color(0.035,0.060,0.078); const AMB=Color(1.0,0.690,0.235); const PAPER=Color(0.965,0.935,0.870); const RED=Color(0.930,0.330,0.300); const TEAL=Color(0.360,0.800,0.720); const MUTE=Color(0.70,0.76,0.77)
var ui; var g=null; var sa:=Rect2(); var btn:Array=[]; var fing:={}; var stick_c:=Vector2.ZERO; var stick_p:=Vector2.ZERO; var stick_on:=false; var tall:=false; var disp:Font; var txt:Font; var bold:Font; var mapr:ColorRect; var mm_c:=Vector2.ZERO; var mm_r:=84.0; var sub={}; var toasts:Array=[]; var big_={}; var hurt_f:=0.0; var white:=Color(0,0,0,0); var tip_={}; var cin:=0.0; var cin_on:=false; var radio_={}; var money_show:=0.0; var money_v:=0.0; var steer_mode:=0; var zoom:=0.0; var touch_seen:=false; var fade_a:=0.0; var pads:Pads; var psig:=""; var cover:ColorRect
func _ready():
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); mouse_filter=Control.MOUSE_FILTER_IGNORE; disp=ui.disp; txt=ui.txt; bold=ui.bold
	mapr=ColorRect.new(); mapr.mouse_filter=Control.MOUSE_FILTER_IGNORE; var m=ShaderMaterial.new(); m.shader=load("res://shaders/minimap.gdshader"); m.set_shader_parameter("map",load("res://assets/ui/map.png")); mapr.material=m; mapr.show_behind_parent=true; add_child(mapr); pads=Pads.new(); pads.h=self; pads.mouse_filter=Control.MOUSE_FILTER_IGNORE; add_child(pads); pads.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); cover=ColorRect.new(); cover.mouse_filter=Control.MOUSE_FILTER_IGNORE; cover.color=Color(INK,0); add_child(cover); cover.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); resized.connect(relayout,CONNECT_DEFERRED); Env.toast.connect(func(t,k): toasts.append({t=t,k=k,a=0.0}); if toasts.size()>4: toasts.pop_front())
	Env.money_changed.connect(func(_d): money_show=4.0)
func relayout():
	btn.clear(); fing.clear(); Inp.theld.clear(); Inp.tmove=Vector2.ZERO; stick_on=false; var s=size; tall=s.y>s.x; sa=ui.safe(); var k=float(Env.cfg.buttons); mm_r=84.0 if not tall else 88.0; mm_c=sa.position+Vector2(mm_r+16,mm_r+16); mapr.position=mm_c-Vector2(mm_r,mm_r); mapr.size=Vector2(mm_r,mm_r)*2.0
	var b=sa.end; var l=sa.position.x; var lift=0.0 if not tall else 70.0; b.y-=lift; stick_c=Vector2(l+128*k+10,b.y-128*k-6)
	var add=func(id,x,y,r,ic): btn.append({id=id,c=Vector2(b.x-x*k,b.y-y*k),r=r*k,ic=ic,on=false})
	if g==null: return
	if g.player.car:
		add.call("gas",82,120,62,"gas"); add.call("brake",212,84,50,"brake"); add.call("hand",202,204,38,"hand"); add.call("car",76,252,36,"door"); add.call("horn",176,300,32,"horn"); add.call("radio",82,338,32,"radio")
		btn.append({id="sl",c=Vector2(l+82*k,b.y-100*k),r=62*k,ic="left",on=false}); btn.append({id="sr",c=Vector2(l+222*k,b.y-100*k),r=62*k,ic="right",on=false})
	else:
		add.call("attack",86,96,58,"fist"); add.call("jump",212,72,42,"jump"); add.call("run",96,226,42,"run"); add.call("car",206,182,44,"car")
		if g.player.has_gun: add.call("gun",196,290,40,"bolt")
	btn.append({id="pause",c=Vector2(sa.end.x-34,sa.position.y+34),r=30.0,ic="pause",on=false}); btn.append({id="view",c=Vector2(sa.end.x-34,sa.position.y+102),r=26.0,ic="view",on=false}); btn.append({id="use",c=Vector2(0,0),r=0.0,ic="",on=false}); btn.append({id="mapbtn",c=mm_c,r=mm_r,ic="",on=false})
func playing()->bool: return g!=null and visible and not get_tree().paused and not ui.modal()
func _input(e):
	if not playing(): return
	if e is InputEventMouseMotion and e.button_mask&2: Inp.look+=e.relative
	if e is InputEventScreenTouch:
		touch_seen=true; var p=e.position
		if e.pressed: _down(e.index,p)
		else: _up(e.index)
	elif e is InputEventScreenDrag and fing.has(e.index):
		var f=fing[e.index]
		if f.t=="stick": stick_p=e.position; _stick()
		elif f.t=="look": Inp.look+=e.relative
		elif f.t in ["sl","sr"]: # slide between the two steering pads
			for b in btn:
				if b.id in ["sl","sr"] and b.id!=f.t and e.position.distance_to(b.c)<b.r*1.15:
					_btn(f.t,false); f.t=b.id; _btn(b.id,true); break
func _down(i:int,p:Vector2):
	if g.story.skip and g.player.locked: Inp.press("use"); fing[i]={t="use"}; return
	for b in btn:
		if b.r>0.0 and p.distance_to(b.c)<b.r*1.18 and not (b.id=="mapbtn" and g.player.locked):
			fing[i]={t=b.id}; _btn(b.id,true); return
	if use_rect().has_point(p) and (g.prompt.size() or g.story.skip): Inp.press("use"); fing[i]={t="use"}; return
	if g.story.skip and g.player.locked: Inp.press("use"); fing[i]={t="use"}; return
	if not g.player.car and p.x<size.x*0.45 and p.y>size.y*(0.35 if not tall else 0.55): fing[i]={t="stick"}; stick_on=true; stick_c=p.clamp(sa.position+Vector2(90,90),sa.end-Vector2(90,90)); stick_p=p; _stick()
	else: fing[i]={t="look"}
func _up(i:int):
	if not fing.has(i): return
	var t=fing[i].t; fing.erase(i)
	if t=="stick": stick_on=false; Inp.tmove=Vector2.ZERO; relayout_stick()
	elif t!="look": _btn(t,false)
func relayout_stick(): var k=float(Env.cfg.buttons); stick_c=Vector2(sa.position.x+128*k+10,sa.end.y-128*k-6-(70.0 if tall else 0.0))
func _btn(id:String,on:bool):
	for b in btn:
		if b.id==id:
			b.on=on
	match id:
		"pause": if on: ui.pause()
		"mapbtn": if on: ui.open_map()
		"radio": if on: g.audio.next_station()
		"sl","sr":
			var x=0.0
			for b in btn:
				if b.on and b.id=="sl":
					x-=1.0
			for b in btn:
				if b.on and b.id=="sr":
					x+=1.0
			Inp.tmove=Vector2(x,0)
		_:
			if on: Inp.press(id)
			else: Inp.release(id)
func _stick(): var v=(stick_p-stick_c)/(74.0*float(Env.cfg.buttons)); v=v.limit_length(1.0); Inp.tmove=Vector2(v.x,-v.y) if v.length()>0.12 else Vector2.ZERO
func use_rect()->Rect2: var w=330.0; var y=sa.end.y-(430.0 if tall else 0.0)-64.0; return Rect2(size.x*0.5-w*0.5,y-(0.0 if tall else 4.0),w,58)
# ---- messages
func subtitle(who:String,t:String,d:float,phone:=false): sub={} if t=="" else {w=who,t=t,d=d,a=0.0,p=phone}
func big(t:String,c:Color,s:=""): big_={t=t,c=c,s=s,a=0.0,d=3.0 if t.length()>3 else 0.8}
func tip(t:String): tip_={t=t,a=0.0,d=6.5}
func radio(n:String,s:String): radio_={n=n,s=s,a=0.0}
func flash(c:Color): white=c
func flash_hurt(d:float): hurt_f=clampf(hurt_f+0.25+d*2.0,0,0.9)
func cinema(on:bool): cin_on=on
func _process(dt):
	if g==null: return
	if Engine.get_process_frames()%30==0 and ui.safe()!=sa: relayout() # a half turn moves the punch hole without changing the size
	cin=move_toward(cin,1.0 if cin_on else 0.0,dt*3.0); hurt_f=maxf(0,hurt_f-dt*0.9); white.a=maxf(0,white.a-dt*1.6); money_show=maxf(0,money_show-dt); money_v=move_toward(money_v,float(Env.save.money),dt*maxf(60.0,absf(money_v-Env.save.money)*3.0))
	for q in [sub,big_,tip_,radio_]:
		if q.size():
			q.a+=dt
	if sub.size() and sub.a>sub.d+0.3: sub={}
	if big_.size() and big_.a>big_.d: big_={}
	if tip_.size() and tip_.a>tip_.d: tip_={}
	if radio_.size() and radio_.a>4.5: radio_={}
	for t in toasts.duplicate(): t.a+=dt; if t.a>4.2: toasts.erase(t)
	var P=g.player; zoom=lerpf(zoom,clampf((P.speed()-6.0)/26.0,0,1) if P.car else 0.0,1.0-exp(-1.5*dt)); var m=mapr.material; var pp=P.pos(); m.set_shader_parameter("at",Vector2((pp.x+1100.0)/2200.0,(pp.z+1000.0)/1760.0)); m.set_shader_parameter("rot",_rot()); m.set_shader_parameter("span",_span()); mapr.visible=cin<0.5; cover.color.a=fade_a; cover.visible=fade_a>0.004
	if Engine.get_process_frames()%2==0 or white.a>0.0: queue_redraw()
	var sg="%s%s%d%d%s%d%d"%[P.car!=null,P.locked or g.over or cin>0.5,int(P.charge*24),int(P.stamina*24),P.nearest_car()!=null if not P.car and Engine.get_process_frames()%8==0 else psig_car,int(stick_p.x) if stick_on else 0,int(stick_p.y) if stick_on else 0]
	if not P.car and Engine.get_process_frames()%8==0: psig_car=P.nearest_car()!=null
	for b in btn: sg+="1" if b.on else "0"
	if sg!=psig: psig=sg; pads.queue_redraw()
func _span()->float: return lerpf(105.0,210.0,zoom) # metres from centre to rim
func _rot()->float: return g.cam.yaw
func to_map(w:Vector3)->Vector2: # world position to dial position, camera direction up
	var pp=g.player.pos(); var d=Vector2(w.x-pp.x,w.z-pp.z)/_span()*mm_r; var a=_rot(); return Vector2(-d.x*cos(a)+d.y*sin(a),-d.x*sin(a)-d.y*cos(a))
# ---- drawing
func ts(f:Font,t:String,sz:int)->Vector2: return f.get_string_size(t,HORIZONTAL_ALIGNMENT_LEFT,-1,sz)
func text(f:Font,p:Vector2,t:String,sz:int,c:Color,al:=0,o:=true): # al 0 left 1 centre 2 right, p on the baseline
	var w=ts(f,t,sz).x; p.x-=w*0.5*al
	if o: draw_string_outline(f,p,t,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,maxi(3,sz/7),Color(INK,c.a*0.75))
	draw_string(f,p,t,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,c)
func arc(c:Vector2,r:float,a:float,b:float,w:float,col:Color): draw_arc(c,r,a,b,28,col,w,true)
func _draw():
	if g==null: return
	var P=g.player; var S=size; var k=1.0-cin; var W=g.world
	if hurt_f>0.01:
		for i in 6:
			var o=i*S.y*0.028; draw_rect(Rect2(Vector2(o,o)*0.5,S-Vector2(o,o)),Color(0.8,0.08,0.06,hurt_f*0.16*(1.0-i/6.0)),false,S.y*0.030)
	if cin>0.0: var h=S.y*0.105*cin; draw_rect(Rect2(0,0,S.x,h),Color(0,0,0,1)); draw_rect(Rect2(0,S.y-h,S.x,h),Color(0,0,0,1))
	if k>0.5: _dial(P); _status(P,W); _objective(P)
	if k>0.5 and not g.over: _use()
	_messages(P)
	if white.a>0.0: draw_rect(Rect2(Vector2.ZERO,S),white)
func _dial(P):
	var c=mm_c; var r=mm_r; arc(c,r+2,0,TAU,3.0,Color(INK,0.85))
	var pts=g.route
	if pts.size()>1:
		var prev=to_map(pts[0])
		for i in range(1,pts.size()):
			var q=to_map(pts[i]); var a=prev; var b=q; prev=q; var L=r-5.0
			if a.length()>L and b.length()>L: continue
			if a.length()>L or b.length()>L: # clip at the rim
				var ins=a if a.length()<=L else b; var out=b if a.length()<=L else a; var lo=0.0; var hi=1.0
				for j in 7:
					var m=(lo+hi)*0.5
					if ins.lerp(out,m).length()<L: lo=m
					else: hi=m
				a=ins; b=ins.lerp(out,lo)
			draw_line(c+a,c+b,AMB,4.5,true)
	for s in g.spots:
		if s.node.visible or g.story.active=="":
			_blip(s.pos,s.col,5.0,false)
	for u in g.heat.units:
		if is_instance_valid(u):
			_blip(u.global_position,Color(0.35,0.55,1.0) if fmod(Time.get_ticks_msec()*0.004,2.0)<1.0 else RED,5.0,false)
	for n in get_tree().get_nodes_in_group("npcs"):
		if n.hostile and n.state!="down":
			_blip(n.global_position,RED,4.5,false)
	var tp=g.story.target_pos(); if tp!=null: _blip(tp,AMB,8.0,true)
	if g.waypoint!=null: _blip(g.waypoint,TEAL,7.0,true)
	if is_instance_valid(g.mycar) and not P.car: _blip(g.mycar.global_position,PAPER,4.5,true)
	var a=angle_difference(P.yaw if not P.car else atan2(P.car.global_basis.z.x,P.car.global_basis.z.z),_rot()); var f=Vector2(0,-1).rotated(a); var s=f.orthogonal(); draw_colored_polygon(PackedVector2Array([c+f*12,c-f*8+s*8,c-f*4,c-f*8-s*8]),PAPER)
	# health on the left rim, stamina or vehicle condition on the right rim
	var hp=P.hp; var o=PI*0.5; arc(c,r+8,o+0.12,o+PI-0.12,7.0,Color(INK,0.7)); arc(c,r+8,o+0.12,o+0.12+(PI-0.24)*hp,5.0,TEAL if hp>0.35 else RED); var v=P.car.health if P.car else P.stamina; arc(c,r+8,-PI*0.5+0.12,PI*0.5-0.12,7.0,Color(INK,0.7)); arc(c,r+8,PI*0.5-0.12-(PI-0.24)*v,PI*0.5-0.12,5.0,(AMB if v>0.3 else RED) if P.car else MUTE); var n=Vector2(-sin(_rot()+PI),cos(_rot()+PI)); n=to_map(P.pos()+Vector3(0,0,-_span()))*0.93; text(bold,c+n+Vector2(0,5),"N",15,PAPER,1)
func _blip(w:Vector3,c:Color,r:float,rim:bool):
	var q=to_map(w); var L=mm_r-r-1
	if q.length()>L:
		if not rim: return
		q=q.normalized()*L
	draw_circle(mm_c+q,r+2,Color(INK,0.9),true,-1,true); draw_circle(mm_c+q,r,c,true,-1,true)
func _status(P,W):
	var x=sa.end.x-78.0; var y=sa.position.y+30; text(disp,Vector2(x,y+4),"₹"+commas(int(money_v)),36 if money_show>0 else 32,AMB if money_show>0 else PAPER,2); text(txt,Vector2(x,y+26),W.clock(),18,MUTE,2)
	var L=g.heat.level
	if L>0 or g.heat.calls.size():
		var bl=0.5+0.5*sin(Time.get_ticks_msec()*0.009)
		for i in 5:
			var q=Vector2(x-9-(4-i)*23.0,y+50); var on=i<L; var c=(Color(0.40,0.60,1.0).lerp(RED,bl) if i%2==0 else RED.lerp(Color(0.40,0.60,1.0),bl)) if g.heat.seen else PAPER.lerp(MUTE,bl); draw_colored_polygon(PackedVector2Array([q+Vector2(-9,-7),q+Vector2(9,-7),q+Vector2(6,8),q+Vector2(-6,8)]),Color(c,1.0) if on else Color(INK,0.55))
		var t="Someone is calling the police" if L==0 else ("" if g.heat.seen else "Searching for you  %d"%int(ceil(g.heat.search))); if t!="": text(txt,Vector2(x,y+78),t,17,PAPER,2)
	if g.heat.bust>0.02: var w=220.0; var q=Vector2(size.x*0.5-w*0.5,size.y*0.30); draw_rect(Rect2(q,Vector2(w,10)),Color(INK,0.7)); draw_rect(Rect2(q,Vector2(w*clampf(g.heat.bust,0,1),10)),RED); text(bold,Vector2(size.x*0.5,q.y-8),"Being detained. Move!",20,PAPER,1)
	if P.car:
		var c=P.car; var kmh=int(absf(c.fwd_speed)*3.6); var cx=size.x*0.5 if not tall else size.x*0.5; var by=sa.end.y-24.0-(0.0 if not tall else 0.0); if g.prompt.size() and not tall: by-=66.0
		text(disp,Vector2(cx,by),str(kmh),58,PAPER,1); text(txt,Vector2(cx+ts(disp,str(kmh),58).x*0.5+6,by),"km/h",17,MUTE)
func commas(n:int)->String:
	var s=str(absi(n)); var r=s.right(3); s=s.left(-3) if s.length()>3 else ""
	while s!="": r=s.right(2)+","+r; s=s.left(-2) if s.length()>2 else ""
	return ("-" if n<0 else "")+r
func _objective(P):
	var s=g.story; var x=mm_c.x+mm_r+26.0; var y=sa.position.y+34.0; var maxw=(size.x-x-250.0) if not tall else size.x-x-190.0
	if s.active!="" and s.objective!="":
		for l in wrapt(bold,s.objective,22,maxw): text(bold,Vector2(x,y),l,22,PAPER); y+=27
		var tp=s.target_pos(); var t=""; if tp!=null: t="%d m"%int(P.pos().distance_to(tp))
		if s.count_txt!="": t+=("   " if t!="" else "")+s.count_txt
		if t!="": text(txt,Vector2(x,y),t,19,AMB); y+=28
		if s.timer>0.0: var tt="%d:%02d"%[int(s.timer)/60,int(s.timer)%60]; text(disp,Vector2(x,y+12),tt,40,RED if s.timer<15.0 else PAPER); text(txt,Vector2(x+ts(disp,tt,40).x+8,y+10),s.timer_label.capitalize(),17,MUTE); y+=36
		if s.bar!=null: var v=float(s.bar.get.call()); var w=190.0; text(txt,Vector2(x,y+4),s.bar.label.capitalize(),17,MUTE); draw_rect(Rect2(x,y+10,w,8),Color(INK,0.7)); draw_rect(Rect2(x,y+10,w*v,8),(RED if s.bar.get("bad",false) else (TEAL if v>0.35 else RED)))
	elif s.active=="":
		var m=s.next_mission(); if m: text(txt,Vector2(x,y-4),"Next: "+m.title,20,PAPER); text(txt,Vector2(x,y+20),"%d m"%int(P.pos().distance_to(m.pos)),18,AMB)
func wrapt(f:Font,t:String,sz:int,w:float)->Array:
	var out=[]; var cur=""
	for q in t.split(" "):
		var n=q if cur=="" else cur+" "+q
		if ts(f,n,sz).x>w and cur!="": out.append(cur); cur=q
		else: cur=n
	if cur!="": out.append(cur)
	return out
func _use():
	if g.prompt.size(): var r=use_rect(); draw_rect(r,Color(INK,0.82)); draw_rect(Rect2(r.position,Vector2(6,r.size.y)),AMB); text(bold,Vector2(r.position.x+r.size.x*0.5+3,r.position.y+38),fit(bold,g.prompt.text,24,r.size.x-24),24,PAPER,1,false)
var psig_car:=false
class Pads extends Control:
	var h
	func _draw(): if h.g and h.cin<=0.5 and not h.g.over: controls(h.g.player)
	func arc(c:Vector2,r:float,a:float,b:float,w:float,col:Color): draw_arc(c,r,a,b,28,col,w,true)
	func controls(P):
		if P.locked: return
		for b in h.btn:
			if b.ic=="": continue
			var small=b.id in ["pause","view"]; draw_circle(b.c,b.r,Color(INK,0.30 if not b.on else 0.62),true,-1,true); draw_arc(b.c,b.r,0,TAU,40,Color(AMB if b.on else PAPER,0.95 if b.on else (0.42 if not small else 0.25)),2.2,true); var c=Color(AMB if b.on else PAPER,0.95); var dim=false
			if b.id=="car" and not P.car: dim=not h.psig_car
			if b.id=="gun": arc(b.c,b.r-5,-PI/2,-PI/2+TAU*P.charge,3.0,TEAL)
			if b.id=="run": arc(b.c,b.r-5,-PI/2,-PI/2+TAU*P.stamina,2.5,Color(MUTE,0.8))
			if dim: c.a=0.30
			glyph(b.ic,b.c,b.r*0.52,c)
		if not P.car: var R=74.0*float(Env.cfg.buttons); draw_circle(h.stick_c,R,Color(INK,0.24),true,-1,true); draw_arc(h.stick_c,R,0,TAU,48,Color(PAPER,0.35),2.0,true); var k=h.stick_c+(h.stick_p-h.stick_c).limit_length(R) if h.stick_on else h.stick_c; draw_circle(k,R*0.42,Color(PAPER,0.55 if h.stick_on else 0.30),true,-1,true)

	func glyph(n:String,c:Vector2,s:float,col:Color):
		var P=func(pts)->PackedVector2Array: return PackedVector2Array(pts.map(func(q): return c+Vector2(q[0],q[1])*s))
		var L=func(pts,w:=3.2): draw_polyline(P.call(pts),col,w,true)
		var F=func(pts): draw_colored_polygon(P.call(pts),col)
		match n:
			"left": F.call([[-0.8,0],[0.45,-0.75],[0.45,0.75]])
			"right": F.call([[0.8,0],[-0.45,-0.75],[-0.45,0.75]])
			"gas": F.call([[0,-0.95],[0.85,0.05],[0.3,0.05],[0.3,0.85],[-0.3,0.85],[-0.3,0.05],[-0.85,0.05]])
			"brake": F.call([[-0.75,-0.75],[0.75,-0.75],[0.75,0.75],[-0.75,0.75]])
			"hand": draw_arc(c,s*0.62,0,TAU,28,col,3.0,true); L.call([[0,-0.32],[0,0.10]],4.0); draw_circle(c+Vector2(0,s*0.30),2.6,col); draw_arc(c,s*0.98,-0.7,0.7,10,col,3.0,true); draw_arc(c,s*0.98,PI-0.7,PI+0.7,10,col,3.0,true)
			"door": L.call([[-0.75,0.85],[-0.75,-0.2],[-0.25,-0.85],[0.75,-0.85],[0.75,0.85],[-0.75,0.85]]); L.call([[-0.72,-0.12],[0.72,-0.12]]); L.call([[0.25,0.15],[0.55,0.15]],4.0)
			"horn": F.call([[-0.85,-0.25],[-0.35,-0.25],[0.25,-0.75],[0.25,0.75],[-0.35,0.25],[-0.85,0.25]]); draw_arc(c+Vector2(s*0.25,0),s*0.42,-0.9,0.9,10,col,3.0,true); draw_arc(c+Vector2(s*0.25,0),s*0.75,-0.8,0.8,12,col,3.0,true)
			"radio": F.call([[-0.45,0.55],[-0.05,0.35],[-0.05,0.75],[-0.45,0.95]]); L.call([[-0.05,0.6],[-0.05,-0.8],[0.7,-0.95],[0.7,0.35]]); F.call([[0.3,0.35],[0.7,0.15],[0.7,0.55],[0.3,0.75]])
			"fist":
				for i in 4: draw_circle(c+Vector2(-0.52+i*0.35,-0.42)*s,s*0.24,col,true,-1,true)
				F.call([[-0.76,-0.4],[0.74,-0.4],[0.74,0.35],[0.45,0.85],[-0.5,0.85],[-0.76,0.4]]); draw_line(c+Vector2(-0.76,0.05)*s,c+Vector2(0.25,0.05)*s,Color(INK,0.8),2.5,true)
			"jump": L.call([[-0.65,0.1],[0,-0.6],[0.65,0.1]],4.5); L.call([[-0.65,0.7],[0,0.0],[0.65,0.7]],4.5)
			"run": draw_circle(c+Vector2(0.3,-0.78)*s,s*0.2,col,true,-1,true); L.call([[-0.55,-0.25],[-0.1,-0.5],[0.2,-0.4],[0.0,0.15],[0.4,0.45],[0.25,0.95]],4.0); L.call([[0.0,0.15],[-0.3,0.55],[-0.85,0.5]],4.0); L.call([[0.2,-0.4],[0.4,-0.1],[0.8,-0.2]],4.0)
			"car": F.call([[-0.95,0.1],[-0.6,0.0],[-0.35,-0.5],[0.35,-0.5],[0.65,0.0],[0.95,0.15],[0.95,0.5],[-0.95,0.5]]); draw_circle(c+Vector2(-0.52,0.52)*s,s*0.24,INK,true,-1,true); draw_circle(c+Vector2(0.52,0.52)*s,s*0.24,INK,true,-1,true); draw_circle(c+Vector2(-0.52,0.52)*s,s*0.16,col,true,-1,true); draw_circle(c+Vector2(0.52,0.52)*s,s*0.16,col,true,-1,true)
			"bolt": F.call([[0.25,-0.98],[-0.6,0.15],[-0.05,0.15],[-0.25,0.98],[0.6,-0.2],[0.05,-0.2]])
			"pause": F.call([[-0.5,-0.7],[-0.15,-0.7],[-0.15,0.7],[-0.5,0.7]]); F.call([[0.15,-0.7],[0.5,-0.7],[0.5,0.7],[0.15,0.7]])
			"view": L.call([[-0.95,0],[-0.45,-0.5],[0.45,-0.5],[0.95,0],[0.45,0.5],[-0.45,0.5],[-0.95,0]],2.6); draw_circle(c,s*0.24,col,true,-1,true)

func fit(f:Font,t:String,sz:int,w:float)->String:
	while ts(f,t,sz).x>w and t.length()>4: t=t.left(-2)+"…"
	return t
func _messages(P):
	var S=size
	if sub.size():
		var a=clampf(sub.a*6.0,0,1)*clampf((sub.d+0.3-sub.a)*4.0,0,1); var mw=minf(S.x-60.0,760.0); var ls=wrapt(txt,sub.t,25,mw); var y=(S.y*0.895 if cin>0.5 else (sa.end.y-(118.0 if not tall else 520.0)))-(ls.size()-1)*31.0
		if cin<=0.5 and not tall and P.car: y-=24.0
		text(bold,Vector2(S.x*0.5,y-31),sub.w+("  (phone)" if sub.p else ""),21,Color(AMB,a),1)
		for l in ls: text(txt,Vector2(S.x*0.5,y),l,25,Color(PAPER,a),1); y+=31
	var ty=mm_c.y+mm_r+44.0
	for t in toasts: var a=clampf(t.a*5.0,0,1)*clampf((4.2-t.a)*3.0,0,1); var c={"money":AMB,"heat":RED,"good":TEAL}.get(t.k,PAPER); draw_rect(Rect2(sa.position.x+16,ty-19,4,24),Color(c,a)); text(bold,Vector2(sa.position.x+28,ty),t.t,20,Color(PAPER,a)); ty+=32
	if radio_.size() and cin<0.5: var a=clampf(radio_.a*4.0,0,1)*clampf((4.5-radio_.a)*2.0,0,1); text(disp,Vector2(S.x*0.5,sa.position.y+(46.0 if not tall else 250.0)),radio_.n,32,Color(PAPER,a),1); text(txt,Vector2(S.x*0.5,sa.position.y+(70.0 if not tall else 276.0)),radio_.s,18,Color(MUTE,a),1)
	if tip_.size():
		var a=clampf(tip_.a*4.0,0,1)*clampf((tip_.d-tip_.a)*2.0,0,1); var ls=wrapt(txt,tip_.t,21,minf(S.x-80.0,560.0)); var h=ls.size()*27+20; var w=0.0
		for l in ls: w=maxf(w,ts(txt,l,21).x)
		var y=S.y*(0.20 if not tall else 0.26); draw_rect(Rect2(S.x*0.5-w*0.5-20,y,w+40,h),Color(INK,0.80*a)); draw_rect(Rect2(S.x*0.5-w*0.5-20,y,w+40,3),Color(AMB,a)); y+=30
		for l in ls: text(txt,Vector2(S.x*0.5,y),l,21,Color(PAPER,a),1,false); y+=27
	if big_.size():
		var a=clampf(big_.a*5.0,0,1)*clampf((big_.d-big_.a)*3.0,0,1); var sz=int((96.0 if not tall else 78.0)*(1.0+0.18*exp(-big_.a*9.0)))
		while sz>24 and ts(disp,big_.t,sz).x>S.x-50.0: sz-=4
		text(disp,Vector2(S.x*0.5,S.y*0.40),big_.t,sz,Color(big_.c,a),1)
		if big_.s!="": text(bold,Vector2(S.x*0.5,S.y*0.40+36),big_.s,24,Color(PAPER,a),1)

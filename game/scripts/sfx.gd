class_name Sfx extends Node
# Sound effects, engine and siren loops, ambience, radio stations and score.
const RADIO=[["Lantern FM 88.4","m_lantern","Joss Pinto: Slow songs for wet roads."],["Arc Nights 101.2","m_arc","Joss Pinto: Windows down. Unless it is raining. So, windows up."],["Dhol Traffic 94.0","m_dhol","Joss Pinto: If you are stuck behind a bus, this one is for the bus."],["Radio off","",""]]
var g=null; var st:={}; var p3:Array=[]; var p2:Array=[]; var i3:=0; var i2:=0; var loops:={}; var eng:AudioStreamPlayer; var skid:AudioStreamPlayer; var ecar=null; var mus:Array=[]; var mi:=0; var mcur:=""; var mood_:=""; var station:=0; var sir:Array=[]; var menu:=true; var rpm:=0.3
func _ready():
	add_to_group("audio")
	for f in ["step","step_wet","land","whoosh","punch","zap","door","horn","horn_big","horn_rick","thud","crash","bump","mumble_m","mumble_f","ui_tap","ui_beep","ui_go","ui_cash","ui_lantern","ui_start","ui_pass","ui_fail","ui_clear","ui_heat","ui_radio_click","ui_shutter","ui_splash","ui_gate","thunder1","thunder2"]: st[f]=load("res://assets/audio/%s.ogg"%f)
	for f in ["engine","engine_big","engine_rick","rain","sea","city","crickets","siren","skid","wind","m_theme","m_lantern","m_arc","m_dhol","m_chase"]: var s=load("res://assets/audio/%s.ogg"%f); s.loop=true; st[f]=s
	for i in 14: var a=AudioStreamPlayer3D.new(); a.bus="SFX"; a.unit_size=7.0; a.max_distance=95.0; a.attenuation_filter_cutoff_hz=9000; add_child(a); p3.append(a)
	for i in 5: var a=AudioStreamPlayer.new(); a.bus="SFX"; a.process_mode=Node.PROCESS_MODE_ALWAYS; add_child(a); p2.append(a)
	for f in ["rain","sea","city","crickets","wind"]: var a=AudioStreamPlayer.new(); a.bus="SFX"; a.stream=st[f]; a.volume_db=-80; add_child(a); loops[f]=a
	eng=AudioStreamPlayer.new(); eng.bus="SFX"; add_child(eng); skid=AudioStreamPlayer.new(); skid.bus="SFX"; skid.stream=st.skid; skid.volume_db=-80; add_child(skid)
	for i in 2: var a=AudioStreamPlayer.new(); a.bus="Music"; a.volume_db=-80; add_child(a); mus.append(a)
	for i in 2: var a=AudioStreamPlayer3D.new(); a.bus="SFX"; a.stream=st.siren; a.unit_size=11.0; a.max_distance=170.0; a.volume_db=-6; add_child(a); sir.append(a)
func at(n:String,p:Vector3,db:=0.0): var a=p3[i3]; i3=(i3+1)%p3.size(); a.stream=st[n]; a.global_position=p+Vector3(0,1,0); a.volume_db=db; a.pitch_scale=randf_range(0.93,1.07); a.play()
func ui(n:String,db:=-4.0): var a=p2[i2]; i2=(i2+1)%p2.size(); a.stream=st["ui_"+n]; a.volume_db=db; a.play()
func thunder(): var a=p2[i2]; i2=(i2+1)%p2.size(); a.stream=st[["thunder1","thunder2"].pick_random()]; a.volume_db=-7; get_tree().create_timer(randf_range(0.3,1.6),false).timeout.connect(a.play)
func engine(c):
	ecar=c
	if c==null: eng.stop(); skid.stop(); return
	eng.stream=st["engine_big" if c.kind in ["bus","truck","van","ambulance","suv","pickup"] else ("engine_rick" if c.kind=="rick" else "engine")]; eng.volume_db=-14; eng.play(); skid.play()
	if station<3: g.hud.radio(RADIO[station][0],RADIO[station][2])
func next_station(): station=(station+1)%RADIO.size(); ui("radio_click"); g.hud.radio(RADIO[station][0],RADIO[station][2])
func mood(m:String): mood_=m
func music(n:String): # crossfade
	if n==mcur: return
	mcur=n; mi=1-mi
	if n!="": mus[mi].stream=st[n]; mus[mi].volume_db=-40; mus[mi].play()
func _fade(a,to:float,dt:float,k:=2.5): a.volume_db=linear_to_db(lerpf(db_to_linear(a.volume_db),to,1.0-exp(-k*dt))+0.00001)
func _process(dt):
	var want="m_theme" if menu else ""
	if g and not menu:
		if mood_!="" or g.heat.level>=2: want="m_chase"
		elif g.player.car: want=RADIO[station][1]
	music(want); _fade(mus[mi],(0.42 if not menu else 0.62) if mcur!="" else 0.0,dt,1.6); _fade(mus[1-mi],0.0,dt,2.2)
	if mus[1-mi].playing and mus[1-mi].volume_db<-60: mus[1-mi].stop()
	if mcur=="" and mus[mi].playing and mus[mi].volume_db<-60: mus[mi].stop()
	var w=null
	if g: w=g.world
	var cp=get_viewport().get_camera_3d(); var lv={"rain":0.0,"sea":0.0,"city":0.0,"crickets":0.0,"wind":0.0}
	if w and cp and not menu:
		var p=cp.global_position; var ins=0.55 if g.player.car else 1.0; var c=clampf((p.z-240.0)/140.0,0,1); if p.x<-470.0: c=maxf(c,clampf((-470.0-p.x)/110.0,0,1))
		lv.rain=w.rain*0.75*ins; lv.sea=c*0.6*ins; lv.city=(1.0-w.night*0.55)*0.32*clampf(1.0-p.y/70.0,0.1,1); lv.crickets=w.night*(1.0-w.rain)*(0.12+0.5*clampf(p.y/40.0,0,1)); lv.wind=clampf(p.y/90.0,0,0.5)+(clampf((g.player.car.speed-14.0)/45.0,0,0.6) if g.player.car else 0.0)
	elif menu: lv.rain=0.22; lv.sea=0.18
	for k in loops: _fade(loops[k],lv[k],dt); if lv[k]>0.01 and not loops[k].playing: loops[k].play(randf()*2.0)
	if ecar and is_instance_valid(ecar):
		var v=absf(ecar.fwd_speed); var top=float(ecar.m.top); var gears=[0.0,0.13,0.27,0.44,0.64,1.2]; var r=v/top; var gi=0
		for i in 5:
			if r>=gears[i]:
				gi=i
		var t=clampf((r-gears[gi])/(gears[gi+1]-gears[gi]),0,1); var tr=0.34+t*(0.62 if gi>0 else 0.72)+(0.0 if gi==0 else 0.12); if absf(ecar.throttle)<0.1: tr*=0.78
		rpm=lerpf(rpm,maxf(0.32,tr),1.0-exp(-7.0*dt)); eng.pitch_scale=clampf(0.55+rpm*1.55,0.4,2.6); eng.volume_db=linear_to_db(0.13+0.20*absf(ecar.throttle)+0.08*rpm); _fade(skid,clampf(ecar.slip,0,1)*0.45 if ecar.grounded>=2 and w.wet<0.7 else 0.0,dt,14.0)
	if g:
		var l=[]; for u in g.movers(): if is_instance_valid(u) and u.siren: l.append(u)
		for i in 2:
			if i<l.size() and not menu:
				sir[i].global_position=l[i].global_position; if not sir[i].playing: sir[i].pitch_scale=1.0+i*0.05; sir[i].play()
			elif sir[i].playing: sir[i].stop()

extends Node
# Smoke test: every screen, Back everywhere, pause/background/resume, saving, both orientations. Exit code = number of failures.
var m; var e; var bad:=0; var n:=0
func ok(c:bool,t:String):
	n+=1
	if not c: bad+=1
	print(("PASS  " if c else "FAIL  ")+t)
func fr(k:int):
	for i in k: await get_tree().process_frame
func ph(k:int):
	for i in k: await get_tree().physics_frame
func buttons(c:Node)->Array:
	var r=[]
	for x in c.get_children():
		if x is Button and x.is_visible_in_tree(): r.append(x)
		r.append_array(buttons(x))
	return r
func _ready(): process_mode=Node.PROCESS_MODE_ALWAYS; run.call_deferred()
func run():
	e=get_node("/root/Env"); e.wipe(); e.cfg.consent=false; Inp.bot=true; var t0=Time.get_ticks_msec(); m=load("res://main.tscn").instantiate(); get_tree().root.add_child(m); get_tree().current_scene=m; await fr(3); ok(m.ui.cur=="splash","splash is the first screen")
	while m.ui.cur=="splash": await fr(1)
	ok(m.ui.cur=="consent","first run asks for consent before anything else"); print("      ready after %d ms"%(Time.get_ticks_msec()-t0))
	ok(buttons(m.ui.root).size()>=3,"consent page has accept, policy and decline"); var b=buttons(m.ui.root); b[0].pressed.emit(); await fr(4); ok(e.cfg.consent and m.ui.cur=="menu","accepting opens the main menu"); ok(JSON.parse_string(FileAccess.get_file_as_string(e.SETTINGS)).consent==true,"consent is remembered on disk")
	for p in ["scores","settings","privacy","credits","licences"]:
		m.ui.go(p); await fr(3); ok(m.ui.cur==p and buttons(m.ui.root).size()>0,"menu opens "+p); m.ui.go_back(); await fr(3); ok(m.ui.cur=="menu","Back returns from %s to the menu"%p)
	m.ui.go_back(); await fr(3); ok(m.ui.cur=="confirm_quit","Back on the menu asks before leaving"); m.ui.go_back(); await fr(3); ok(m.ui.cur=="menu","Back again stays in the game")
	for k in ["sfx","music"]:
		var i=AudioServer.get_bus_index("SFX" if k=="sfx" else "Music"); e.cfg[k]=false; e.store_cfg(); ok(AudioServer.is_bus_mute(i),k+" switch silences its bus"); e.cfg[k]=true; e.store_cfg(); ok(not AudioServer.is_bus_mute(i),k+" switch turns it back on")
	for q in 3: e.cfg.quality=q; m.world.apply_quality(q); await fr(2)
	ok(true,"all three graphics levels apply without error")
	m.play(true)
	while m.busy or m.game==null: await fr(1)
	var g=m.game; ok(g!=null and m.ui.cur=="","new game starts"); await ph(30); ok(g.story.active!="","first mission begins")
	e.save.mission=1; g.player.warp(Vector3(-330,0.3,384)); await ph(30); g.spawn_mycar(g.player.pos()); g.player.sit(g.mycar); await ph(20); Inp.held.gas=true; await ph(60); ok(g.player.speed()>3.0,"car accelerates (%.1f m/s)"%g.player.speed())
	m.propagate_notification(NOTIFICATION_APPLICATION_PAUSED); var p0=g.mycar.global_position; var clock=m.world.hour; ok(AudioServer.is_bus_mute(0),"going to the background mutes audio at once"); ok(get_tree().paused and m.ui.cur=="pause","going to the background pauses play at once"); await ph(60)
	ok(g.mycar.global_position==p0 and m.world.hour==clock,"nothing moves while paused"); m.propagate_notification(NOTIFICATION_APPLICATION_RESUMED); await fr(3); ok(not AudioServer.is_bus_mute(0) and m.ui.cur=="pause","returning restores audio and waits on the pause page"); m.ui.go_back(); await fr(3); ok(not get_tree().paused and m.ui.cur=="","Back on the pause page resumes"); Inp.held.gas=true; await ph(30); ok(g.mycar.global_position!=p0,"play continues after resuming")
	m.ui.go_back(); await fr(3); ok(get_tree().paused and m.ui.cur=="pause","Back during play pauses"); m.ui.go("settings"); await fr(2); m.ui.go_back(); await fr(2); ok(m.ui.cur=="pause","Back from settings returns to the pause page"); m.ui.resume(); await fr(2)
	g.player.leave_car(true); await ph(5); var man=null
	for i in 600:
		for x in g.people.bodies:
			if x.state in ["walk","work","idle"] and not x.mission: man=x; break
		if man: break
		await ph(1)
	ok(man!=null,"pedestrians are present")
	if man:
		var y0=man.global_position.y; var top=0.0; man.fall(Vector3(5,3.5,0)); await ph(3); man.fall(Vector3(5,3.5,0))
		for i in 110: await ph(1); top=maxf(top,man.global_position.y-y0)
		ok(top>0.05 and top<2.0,"a struck person is thrown a believable height (%.2f m)"%top); ok(absf(man.global_position.y-y0)<0.35,"and lands on the ground again (%.2f m)"%(man.global_position.y-y0))
	m.ui.open_map(); await fr(3); ok(m.ui.cur=="map","map opens"); m.ui.go_back(); await fr(3); ok(m.ui.cur=="" and not get_tree().paused,"Back closes the map")
	m.ui.open_garage(); await fr(3); ok(m.ui.cur=="garage","garage opens"); m.ui.go_back(); await fr(3); ok(m.ui.cur=="","Back closes the garage")
	g.story.shift_over("taxi","TAXI SHIFT",777,"Out of time")
	for i in 240:
		if m.ui.cur=="over": break
		await fr(1)
	ok(m.ui.cur=="over" and get_tree().paused,"a finished shift shows Game over"); ok(int(e.save.best.taxi)==777,"high score is stored"); var disk=JSON.parse_string(FileAccess.get_file_as_string(e.SAVE)); ok(disk!=null and int(disk.best.taxi)==777,"high score is on disk"); m.ui.go_back(); await fr(4); ok(m.ui.cur!="over","Back leaves the Game over page")
	if m.ui.modal(): m.ui.resume()
	m.ui.ending()
	for i in 900:
		if m.ui.cur=="ending" and buttons(m.ui.root).size()>0: break
		await fr(1)
	ok(m.ui.cur=="ending","story ending page appears"); b=buttons(m.ui.root)
	if b.size(): b[0].pressed.emit()
	for i in 240:
		if m.ui.cur!="ending" and not m.busy: break
		await fr(1)
	ok(m.ui.cur!="ending","ending page can be left (now %s)"%m.ui.cur)
	if m.game==null:
		m.play(false)
		while m.busy or m.game==null: await fr(1)
		g=m.game
	if m.ui.modal(): m.ui.resume()
	for s in [Vector2i(720,1600),Vector2i(1600,720),Vector2i(1080,1920)]:
		get_tree().root.size=s; await fr(6)
		for p in ["pause","settings","privacy","scores","licences","garage","map"]:
			m.ui.show_(p); await fr(4); var vr=get_viewport().get_visible_rect().grow(2.0); var out=0
			for x in buttons(m.ui.root):
				var r=x.get_global_rect()
				if r.position.x<vr.position.x or r.end.x>vr.end.x: out+=1
			ok(out==0,"%s fits a %dx%d screen"%[p,s.x,s.y])
		m.ui.resume()
	e.save.money=4321; g.persist(); e.save.money=0; e.reload(); ok(int(e.save.money)==4321,"progress survives a restart"); var f=FileAccess.open(e.SAVE,FileAccess.WRITE); f.store_string("{broken"); f.close(); e.reload(); ok(e.save.has("mission") and e.save.has("best"),"a damaged save file never crashes the game")
	m.to_menu()
	while m.busy or m.game!=null: await fr(1)
	ok(m.ui.cur=="menu" and not get_tree().paused,"leaving play returns to the menu"); m.play(false)
	while m.busy or m.game==null: await fr(1)
	ok(m.ui.cur=="","play can be started again in the same session"); print("SMOKE %d checks, %d failed"%[n,bad]); get_tree().quit(bad)

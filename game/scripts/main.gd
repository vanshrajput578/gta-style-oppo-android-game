class_name Main extends Node3D
# App flow: splash, consent, menu over the live city, play, pause, background handling.
var world:World; var ui:UI; var audio:Sfx; var game:Game=null; var mcam:Camera3D; var mt:=0.0; var loaded:=false; var busy:=false; var perf_t:=0.0; var frames:=0; var scale_k:=1.0; var pend:=false
func _ready():
	process_mode=Node.PROCESS_MODE_ALWAYS; get_tree().set_auto_accept_quit(false); get_tree().set_quit_on_go_back(false); Env.apply_cfg(); audio=Sfx.new(); audio.process_mode=Node.PROCESS_MODE_PAUSABLE; add_child(audio); ui=UI.new(); ui.main=self; add_child(ui); ui.splash(); await get_tree().process_frame; await get_tree().process_frame
	world=World.new(); world.process_mode=Node.PROCESS_MODE_PAUSABLE; world.quality=int(Env.cfg.quality); add_child(world); mcam=Camera3D.new(); mcam.far=2200; mcam.near=0.3; mcam.fov=58; mcam.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF; add_child(mcam); var t0=Time.get_ticks_msec(); await world.load_city()
	for k in ["kabir","tara","joss","meher","nandini","dev","bruno","cop","docker","vendor_m","vendor_f","office_m","casual_f","jogger_f","casual_m","elder_f","goon"]: Person.scene(k); await get_tree().process_frame # load now, so nobody pops in with a stutter later
	Car.load_meta()
	for k in Car.META: Car.make(k).free(); await get_tree().process_frame
	mood(); mcam.current=true; loaded=true
	var left_=1500-(Time.get_ticks_msec()-t0)
	if left_>0: await get_tree().create_timer(left_/1000.0).timeout
	ui.show_("menu" if Env.cfg.consent else "consent")
func mood(): world.weather_locked=true; world.hour=18.35; world.time_scale=0.0; world.wet=0.8; world.set_weather(1); world.rain_target=0.0
func _process(dt):
	if world and not loaded: ui.progress(world.progress)
	if game==null and mcam and loaded:
		mt+=dt; var a=mt*0.018; var R=[Vector3(-330,0,120),Vector3(-250,0,330)]; var q=Vector3(-250+cos(a)*120.0,50.0+sin(a*1.7)*8.0,270+sin(a)*95.0); mcam.global_position=q; mcam.look_at(Vector3(-250+cos(a+2.2)*60.0,14.0,190+sin(a+2.2)*60.0)); mcam.h_offset=0.0
	_perf(dt)
func _perf(dt): # keeps the frame rate steady by trimming the 3D resolution, never the interface
	if game==null or get_tree().paused or not Env.cfg.autoq: return
	perf_t+=dt; frames+=1
	if perf_t<3.0: return
	var f=frames/perf_t; perf_t=0.0; frames=0; var goal=minf(float(Env.cfg.fps),60.0); var base=[0.6,0.78,1.0][world.quality]
	if f<goal*0.82 and scale_k>0.66: scale_k=maxf(0.66,scale_k-0.09)
	elif f<goal*0.5 and scale_k<=0.67 and world.quality>0: Env.cfg.quality=world.quality-1; world.apply_quality(int(Env.cfg.quality)); Env.store_cfg(); scale_k=0.85
	elif f>goal*0.97 and scale_k<1.0: scale_k=minf(1.0,scale_k+0.04)
	get_viewport().scaling_3d_scale=[0.6,0.78,1.0][world.quality]*scale_k if base>0 else 1.0
func play(fresh:bool):
	if busy or not loaded: return
	busy=true; pend=false; get_tree().paused=false; Inp.clear()
	if fresh: var keep=Env.save.best.duplicate(); var met=Env.save.score; Env.wipe(); Env.save.best=keep; Env.save.score=met; Env.store()
	ui.hud.fade_a=1.0; ui.close(); audio.menu=false; world.time_scale=60.0; world.weather_locked=false; world.wet=0.0; world.set_weather(0); game=Game.new(); game.process_mode=Node.PROCESS_MODE_PAUSABLE; add_child(game); audio.g=game; game.setup(world,audio,ui); ui.set_game(game); ui.hud.fade_a=1.0
	for i in 20: await get_tree().physics_frame
	game.ready_to_play(); await ui.fade(0.0,0.8); busy=false
	if fresh: game.story.start(0)
	if pend: pend=false; ui.pause()
func to_menu():
	if busy or game==null: return
	busy=true; get_tree().paused=false; game.story.fail("Left"); game.story.token+=1; Env.game.persist(); ui.close(); await ui.fade(1.0,0.3)
	for i in 3: await get_tree().physics_frame
	audio.engine(null); audio.g=null; audio.mood(""); audio.menu=true
	for s in audio.sir: s.stop()
	ui.set_game(null); var g=game; g.process_mode=Node.PROCESS_MODE_DISABLED; game=null; Env.game=null; g.queue_free(); await get_tree().process_frame; Engine.time_scale=1.0; mood(); mcam.current=true; get_tree().paused=false; ui.hud.fade_a=0.0; ui.show_("menu"); busy=false; pend=false
func quit():
	if game: game.persist()
	Env.store_cfg(); get_tree().quit()
func _notification(w):
	match w:
		NOTIFICATION_WM_CLOSE_REQUEST: quit()
		NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT: background()
		NOTIFICATION_APPLICATION_RESUMED: AudioServer.set_bus_mute(0,false)
		NOTIFICATION_APPLICATION_FOCUS_IN: AudioServer.set_bus_mute(0,false)
func background(): # phone call, home button, screen off: stop at once and save
	AudioServer.set_bus_mute(0,true)
	if game and busy: pend=true # left during the fade: pause as soon as play begins
	if game and not busy:
		game.persist()
		if not ui.modal(): ui.pause()
	Env.store_cfg()

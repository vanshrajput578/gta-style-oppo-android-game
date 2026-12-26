extends Node
# Drives the real app from a small command list, for screenshots and debugging. Commands are separated by ';'
var m; var ui
var root:Window
func _ready(): root=get_tree().root; process_mode=Node.PROCESS_MODE_ALWAYS; run.call_deferred()
func sec(t:float):
	for i in int(t*60): await get_tree().process_frame
func frames(n:int):
	for i in n: await get_tree().process_frame
func v(s): var a=s.split_floats(","); return Vector3(a[0],a[1],a[2])
func run():
	var env=root.get_node("Env"); Inp.bot=true; m=load("res://main.tscn").instantiate(); root.add_child(m); get_tree().current_scene=m; RenderingServer.render_loop_enabled=false # drawing is off except around screenshots; runs with --fixed-fps 60
	while m.ui==null or m.ui.cur in ["splash",""]: await get_tree().process_frame
	ui=m.ui; print(Time.get_ticks_msec()," ready ",ui.cur," ",Time.get_ticks_msec())
	Engine.print_error_messages=true
	for line in " ".join(OS.get_cmdline_user_args()).split(";"):
		var a=line.strip_edges().split(" "); var g=m.game; print(Time.get_ticks_msec()," > ",line.strip_edges())
		match a[0]:
			"shot": ui.hud.visible=g!=null; RenderingServer.render_loop_enabled=true; await frames(4); await RenderingServer.frame_post_draw; root.get_texture().get_image().save_png(a[1]); print("shot ",a[1]," draws ",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)," prims ",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)); RenderingServer.render_loop_enabled=false; ui.hud.visible=false
			"wait": await sec(float(a[1]))
			"step": for i in int(a[1]): await get_tree().physics_frame
			"show": ui.show_(a[1])
			"go": env.cfg.consent=true; ui.close(); m.play(a.size()>1 and a[1]=="new"); ui.hud.visible=false; while m.busy: await get_tree().process_frame
			"save": env.save[a[1]]=int(a[2])
			"cfg": env.cfg[a[1]]=int(a[2])
			"tp": g.player.warp(v(a[1]),float(a[2]) if a.size()>2 else 0.0)
			"cam": g.cam.yaw=float(a[1]); g.cam.pitch=float(a[2]); g.cam.idle=-99.0
			"hour": m.world.hour=float(a[1])
			"weather": m.world.weather_locked=true; m.world.set_weather(int(a[1])); m.world.wet=1.0 if int(a[1])>1 else 0.0
			"car": var c=Car.make(a[1]); g.add_child(c); c.place(g.player.pos()+g.player.fwd()*4+Vector3(0,0.2,0),g.player.fwd()); await frames(2); g.player.sit(c)
			"mine":
				if not is_instance_valid(g.mycar): g.spawn_mycar(g.player.pos())
				g.player.sit(g.mycar)
			"road": var n=g.roads.nearest(g.player.pos()); var q=g.roads.lane_at(n[0],0,0,n[1]); g.player.warp(q[0]+Vector3(0,0.2,0),atan2(q[1].x,q[1].y))
			"hold": Inp.held[a[1]]=true; if a.size()>2: await sec(float(a[2])); Inp.held.erase(a[1])
			"rel": Inp.held.erase(a[1])
			"tap": Inp.hit[a[1]]=true; await get_tree().physics_frame; await get_tree().physics_frame
			"move": Inp.move=Vector2(float(a[1]),float(a[2]))
			"mission": g.story.start(int(a[1]))
			"heat": g.heat.force(int(a[1]))
			"cardbg": var c=g.player.car; print("frz ",c.freeze," sleep ",c.sleeping," thr ",c.throttle," brk ",c.brake," gr ",c.grounded," comp ",c.comp," pos ",c.global_position," v ",c.linear_velocity," paused ",get_tree().paused," locked ",g.player.locked," held ",Inp.held," up ",c.global_basis.y," over ",g.over," mass ",c.mass," drv ",c.driver)
			"touch":
				var c=g.player.car; for i in c.get_child_count():
					var k=c.get_child(i); if not (k is CollisionShape3D): continue
					var q=PhysicsShapeQueryParameters3D.new(); q.shape=k.shape; q.transform=k.global_transform; q.margin=0.06; q.collision_mask=7; q.exclude=[c.get_rid()]
					for h in g.get_world_3d().direct_space_state.intersect_shape(q,8): print("  touch ",h.collider.name," shape ",h.shape," ",h.collider.get_class()," at ",h.collider.global_position," ",h.collider.kind if h.collider is Car else "")
			"near":
				for c in get_tree().get_nodes_in_group("cars"):
					if c.global_position.distance_to(g.player.pos())<float(a[1]): print("  car ",c.kind," d ",snappedf(c.global_position.distance_to(g.player.pos()),0.1)," local ",(g.player.car.global_transform.affine_inverse()*c.global_position).snappedf(0.1) if g.player.car else ""," frz ",c.freeze," parked ",c.parked," mission ",c.mission," mine ",c.has_meta("mine")," lane ",c.lane!=null)
			"sitm":
				for c in g.story.made:
					if is_instance_valid(c) and c is Car:
						g.player.sit(c); break
			"pause": ui.pause()
			"map": ui.open_map()
			"garage": ui.open_garage()
			"info": print("pos ",g.player.pos()," car ",g.player.car.kind if g.player.car else "-"," v ",g.player.speed()," bodies ",g.people.bodies.size()," cars ",g.traffic.cars.size()," parked ",g.traffic.parked.size()," obj ",g.story.objective," fps ",Engine.get_frames_per_second()," nodes ",Performance.get_monitor(Performance.OBJECT_NODE_COUNT)," phys ms ",snappedf(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)*1000,0.1)," proc ms ",snappedf(Performance.get_monitor(Performance.TIME_PROCESS)*1000,0.1))
	get_tree().quit()

extends SceneTree
# renders preview stills: shot.gd -- out.png hour weather x,y,z tx,ty,tz [fov]  (groups of 5-6 separated by ';')
func _initialize(): run.call_deferred()
func v(s): var a=s.split_floats(","); return Vector3(a[0],a[1],a[2])
func run():
	var w=World.new(); root.add_child(w); var c=Camera3D.new(); root.add_child(c); c.far=2500; c.near=0.15; c.current=true; RenderingServer.render_loop_enabled=false; await w.load_city(); RenderingServer.render_loop_enabled=true; var t0=Time.get_ticks_msec()
	for j in " ".join(OS.get_cmdline_user_args()).split(";"):
		var a=j.strip_edges().split(" "); w.hour=float(a[1]); w.weather_locked=true; w.wet=0.0; w.set_weather(int(a[2])); w.time_scale=0; c.look_at_from_position(v(a[3]),v(a[4])); c.fov=float(a[5]) if a.size()>5 else 62.0
		for i in 3: await process_frame
		await RenderingServer.frame_post_draw; root.get_texture().get_image().save_png(a[0]); print(a[0]," draws ",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)," prims ",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	print("ms ",Time.get_ticks_msec()-t0); quit()

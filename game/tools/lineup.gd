extends SceneTree
func _initialize(): run.call_deferred()
func run():
	RenderingServer.render_loop_enabled=false; var a=OS.get_cmdline_user_args(); var w=World.new(); root.add_child(w); var c=Camera3D.new(); root.add_child(c); c.current=true; c.far=2500; await w.load_city(); w.weather_locked=true; w.time_scale=0; w.hour=float(a[1]); w.set_weather(int(a[2])); var o=Vector3(-250,0.15,219); var i=0
	var names=["kabir","tara","joss","meher","nandini","dev","bruno","cop","docker","vendor_m","vendor_f","office_m","casual_f","jogger_f","casual_m","elder_f","goon"]; var an=a[4].split(",") if a.size()>4 else ["idle"]
	var tint=[[Color(0.30,0.33,0.20),Color(0.10,0.13,0.22)],[Color(0.15,0.35,0.42),Color(0.15,0.35,0.42)],[Color(0.55,0.35,0.2),Color(0.35,0.32,0.28)],[Color(0.80,0.50,0.08),Color(0.12,0.15,0.25)],[Color(0.62,0.5,0.28),Color(0.62,0.5,0.28)]]
	for n in names:
		var s=load("res://world/char_%s.scn"%n).instantiate(); root.add_child(s); var ap=AnimationPlayer.new(); s.add_child(ap); ap.add_animation_library("",load("res://world/anims.res")); ap.play(an[i%an.size()]); ap.advance(0.37); s.position=o+Vector3((i%9-4)*0.95,0,(1.7 if i<9 else 0.2)); var m=s.get_node("Skel/Mesh"); var t=tint[i%5]; if n in ["cop","nandini"]: t=tint[4]
		if n not in ["dev","office_m"]: m.set_instance_shader_parameter("c_top",t[0]); m.set_instance_shader_parameter("c_bot",t[1])
		i+=1
	var meta=JSON.parse_string(FileAccess.get_file_as_string("res://world/cars.json")); i=0; var pc=[Color(0.55,0.04,0.03),Color(0.05,0.10,0.22),Color(0.95,0.62,0.05),Color(0.9,0.9,0.88),Color(0.95,0.35,0.04),Color(0.06,0.16,0.12),Color(0.35,0.36,0.38),Color(0.05,0.30,0.16),Color(0.72,0.10,0.06),Color(0.8,0.8,0.78),Color(0.9,0.9,0.9),Color(0.10,0.22,0.45)]
	for n in meta:
		var v=MeshInstance3D.new(); v.mesh=load("res://world/car_%s.res"%n); root.add_child(v); v.position=Vector3(-262+i*2.9,0.0,226+(i%2)*0.0); v.rotation.y=-0.5; v.set_instance_shader_parameter("paint",pc[i]); v.set_instance_shader_parameter("lamps",Vector4(1.0 if w.is_dark() else 0.0,0,0,1)); v.layers=3
		for q in [[-1,0],[1,0],[-1,1],[1,1]]: var mw=MeshInstance3D.new(); mw.mesh=load("res://world/wheel_%s.res"%n); v.add_child(mw); mw.layers=3; mw.position=Vector3(q[0]*meta[n].wheels[q[1]][0],meta[n].r,meta[n].wheels[q[1]][1]); mw.rotation.y=PI if q[0]<0 else 0.0
		i+=1
	RenderingServer.render_loop_enabled=true
	for s in a[3].split("+"): var k=s.split(":"); var p=k[0].split_floats(","); var t=k[1].split_floats(","); c.look_at_from_position(Vector3(p[0],p[1],p[2]),Vector3(t[0],t[1],t[2])); c.fov=float(k[2]); for j in 3: await process_frame
	; await RenderingServer.frame_post_draw; root.get_texture().get_image().save_png(a[0]); quit()

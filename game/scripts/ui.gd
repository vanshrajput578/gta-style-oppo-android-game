class_name UI extends CanvasLayer
# Screens around the game: splash, consent, menu, pause, settings, scores, map, garage, results.
const INK=Hud.INK; const AMB=Hud.AMB; const PAPER=Hud.PAPER; const RED=Hud.RED; const TEAL=Hud.TEAL; const MUTE=Hud.MUTE
var main; var hud:Hud; var root:Control; var page_:Control; var stack:Array=[]; var theme:Theme; var disp:Font; var txt:Font; var bold:Font; var veil:ColorRect; var cur:=""; var focus_t:=0.0; var fade_tw:Tween; var bar_:Control; var map_view:Control; var on_back=null
func font(f:String,w:=0)->Font: 
	var b=load("res://assets/fonts/"+f)
	if w==0: return b
	var v=FontVariation.new(); v.base_font=b; v.variation_opentype={"wght":w}; return v
func safe()->Rect2: # visible area without cut-outs and rounded corners, in canvas units
	var s=get_viewport().get_visible_rect().size; var w=DisplayServer.window_get_size(); var a=DisplayServer.get_display_safe_area(); var r=Rect2(Vector2.ZERO,s)
	if OS.has_feature("mobile") and w.x>0 and a.size.x>0:
		var k=s.x/float(w.x); r=Rect2(Vector2(a.position)*k,Vector2(a.size)*k).intersection(r)
	return r.grow(-10.0 if minf(s.x,s.y)<1500 else -14.0)
func _init(): layer=10; process_mode=Node.PROCESS_MODE_ALWAYS
func _ready():
	disp=font("Teko.ttf",600); txt=font("Hind-Regular.ttf"); bold=font("Hind-SemiBold.ttf"); hud=Hud.new(); hud.ui=self; hud.process_mode=Node.PROCESS_MODE_PAUSABLE; hud.visible=false; add_child(hud); root=Control.new(); root.mouse_filter=Control.MOUSE_FILTER_IGNORE; add_child(root); root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); make_theme(); root.theme=theme; root.resized.connect(func(): if cur!="" and page_: rebuild.call_deferred())
	get_window().size_changed.connect(orient); orient()
func orient(): # portrait and landscape use their own design width so text stays readable
	var w=get_window().size; var t=Vector2i(720,1280) if w.y>w.x else Vector2i(1280,720)
	if get_window().content_scale_size!=t: get_window().content_scale_size=t
func tall()->bool: return root.size.y>root.size.x
func modal()->bool: return cur!=""
func box(c:Color,l:=0.0,p:=14.0,bc:=AMB)->StyleBoxFlat: var b=StyleBoxFlat.new(); b.bg_color=c; b.border_color=bc; b.border_width_left=int(l); b.content_margin_left=p+l; b.content_margin_right=p; b.content_margin_top=8; b.content_margin_bottom=8; return b
func make_theme():
	theme=Theme.new(); theme.default_font=txt; theme.default_font_size=22; var clear=Color(0,0,0,0)
	for q in [["normal",box(Color(INK,0.72),4,16,Color(PAPER,0.22))],["hover",box(Color(INK,0.85),4,16,AMB)],["pressed",box(Color(0.18,0.13,0.05,0.95),4,16,AMB)],["focus",box(Color(1,0.69,0.235,0.10),4,16,AMB)],["disabled",box(Color(INK,0.45),4,16,Color(PAPER,0.08))]]: theme.set_stylebox(q[0],"Button",q[1])
	theme.set_font("font","Button",disp); theme.set_font_size("font_size","Button",34); theme.set_color("font_color","Button",PAPER); theme.set_color("font_hover_color","Button",AMB); theme.set_color("font_pressed_color","Button",AMB); theme.set_color("font_focus_color","Button",PAPER); theme.set_color("font_disabled_color","Button",Color(PAPER,0.35)); theme.set_color("font_color","Label",PAPER); theme.set_stylebox("panel","ScrollContainer",StyleBoxEmpty.new()); theme.set_stylebox("focus","ScrollContainer",StyleBoxEmpty.new())
	var sl=StyleBoxFlat.new(); sl.bg_color=Color(PAPER,0.18); sl.content_margin_top=5; sl.content_margin_bottom=5; theme.set_stylebox("slider","HSlider",sl); var ar=StyleBoxFlat.new(); ar.bg_color=AMB; theme.set_stylebox("grabber_area","HSlider",ar); theme.set_stylebox("grabber_area_highlight","HSlider",ar); var g=GradientTexture2D.new(); var gr=Gradient.new(); gr.set_color(0,PAPER); gr.set_color(1,Color(PAPER,0)); gr.set_offset(0,0.86); gr.set_offset(1,0.92); g.gradient=gr; g.fill=GradientTexture2D.FILL_RADIAL; g.fill_from=Vector2(0.5,0.5); g.fill_to=Vector2(1.0,0.5); g.width=34; g.height=34; for k in ["grabber","grabber_highlight","grabber_disabled"]: theme.set_icon(k,"HSlider",g)
	var tr=StyleBoxFlat.new(); tr.bg_color=Color(PAPER,0.10); tr.content_margin_left=3; tr.content_margin_right=3; theme.set_stylebox("scroll","VScrollBar",tr); var gb=StyleBoxFlat.new(); gb.bg_color=Color(PAPER,0.35); for k in ["grabber","grabber_highlight","grabber_pressed"]: theme.set_stylebox(k,"VScrollBar",gb)
# ---- building blocks
func lab(t:String,sz:=22,c:=PAPER,f:Font=null,wrap_:=true)->Label:
	var l=Label.new(); l.text=t; l.add_theme_font_size_override("font_size",sz); l.add_theme_color_override("font_color",c)
	if f: l.add_theme_font_override("font",f)
	if f==disp: l.add_theme_constant_override("line_spacing",-10)
	if wrap_: l.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	return l
func btn(t:String,cb:Callable,sub:="",on:=true)->Button:
	var b=Button.new(); b.text=t; b.alignment=HORIZONTAL_ALIGNMENT_LEFT; b.custom_minimum_size=Vector2(0,60); b.disabled=not on; b.pressed.connect(func(): main.audio.ui("tap"); cb.call())
	if sub!="": var l=lab(sub,19,MUTE,null,false); l.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); l.offset_right=-18; l.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT; l.vertical_alignment=VERTICAL_ALIGNMENT_CENTER; l.mouse_filter=Control.MOUSE_FILTER_IGNORE; b.add_child(l)
	return b
func gap(h:float)->Control: var c=Control.new(); c.custom_minimum_size=Vector2(0,h); return c
func toggle(t:String,key:String,after=null)->Button:
	var b:Button; var st=func(): return "On" if Env.cfg[key] else "Off"
	b=btn(t,func(): pass,st.call()); b.pressed.connect(func(): Env.cfg[key]=not Env.cfg[key]; Env.store_cfg(); b.get_child(0).text=st.call(); b.get_child(0).add_theme_color_override("font_color",AMB if Env.cfg[key] else MUTE); if after: after.call()); b.get_child(0).add_theme_color_override("font_color",AMB if Env.cfg[key] else MUTE); b.set_meta("key",key); return b
func choice(t:String,key:String,opts:Array,names:Array,after=null)->Button:
	var b:Button
	var at=func()->int:
		for k in opts.size():
			if is_equal_approx(float(opts[k]),float(Env.cfg[key])): return k
		return 0
	b=btn(t,func(): pass,names[at.call()]); b.pressed.connect(func(): var i=(at.call()+1)%opts.size(); Env.cfg[key]=opts[i]; Env.store_cfg(); b.get_child(0).text=names[i]; if after: after.call()); return b
func slide(t:String,key:String,lo:float,hi:float)->Control:
	var h=HBoxContainer.new(); h.custom_minimum_size=Vector2(0,50); var l=lab(t,22,PAPER,null,false); l.custom_minimum_size=Vector2(190,0); h.add_child(l); var s=HSlider.new(); s.min_value=lo; s.max_value=hi; s.step=0.05; s.value=Env.cfg[key]; s.size_flags_horizontal=Control.SIZE_EXPAND_FILL; s.size_flags_vertical=Control.SIZE_SHRINK_CENTER; s.value_changed.connect(func(v): Env.cfg[key]=v; Env.apply_cfg()); s.drag_ended.connect(func(_c): Env.store_cfg()); h.add_child(s); return h
func close():
	cur=""; on_back=null
	if page_: page_.queue_free(); page_=null
func rebuild(): if cur!="" and has_method("p_"+cur): call("p_"+cur)
func show_(n:String): cur=n; call("p_"+n)
func page(o:={})->VBoxContainer: # side: panel on the left in landscape, bottom sheet in portrait
	if page_: page_.queue_free()
	var P=Control.new(); P.mouse_filter=Control.MOUSE_FILTER_STOP; root.add_child(P); P.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); page_=P; var s=root.size; var sr=safe(); var v=ColorRect.new(); v.mouse_filter=Control.MOUSE_FILTER_IGNORE; var m=ShaderMaterial.new(); m.shader=load("res://shaders/veil.gdshader"); m.set_shader_parameter("tall",1.0 if tall() else 0.0); m.set_shader_parameter("full",o.get("dark",0.0)); v.material=m; P.add_child(v); v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var w=o.get("w",0.44); var sc=ScrollContainer.new(); sc.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED; P.add_child(sc); var pad=26.0; var pw=(sr.size.x-pad*2) if tall() else maxf(460.0,sr.size.x*w)
	if tall(): sc.position=Vector2(sr.position.x+pad,sr.position.y+pad); sc.size=Vector2(pw,sr.size.y-pad*2)
	else: sc.position=Vector2(sr.position.x+pad+14,sr.position.y+14); sc.size=Vector2(pw,sr.size.y-28)
	var vb=VBoxContainer.new(); vb.size_flags_horizontal=Control.SIZE_EXPAND_FILL; vb.size_flags_vertical=Control.SIZE_EXPAND_FILL; vb.add_theme_constant_override("separation",9); vb.alignment=BoxContainer.ALIGNMENT_END if o.get("low",false) else (BoxContainer.ALIGNMENT_CENTER if o.get("mid",false) else BoxContainer.ALIGNMENT_BEGIN); sc.add_child(vb)
	if o.has("title"): vb.add_child(lab(o.title,58,PAPER,disp)); var r=ColorRect.new(); r.color=AMB; r.custom_minimum_size=Vector2(64,4); r.size_flags_horizontal=Control.SIZE_SHRINK_BEGIN; vb.add_child(r); vb.add_child(gap(8))
	P.modulate.a=0.0; var tw=P.create_tween(); tw.tween_property(P,"modulate:a",1.0,0.16); return vb
func title(vb,sz:=128): var t=TitleArt.new(); t.f=disp; t.sz=sz; t.custom_minimum_size=Vector2(0,sz*1.42); vb.add_child(t)
# ---- screens
func splash():
	cur="splash"; p_splash()
func p_splash():
	var vb=page({dark=1.0,mid=true,w=0.6}); title(vb,150); vb.add_child(gap(10)); bar_=ColorRect.new(); bar_.color=AMB; bar_.custom_minimum_size=Vector2(4,5); bar_.size_flags_horizontal=Control.SIZE_SHRINK_BEGIN; vb.add_child(bar_); vb.add_child(gap(4)); vb.add_child(lab("Varsha Bay. Six years later.",24,MUTE))
func progress(p:float): if cur=="splash" and is_instance_valid(bar_): bar_.custom_minimum_size.x=maxf(4.0,p*minf(root.size.x-120.0,520.0))
func consent(): show_("consent")
func p_consent():
	var vb=page({title="Before you play",dark=0.55,w=0.56}); vb.add_child(lab("Monsoon Mile works completely offline. It does not collect, store online or share any personal information. There is no account, no advertising and no purchase.",23)); vb.add_child(lab("Your progress and settings are saved only on this device. The game shows mild, bloodless action and is meant for players aged 12 and over.",23)); vb.add_child(gap(6)); vb.add_child(btn("Accept and play",func(): Env.cfg.consent=true; Env.store_cfg(); show_("menu"))); vb.add_child(btn("Read the privacy policy",func(): stack.append("consent"); show_("privacy"))); vb.add_child(btn("Decline and quit",func(): main.quit()))
	on_back=func(): main.quit()
func p_menu():
	stack.clear(); var vb=page({low=true,w=0.40}); title(vb,120 if not tall() else 150); vb.add_child(gap(14)); var has=Env.has_save() and (int(Env.save.mission)>0 or float(Env.save.stats.played)>20.0)
	if has: vb.add_child(btn("Continue",func(): main.play(false),"Story %d of 10"%int(Env.save.mission) if int(Env.save.mission)<10 else "Story complete"))
	vb.add_child(btn("New game" if has else "Play",_new.bind(has)))
	vb.add_child(btn("High scores",func(): go("scores"))); vb.add_child(btn("Settings",func(): go("settings"))); var h=HBoxContainer.new(); h.add_theme_constant_override("separation",9); for q in [["Privacy policy","privacy"],["Credits","credits"]]: var b=btn(q[0],go.bind(q[1])); b.size_flags_horizontal=Control.SIZE_EXPAND_FILL; b.add_theme_font_size_override("font_size",26); b.custom_minimum_size.y=50; h.add_child(b)
	vb.add_child(h); on_back=func(): show_("confirm_quit")
func _new(has:bool):
	if has: show_("confirm_new")
	else: main.play(true)
func go(n:String): stack.append(cur); show_(n)
func back():
	if stack.size(): show_(stack.pop_back())
	elif main.game: resume()
	else: show_("menu")
func p_confirm_new(): var vb=page({title="Start again?",mid=true}); vb.add_child(lab("Your current story progress, money and garage will be replaced. High scores are kept.",23)); vb.add_child(gap(6)); vb.add_child(btn("Start a new game",func(): main.play(true))); vb.add_child(btn("Keep my progress",func(): show_("menu"))); on_back=func(): show_("menu")
func p_confirm_quit(): var vb=page({title="Leave the city?",mid=true}); vb.add_child(btn("Stay",func(): show_("menu"))); vb.add_child(btn("Quit game",func(): main.quit())); on_back=func(): show_("menu")
func pause():
	if main.game==null or modal(): return
	Inp.clear(); get_tree().paused=true; stack.clear(); show_("pause")
func resume(): close(); stack.clear(); Inp.clear(); get_tree().paused=false; hud.relayout()
func p_pause():
	var vb=page({title="Paused",dark=0.35}); var s=main.game.story; vb.add_child(btn("Resume",resume)); vb.add_child(btn("City map",func(): go("map")))
	if s.active!="" and s.job=="": vb.add_child(btn("Give up mission",func(): resume(); s.fail("Mission abandoned"),s.active))
	elif s.active!="": vb.add_child(btn("End shift",func(): resume(); s.fail("Shift ended"),s.active.capitalize()))
	vb.add_child(btn("Settings",func(): go("settings"))); vb.add_child(btn("High scores",func(): go("scores"))); vb.add_child(btn("Save and quit to menu",func(): main.to_menu())); on_back=resume
func p_settings():
	var vb=page({title="Settings",dark=0.45,w=0.52}); vb.add_child(toggle("Sound effects","sfx")); vb.add_child(slide("Effects volume","sfx_vol",0,1)); vb.add_child(toggle("Music","music")); vb.add_child(slide("Music volume","mus_vol",0,1)); vb.add_child(gap(4))
	vb.add_child(choice("Graphics","quality",[0,1,2],["Smooth","Balanced","Beautiful"],func(): Env.cfg.autoq=false; main.world.apply_quality(int(Env.cfg.quality)))); vb.add_child(choice("Frame rate limit","fps",[30,60,90,120],["30","60","90","120"])); vb.add_child(slide("Look speed","sens",0.3,2.5)); vb.add_child(toggle("Invert vertical look","invert")); vb.add_child(choice("Button size","buttons",[0.85,1.0,1.15],["Small","Normal","Large"],func(): hud.relayout())); vb.add_child(toggle("Vibration","vibrate")); vb.add_child(gap(4)); vb.add_child(btn("Privacy policy",func(): go("privacy"))); vb.add_child(btn("Back",back)); on_back=back
func p_scores():
	var vb=page({title="High scores",dark=0.45,w=0.52}); for q in [["Marine Arc sprint","race"],["Taxi shift","taxi"],["Rescue shift","rescue"],["Courier run","courier"],["Bus shift","bus"]]: row(vb,q[0],hud.commas(int(Env.save.best[q[1]])) if int(Env.save.best[q[1]])>0 else "Not played yet")
	vb.add_child(gap(8)); row(vb,"Total score",hud.commas(int(Env.save.score))); row(vb,"Story missions","%d of 10"%mini(10,int(Env.save.mission))); row(vb,"Paper lanterns","%d of 20"%Env.save.lanterns.size()); row(vb,"Neighbours met",str(Env.save.met.size())); row(vb,"Police escapes",str(int(Env.save.heat_escaped))); row(vb,"Distance travelled","%.1f km"%(float(Env.save.stats.dist)/1000.0)); vb.add_child(gap(6)); vb.add_child(btn("Back",back)); on_back=back
func row(vb,a:String,b:String): var h=HBoxContainer.new(); var l=lab(a,23,PAPER,null,false); l.size_flags_horizontal=Control.SIZE_EXPAND_FILL; h.add_child(l); h.add_child(lab(b,30,AMB,disp,false)); vb.add_child(h)
func p_privacy():
	var vb=page({title="Privacy policy",dark=0.75,w=0.70}); for q in FileAccess.get_file_as_string("res://assets/ui/privacy.txt").strip_edges().split("\n\n"): vb.add_child(lab(q.trim_prefix("# "),27 if q.begins_with("# ") else 21,AMB if q.begins_with("# ") else PAPER,disp if q.begins_with("# ") else null))
	vb.add_child(gap(6)); vb.add_child(btn("Back",back)); on_back=back
func p_credits():
	var vb=page({title="Credits",dark=0.75,w=0.62}); for q in FileAccess.get_file_as_string("res://assets/ui/credits.txt").strip_edges().split("\n\n"): vb.add_child(lab(q.trim_prefix("# "),27 if q.begins_with("# ") else 20,AMB if q.begins_with("# ") else PAPER,disp if q.begins_with("# ") else null))
	vb.add_child(gap(6)); vb.add_child(btn("Open source licences",func(): go("licences"))); vb.add_child(btn("Back",back)); on_back=back
func p_licences(): # full texts, so the notices travel with the offline game
	var vb=page({title="Licences",dark=0.8,w=0.70}); vb.add_child(btn("Back",back)); vb.add_child(lab("Godot Engine",27,AMB,disp)); vb.add_child(lab(Engine.get_license_text(),17))
	for f in ["teko","hind"]: vb.add_child(lab(f.capitalize()+" font",27,AMB,disp)); vb.add_child(lab(FileAccess.get_file_as_string("res://assets/fonts/OFL-%s.txt"%f),17))
	vb.add_child(lab("Components inside the engine",27,AMB,disp))
	for c in Engine.get_copyright_info():
		var t:String=c.name
		for q in c.parts: t+="\n© "+", ".join(q.copyright)+"  ("+q.license+")"
		vb.add_child(lab(t,16))
	var L=Engine.get_license_info()
	for k in L: vb.add_child(lab(k,22,AMB,disp)); vb.add_child(lab(L[k],16))
	vb.add_child(btn("Back",back)); on_back=back
# ---- results
var res={}
func game_over(t:String,why:String,s:int,best_:int,rec:bool,again:Callable):
	if main.busy: return
	res={t=t,why=why,s=s,b=best_,rec=rec,again=again}; get_tree().paused=true; Inp.clear(); show_("over")
func p_over():
	var vb=page({title="Game over",dark=0.45,mid=true}); vb.add_child(lab(res.t.capitalize()+". "+res.why+".",23,MUTE)); vb.add_child(lab(hud.commas(res.s),110,AMB if res.rec else PAPER,disp,false)); vb.add_child(lab("New high score!" if res.rec else "High score  "+hud.commas(res.b),24,TEAL if res.rec else PAPER)); vb.add_child(gap(8)); vb.add_child(btn("Play again",func(): resume(); res.again.call())); vb.add_child(btn("Back to the city",resume)); vb.add_child(btn("High scores",func(): go("scores"))); on_back=resume
func mission_failed(t:String,why:String,again:Callable):
	if main.busy: return
	res={t=t,why=why,again=again}; get_tree().paused=true; Inp.clear(); main.audio.ui("fail"); show_("failed")
func p_failed(): var vb=page({title="Mission failed",dark=0.45,mid=true}); vb.add_child(lab(res.t,30,AMB,disp)); vb.add_child(lab(res.why+".",24)); vb.add_child(gap(8)); vb.add_child(btn("Try again",func(): resume(); res.again.call())); vb.add_child(btn("Back to the city",resume)); on_back=resume
func ending():
	await get_tree().create_timer(4.0,false).timeout
	if main.game: get_tree().paused=true; Inp.clear(); show_("ending")
func p_ending():
	var vb=page({title="The water went down",dark=0.55,w=0.6}); vb.add_child(lab("By morning Lantern Market had dried its shutters, argued about the price of mangoes, and opened on time.",24)); vb.add_child(lab("Meher printed the ledger page by page. Inspector Kulkarni framed the first one. Tara painted a new line on the garage wall, one hand above the flood mark, and wrote under it: Not again.",24)); vb.add_child(lab("Thank you for playing. The city stays open: shifts, races, lanterns and neighbours are still waiting.",24,MUTE)); vb.add_child(gap(8)); vb.add_child(btn("Back to Varsha Bay",resume)); vb.add_child(btn("Credits",func(): go("credits"))); on_back=resume
# ---- garage
func open_garage(): get_tree().paused=true; Inp.clear(); show_("garage")
const RIDES=[["hatch","Hatchback",0],["sedan","Sedan",2500],["pickup","Pickup",4000],["suv","SUV",6500],["coupe","Coupe",12000]]
func p_garage():
	var g=main.game; var vb=page({title="Rane Motors",dark=0.25,w=0.46}); var C=Env.save.car; var mine=is_instance_valid(g.mycar); vb.add_child(lab("You have ₹"+hud.commas(int(Env.save.money)),22,AMB)); var hp=g.mycar.health if mine else 0.0; var rc=int((1.0-hp)*600)
	vb.add_child(btn("Repair and bring my car",func(): buy(rc,func(): C.health=1.0; g.spawn_mycar(g.roadside("garage")); g.mycar.repair(); g.mycar.hold()),"₹%d"%rc if rc>0 else "Free"))
	var lose=g.heat.level>0
	var respray=func():
		var p=Car.PAINTS.pick_random(); C.paint=[p.r,p.g,p.b]
		if is_instance_valid(g.mycar): g.mycar.set_paint(p)
		if lose and not g.heat.seen: g.heat.clear()
	var take=func(k:String):
		if k not in Env.save.owned: Env.save.owned.append(k)
		C.kind=k; C.health=1.0; g.spawn_mycar(g.roadside("garage"))
	vb.add_child(btn("Respray",func(): buy(200,respray),"₹200"+("  hides you" if lose and not g.heat.seen else "")))
	for q in [["engine","Engine"],["brakes","Brakes"],["tyres","Tyres"]]:
		var lv=int(C[q[0]]); var cost=[800,1800,3500,0][lv]; vb.add_child(btn("%s  %d/3"%[q[1],lv],func(): buy(cost,func(): C[q[0]]=lv+1; if is_instance_valid(g.mycar): g.mycar.tune[q[0]]=lv+1),"₹%s"%hud.commas(cost) if lv<3 else "Fully upgraded",lv<3))
	vb.add_child(gap(4))
	for r in RIDES:
		var own=r[0] in Env.save.owned; var now=C.kind==r[0]; vb.add_child(btn(r[1],func(): buy(0 if own else r[2],take.bind(r[0])),"In use" if now else ("Owned" if own else "₹"+hud.commas(r[2])),not now))
	vb.add_child(btn("Leave",resume)); on_back=resume
func buy(cost:int,cb:Callable):
	if int(Env.save.money)<cost: main.audio.ui("fail",-12.0); Env.say("Not enough money"); return
	if main.game.player.car and main.game.player.car==main.game.mycar: main.game.player.leave_car(true)
	if cost>0: Env.pay(-cost)
	main.audio.ui("cash"); cb.call(); main.game.persist(); rebuild()
# ---- map
func open_map(): if main.game and not modal(): Inp.clear(); get_tree().paused=true; stack.clear(); show_("map")
func p_map():
	if page_: page_.queue_free()
	var m=MapView.new(); m.ui=self; root.add_child(m); m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); page_=m; on_back=back
# ---- hud passthrough
func set_game(g): hud.g=g; hud.visible=g!=null; if g: hud.money_v=Env.save.money; hud.relayout()
func fade(a:float,t:float):
	if fade_tw: fade_tw.kill()
	var me=create_tween(); fade_tw=me; me.tween_property(hud,"fade_a",a,t)
	while me==fade_tw and me.is_running(): await get_tree().process_frame # a replaced fade must still let its caller go on
func _notification(w):
	if w==NOTIFICATION_WM_GO_BACK_REQUEST: go_back()
func go_back():
	if cur=="splash": return
	if modal():
		if on_back: on_back.call()
	elif main.game: pause()
func _unhandled_key_input(e): if e.is_pressed() and not e.is_echo() and e.physical_keycode==KEY_ESCAPE: go_back()
func big(a,b,c:=""): hud.big(a,b,c)
func tip(a): hud.tip(a)
func subtitle(a,b,c,d:=false): hud.subtitle(a,b,c,d)
func radio(a,b): hud.radio(a,b)
func flash(c): hud.flash(c)
func flash_hurt(d): hud.flash_hurt(d)
func cinema(on): hud.cinema(on)
func relayout(): hud.relayout()
class TitleArt extends Control: # wordmark: two stacked words with a road line cut through the second
	var f:Font; var sz:=120
	func _draw():
		var a=f.get_ascent(sz); draw_string(f,Vector2(-2,a*0.80),"MONSOON",HORIZONTAL_ALIGNMENT_LEFT,-1,sz,Hud.PAPER); var y=a*0.80+sz*0.66; draw_string(f,Vector2(-2,y),"MILE",HORIZONTAL_ALIGNMENT_LEFT,-1,sz,Hud.AMB); var w=f.get_string_size("MILE",HORIZONTAL_ALIGNMENT_LEFT,-1,sz).x; var W=f.get_string_size("MONSOON",HORIZONTAL_ALIGNMENT_LEFT,-1,sz).x; var x=w+sz*0.10; var h=sz*0.045; var yy=y-sz*0.29
		while x<W-4: draw_rect(Rect2(x,yy,minf(sz*0.26,W-4-x),h),Hud.AMB); x+=sz*0.38

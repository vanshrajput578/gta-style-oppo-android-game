class_name MapView extends Control
# Full city map: drag to pan, pinch or wheel to zoom, tap to set a waypoint.
var ui; var tex:Texture2D; var c:=Vector2.ZERO; var z:=1.0; var fing:={}; var moved:=0.0; var pinch:=0.0; const N={"garage":"Rane Motors","hospital":"City Hospital","police":"Police","ledger":"The Bay Ledger","malhar":"Malhar Tower","busstation":"Bus Station","cafe":"Café","market":"Lantern Market","lighthouse":"Lighthouse","dock9":"Dock Nine","viewpoint":"Viewpoint","park":"Rani Park","tidegate_road":"Tide Gate","fuel_palm":"Palm Pump","fuel_mill":"Mill Road Pump","home":"Home"}
func _ready(): tex=load("res://assets/ui/map.png"); var p=ui.main.game.player.pos(); c=Vector2(p.x,p.z); z=1.25 if not ui.tall() else 1.05; mouse_filter=Control.MOUSE_FILTER_STOP
func scr(w:Vector2)->Vector2: return size*0.5+(w-c)*z
func close_rect()->Rect2: var s=ui.safe(); return Rect2(s.end.x-150,s.position.y+6,146,58)
func clear_rect()->Rect2: var r=close_rect(); return Rect2(r.position+Vector2(-220,0),Vector2(206,58))
func _gui_input(e):
	if e is InputEventMouseButton:
		if e.button_index==MOUSE_BUTTON_WHEEL_UP and e.pressed: zoom(1.12)
		elif e.button_index==MOUSE_BUTTON_WHEEL_DOWN and e.pressed: zoom(0.89)
		elif e.button_index==MOUSE_BUTTON_LEFT:
			if e.pressed: moved=0.0
			elif moved<14.0 and fing.size()<2: tap(e.position)
	elif e is InputEventMouseMotion and e.button_mask&1 and fing.size()<2: c-=e.relative/z; moved+=e.relative.length(); lim(); queue_redraw()
func _input(e):
	if e is InputEventScreenTouch:
		if e.pressed: fing[e.index]=e.position
		else: fing.erase(e.index)
		pinch=0.0
	elif e is InputEventScreenDrag:
		fing[e.index]=e.position
		if fing.size()==2:
			var k=fing.keys(); var d=fing[k[0]].distance_to(fing[k[1]])
			if pinch>0.0: zoom(d/pinch)
			pinch=d; moved=99.0
func zoom(k:float): z=clampf(z*k,0.45 if ui.tall() else 0.55,3.2); lim(); queue_redraw()
func lim(): c=c.clamp(Vector2(-1000,-900),Vector2(1000,660))
func tap(p:Vector2):
	ui.main.audio.ui("tap")
	if close_rect().has_point(p): ui.back(); return
	var g=ui.main.game
	if clear_rect().has_point(p) and g.waypoint!=null: g.waypoint=null; g.rt=0.0; queue_redraw(); return
	var w=c+(p-size*0.5)/z; var q=g.roads.nearest(Vector3(w.x,0,w.y)); var a=g.roads.at(q[0],q[1]); g.waypoint=Vector3(a[0].x,a[2],a[0].y); g.rt=0.0; g.route=g.roads.route(g.player.pos(),g.waypoint,false); queue_redraw()
func _draw():
	var g=ui.main.game
	if g==null: return
	draw_rect(Rect2(Vector2.ZERO,size),Color(0.043,0.10,0.145)); draw_texture_rect(tex,Rect2(scr(Vector2(-1100,-1000)),Vector2(2200,1760)*z),false); var H=Hud
	var r=PackedVector2Array(); for p in g.route: r.append(scr(Vector2(p.x,p.z)))
	if r.size()>1: draw_polyline(r,H.AMB,6.0,true)
	for k in N: var P=g.poi[k]; var p=scr(Vector2(P.x,P.z)); draw_circle(p,5.5,H.INK,true,-1,true); draw_circle(p,3.5,H.PAPER,true,-1,true); if z>0.8: label(p+Vector2(0,-11),N[k],17,H.PAPER)
	for s in g.spots: var p=scr(Vector2(s.pos.x,s.pos.z)); draw_circle(p,11.0,H.INK,true,-1,true); draw_circle(p,8.0,s.col,true,-1,true); if z>1.2: label(p+Vector2(0,27),s.title.capitalize(),16,s.col)
	var t=g.story.target_pos(); if t!=null: ring(scr(Vector2(t.x,t.z)),H.AMB)
	if g.waypoint!=null: ring(scr(Vector2(g.waypoint.x,g.waypoint.z)),H.TEAL)
	if is_instance_valid(g.mycar): draw_circle(scr(Vector2(g.mycar.global_position.x,g.mycar.global_position.z)),6.0,H.PAPER,true,-1,true)
	var p=scr(Vector2(g.player.pos().x,g.player.pos().z)); var f=g.player.fwd(); var d=Vector2(f.x,f.z).normalized(); var s=d.orthogonal(); draw_circle(p,17,Color(H.INK,0.6),true,-1,true); draw_colored_polygon(PackedVector2Array([p+d*14,p-d*10+s*9,p-d*5,p-d*10-s*9]),H.AMB)
	var sr=ui.safe(); draw_string(ui.disp,Vector2(sr.position.x+18,sr.position.y+52),"VARSHA BAY",HORIZONTAL_ALIGNMENT_LEFT,-1,54,H.PAPER); draw_string(ui.txt,Vector2(sr.position.x+18,sr.position.y+80),"Tap a road to set a waypoint",HORIZONTAL_ALIGNMENT_LEFT,-1,19,H.MUTE); but(close_rect(),"Close")
	if g.waypoint!=null: but(clear_rect(),"Clear waypoint")
func but(r:Rect2,t:String): draw_rect(r,Color(Hud.INK,0.88)); draw_rect(Rect2(r.position,Vector2(4,r.size.y)),Hud.AMB); draw_string(ui.disp,r.position+Vector2(0,40),t,HORIZONTAL_ALIGNMENT_CENTER,r.size.x,32,Hud.PAPER)
func ring(p:Vector2,c_:Color): draw_circle(p,15.0,Color(Hud.INK,0.7),true,-1,true); draw_arc(p,12.0,0,TAU,28,c_,4.0,true); draw_circle(p,5.0,c_,true,-1,true)
func label(p:Vector2,t:String,sz:int,c_:Color): var w=ui.txt.get_string_size(t,HORIZONTAL_ALIGNMENT_LEFT,-1,sz).x; draw_string_outline(ui.txt,p-Vector2(w*0.5,0),t,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,5,Color(Hud.INK,0.9)); draw_string(ui.txt,p-Vector2(w*0.5,0),t,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,c_)

class_name Inp extends RefCounted
# One place for all input: touch buttons, keyboard, gamepad and the automatic test driver write here.
static var move:=Vector2.ZERO; static var look:=Vector2.ZERO; static var held:={}; static var hit:={}; static var bot:=false
static var tmove:=Vector2.ZERO; static var theld:={}
const KEYS={"run":[KEY_SHIFT],"jump":[KEY_SPACE],"attack":[KEY_J],"gun":[KEY_K],"car":[KEY_F],"use":[KEY_E],"horn":[KEY_H],"radio":[KEY_R],"map":[KEY_M],"view":[KEY_V]}
const PAD={"run":JOY_BUTTON_LEFT_STICK,"jump":JOY_BUTTON_A,"attack":JOY_BUTTON_X,"gun":JOY_BUTTON_RIGHT_SHOULDER,"car":JOY_BUTTON_Y,"use":JOY_BUTTON_B,"horn":JOY_BUTTON_LEFT_STICK,"radio":JOY_BUTTON_DPAD_RIGHT,"map":JOY_BUTTON_BACK,"view":JOY_BUTTON_RIGHT_STICK}
static func press(a:String): hit[a]=true; theld[a]=true
static func release(a:String): theld.erase(a)
static func clear(): move=Vector2.ZERO; tmove=Vector2.ZERO; look=Vector2.ZERO; held.clear(); hit.clear(); theld.clear()
static func tap(a:String)->bool: return hit.get(a,false)
static func on(a:String)->bool: return held.get(a,false)
static func poll(in_car:bool): # once per physics step, before the game reads anything
	if bot: return
	var prev=held; held=theld.duplicate(); move=tmove
	var k=Vector2(int(Input.is_physical_key_pressed(KEY_D))-int(Input.is_physical_key_pressed(KEY_A)),int(Input.is_physical_key_pressed(KEY_W))-int(Input.is_physical_key_pressed(KEY_S)))
	var j=Vector2(Input.get_joy_axis(0,JOY_AXIS_LEFT_X),-Input.get_joy_axis(0,JOY_AXIS_LEFT_Y))
	if j.length()>0.18: k+=j
	if k!=Vector2.ZERO: move=k.limit_length(1.0)
	for a in KEYS:
		var on_=Input.is_joy_button_pressed(0,PAD[a])
		for c in KEYS[a]: on_=on_ or Input.is_physical_key_pressed(c)
		if on_:
			held[a]=true
			if not prev.has(a): hit[a]=true
	if in_car:
		if Input.is_physical_key_pressed(KEY_W) or Input.get_joy_axis(0,JOY_AXIS_TRIGGER_RIGHT)>0.2: held.gas=true
		if Input.is_physical_key_pressed(KEY_S) or Input.get_joy_axis(0,JOY_AXIS_TRIGGER_LEFT)>0.2: held.brake=true
		if Input.is_physical_key_pressed(KEY_SPACE) or Input.is_joy_button_pressed(0,JOY_BUTTON_A): held.hand=true
	var r=Vector2(Input.get_joy_axis(0,JOY_AXIS_RIGHT_X),Input.get_joy_axis(0,JOY_AXIS_RIGHT_Y))
	if r.length()>0.15: look+=r*9.0
static func done(): hit.clear()

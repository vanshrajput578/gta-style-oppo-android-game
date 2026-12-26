extends Node
# Settings, save game and small shared helpers. Everything stays on the device in user://.
signal toast(text:String,kind:String)
signal money_changed(delta:int)
const SAVE="user://save.json"; const SETTINGS="user://settings.json"; const VERSION="1.0.0"
var cfg={quality=1,sfx=true,music=true,sfx_vol=0.9,mus_vol=0.7,sens=1.0,invert=false,fps=60,consent=false,buttons=1.0,vibrate=true,autoq=true}
var save={}
var game=null # current Game node
func fresh()->Dictionary: return {mission=0,done=[],money=250,day=1,hour=17.2,heat_escaped=0,best={race=0,taxi=0,courier=0,rescue=0,bus=0,score=0},lanterns=[],car={kind="hatch",paint=[0.42,0.05,0.04],engine=0,brakes=0,tyres=0,health=1.0},owned=["hatch"],stats={dist=0.0,played=0.0,jobs=0,knocked=0,detained=0},met=[],rep=0,score=0}
func _ready():
	for b in ["SFX","Music"]:
		if AudioServer.get_bus_index(b)<0: AudioServer.add_bus(); AudioServer.set_bus_name(AudioServer.bus_count-1,b)
	process_mode=Node.PROCESS_MODE_ALWAYS; cfg.merge(read(SETTINGS),true); reload()
func reload(): save=fresh(); merge(save,read(SAVE))
func wipe(): save=fresh(); store()
func merge(a:Dictionary,b:Dictionary): # keep defaults for keys an older save lacks, ignore wrong types
	for k in b:
		if a.has(k) and a[k] is Dictionary and b[k] is Dictionary: merge(a[k],b[k])
		elif not a.has(k) or typeof(a[k])==typeof(b[k]) or (typeof(a[k]) in [TYPE_INT,TYPE_FLOAT] and typeof(b[k]) in [TYPE_INT,TYPE_FLOAT]): a[k]=int(b[k]) if a.has(k) and a[k] is int else b[k]
func read(p:String)->Dictionary:
	for q in [p,p+".bak"]:
		if FileAccess.file_exists(q):
			var j=JSON.new(); if j.parse(FileAccess.get_file_as_string(q))==OK and j.data is Dictionary: return j.data
	return {}
func write(p:String,d:Dictionary): # write to a temp file, then swap, so a killed app never leaves half a save
	var f=FileAccess.open(p+".tmp",FileAccess.WRITE); if not f: return
	f.store_string(JSON.stringify(d)); f.close(); if FileAccess.file_exists(p): DirAccess.rename_absolute(p,p+".bak")
	DirAccess.rename_absolute(p+".tmp",p)
func store_cfg(): write(SETTINGS,cfg); apply_cfg()
func store(): write(SAVE,save)
func has_save()->bool: return FileAccess.file_exists(SAVE)
func apply_cfg():
	Engine.max_fps=int(cfg.fps); AudioServer.set_bus_mute(AudioServer.get_bus_index("SFX"),not cfg.sfx); AudioServer.set_bus_mute(AudioServer.get_bus_index("Music"),not cfg.music); AudioServer.set_bus_volume_db(AudioServer.get_bus_index("SFX"),linear_to_db(maxf(cfg.sfx_vol,0.001))); AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Music"),linear_to_db(maxf(cfg.mus_vol,0.001)))
func pay(n:int,why:=""): save.money=maxi(0,save.money+n); money_changed.emit(n); if why!="": say(("+₹%d  "%n if n>=0 else "−₹%d  "%-n)+why,"money")
func say(t:String,kind:="info"): toast.emit(t,kind)
func buzz(ms:int): if cfg.vibrate and OS.has_feature("mobile"): Input.vibrate_handheld(ms)
func best(k:String,v:int)->bool:
	if v>int(save.best[k]): save.best[k]=v; return true
	return false

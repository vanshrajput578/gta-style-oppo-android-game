class_name People extends Node
# Every citizen has a name, a trade, a workplace, a home and a day plan. Bodies exist only near the player; the plan runs all the time.
var list:Array=[]; var bodies:Array=[]; var g; var tick:=0.0; var rng:=RandomNumberGenerator.new(); var extra_id:=0; var frozen:=false
const FM=["Arjun","Ravi","Imran","Joseph","Suresh","Devendra","Harpreet","Mohan","Farhan","Anil","Thomas","Vikram","Salim","Ganesh","Prakash","Ashok","Naveen","Yusuf","Balraj","Kiran","Manoj","Rustom","Tenzin","Sanjay","Peter","Hemant","Iqbal","Raghav","Dilip","Omkar"]
const FF=["Asha","Farida","Lakshmi","Maria","Sunita","Zoya","Kavita","Rekha","Priya","Shabana","Gita","Anjali","Noor","Teresa","Meena","Jaya","Ritu","Fatima","Sarita","Padma","Leela","Rosie","Usha","Divya","Nasreen","Pooja","Vimala","Tara B.","Hansa","Komal"]
const LN=["Pawar","Shaikh","Fernandes","Nair","Kaur","Desai","Bhosale","Khan","Pillai","Joshi","Mistry","Rao","Gomes","Sawant","Irani","Patil","Reddy","Bose","Tandel","Koli","Menon","Gill","Naik","Dias","Verma"]
const TOPS=[Color(0.55,0.14,0.12),Color(0.12,0.26,0.42),Color(0.82,0.62,0.18),Color(0.75,0.72,0.66),Color(0.18,0.38,0.30),Color(0.50,0.28,0.44),Color(0.80,0.42,0.22),Color(0.30,0.32,0.36),Color(0.60,0.68,0.72),Color(0.86,0.80,0.68),Color(0.42,0.10,0.24),Color(0.20,0.50,0.52)]
const BOTS=[Color(0.12,0.15,0.24),Color(0.20,0.18,0.16),Color(0.36,0.32,0.26),Color(0.10,0.10,0.12),Color(0.26,0.30,0.38),Color(0.45,0.40,0.32)]
# trade -> [archetypes, start hour, end hour, animation loop, item, spoken lines]
const JOBS={
"fruit seller":[["vendor_m","vendor_f"],6.5,21.5,["counter","counter","talk","idle"],"",["Alphonso, Kesar, Totapuri. Smell first, then argue about the price.","Rain is good for mangoes, bad for customers.","My stall was my mother's. Same planks, new nails."]],
"tea maker":[["vendor_m","casual_m"],5.5,23.5,["cook","cook","counter","talk"],"",["Cutting chai, extra ginger. Two minutes.","Half the city's secrets are told at this counter.","If the clock tower stops, people set their watch by my kettle."]],
"flower seller":[["vendor_f","elder_f"],5.0,20.5,["counter","counter","idle","listen"],"",["Marigold for the shop, jasmine for the hair.","Up at three for the flower train, every day for thirty years."]],
"mechanic":[["docker","casual_m"],8.0,20.0,["engine","wrench","hammer","engine"],"wrench",["Tara didi says measure twice, hit once.","That noise? That is a sixty rupee noise. Ignore it and it becomes six thousand."]],
"fuel attendant":[["casual_m","docker"],6.0,23.9,["idle","counter","guard","text"],"",["Check zero, please. Then I fill.","Buses at dawn, taxis at midnight. I know them all by engine sound."]],
"nurse":[["casual_f","vendor_f"],7.0,21.0,["text","talk","phone","idle"],"phone",["Night shift starts when the rain starts.","Drive slowly, please. I like quiet evenings."]],
"ambulance medic":[["casual_m","jogger_f"],0.0,23.99,["idle","text","tea","talk"],"cup",["You are Kabir, no? You used to drive number seven.","Four minutes to the harbour if nobody parks like a fool."]],
"constable":[["cop"],6.0,22.0,["guard","guard","idle","phone"],"",["Keep moving. No crowd here.","Inspector Kulkarni sees everything. Behave."]],
"traffic constable":[["cop"],7.0,21.0,["traffic","traffic","traffic","guard"],"",["Left side! LEFT side!","Twelve years on this crossing. The horns, I hear them in my sleep."]],
"dock loader":[["docker"],5.0,22.0,["walk_carry","carry"],"box",["Dock Nine pays double. Nobody says why.","Mind the forklifts. They do not mind you."]],
"crane fitter":[["docker"],7.0,19.0,["hammer","wrench","guard","hammer"],"hammer",["Salt eats everything here. Bolts first, then backs."]],
"street sweeper":[["vendor_m","elder_f","docker"],5.0,14.0,["sweep"],"broom",["Clean at six, dirty at seven. That is a city.","You would not believe what people drop."]],
"office clerk":[["office_m","casual_f"],9.0,18.5,["phone","text","talk","tea"],"phone",["Thirty floors and the lift is always at thirty.","The quarterly report is due. It was due last week."]],
"broker":[["office_m"],9.5,19.0,["phone","phone","idle"],"phone",["Buy land in Lantern Market? Everyone is asking today. Strange.","Can't talk. Actually, can talk. Do you own property?"]],
"security guard":[["goon","cop"],0.0,23.99,["guard","guard","idle"],"",["Visitors at the desk. You are not a visitor.","Nothing happens here. That is my job."]],
"jogger":[["jogger_f","casual_m"],5.5,9.5,["stretch","stretch","idle"],"",["Lighthouse and back. Try it.","Best air in the city, before the buses wake up."]],
"fisherman":[["vendor_m","docker"],4.5,19.0,["fish","fish","fish","idle"],"rod",["Tide is wrong. It has been wrong for a month.","The gate used to open every evening. Fish remember. People forget."]],
"sign painter":[["casual_m","vendor_m"],8.0,18.0,["paint","paint","idle"],"brush",["Computers print signs now. But a printed sign has no opinion.","Every shop board on this street, I painted. Look at the letter R."]],
"busker":[["casual_m","casual_f"],15.0,23.0,["busk","busk","busk","idle"],"guitar",["Requests are free. Applause is extra.","I play louder when it rains."]],
"gardener":[["vendor_m","elder_f"],6.0,17.0,["wrench","sweep","idle"],"broom",["That rain tree is older than the clock tower.","Walk on the path, not on my grass."]],
"reporter":[["casual_f","office_m"],8.5,21.0,["text","phone","talk"],"phone",["Off the record? Nothing is off the record in the rain.","Meher ma'am has a story. She has not slept."]],
"shopkeeper":[["vendor_m","vendor_f","casual_f"],9.0,21.5,["idle","sweep","talk","counter"],"",["Come in, come in. Looking is free.","First the notices, then the men with clipboards. We are not selling."]],
"courier":[["casual_m","jogger_f"],8.0,20.0,["text","carry"],"box",["Three parcels, one umbrella.","Address says 'near the big tree'. There are nine big trees."]],
"photographer":[["casual_f","casual_m"],7.0,19.0,["phone","idle","text"],"phone",["Wait for the light. It always comes back.","The arc after rain, all mirrors."]],
"yoga teacher":[["jogger_f","elder_f"],5.5,10.0,["stretch"],"",["Breathe out longer than you breathe in.","The sea does half the teaching."]],
"night watchman":[["cop","vendor_m"],19.0,6.0,["guard","tea"],"cup",["Every sound at night has a name. You learn them."]],
"bus conductor":[["vendor_m","casual_m"],5.0,23.0,["talk","text","guard"],"paper",["Tickets, tickets! Move inside, there is a whole bus behind you."]],
"boat builder":[["docker","vendor_m"],7.0,18.0,["hammer","paint","hammer"],"hammer",["A boat is a promise with ribs."]],
"newspaper seller":[["vendor_m","elder_f"],5.0,13.0,["wave","counter","idle"],"paper",["Ledger! Fresh Ledger! Read what they hide!"]]}
func rnd(a:Array): return a[rng.randi()%a.size()]
func identity(job:String)->Dictionary:
	var J=JOBS[job]; var arch=rnd(J[0])
	var fem=arch.ends_with("_f"); var d={arch=arch,job=job,name=rnd(FF if fem else FM)+" "+rnd(LN),lines=J[5],anims=J[3],item=J[4],h0=J[1],h1=J[2],brave=rng.randf()<0.22,key=list.size()+extra_id}
	if arch not in ["cop","goon","docker","office_m"]: d.top=rnd(TOPS); d.bot=rnd(BOTS)
	elif arch=="docker": d.top=rnd([Color(0.95,0.48,0.08),Color(0.12,0.35,0.55),Color(0.80,0.68,0.10)]); d.bot=rnd(BOTS)
	elif arch=="office_m": d.top=rnd([Color(1,1,1),Color(0.8,0.85,1.0),Color(1.0,0.9,0.8)]); d.bot=d.top
	elif arch=="goon": d.top=Color(0.14,0.16,0.20); d.bot=Color(0.10,0.10,0.12)
	return d
func put(job:String,pos:Vector3,yaw:=-99.0,opt:={}):
	var d=identity(job); d.pos=pos; d.yaw=yaw if yaw>-50 else rng.randf()*TAU; d.opt=opt; d.home=g.roads.foot.get_point_position(g.roads.foot.get_closest_point(pos+Vector3(rng.randf_range(-130,130),0,rng.randf_range(-130,130)))); d.body=null; d.phase=""; d.at=pos; d.walk_t=0.0; list.append(d); return d
func setup(game):
	g=game; rng.seed=77; var c=g.world.city; var P=c.poi; var st=[]; var v=func(k): return Vector3(P[k].x,0.15,P[k].z)
	for k in ["stall0","stall1","stall2"]:
		for q in c.inst[k]: st.append([k,q])
	for s in st.slice(0,26): var q=s[1]; var b=Basis(Vector3.UP,q[3]); put({"stall0":"fruit seller","stall1":"tea maker","stall2":"flower seller"}[s[0]],Vector3(q[0],0.15,q[2])+b*Vector3(0,0,-0.75),q[3])
	var off=func(k,x,z): var a=P[k].yaw; var r=Vector3(cos(a),0,-sin(a)); var f=Vector3(sin(a),0,cos(a)); return Vector3(P[k].dx,0.15,P[k].dz)+r*x-f*z # x along the front, z into the plot
	for i in 2: put("mechanic",off.call("garage",-7.0+i*13,18.6+i),PI*0.5+i)
	for k in ["fuel_mill","fuel_palm"]:
		for i in 2: put("fuel attendant",off.call(k,-3.0+i*6.6,8.2),P[k].yaw)
	for i in 3: put("nurse",off.call("hospital",-9.0+i*8,5.0),P.hospital.yaw+i-1)
	for i in 2: put("ambulance medic",off.call("hospital",3.0+i*2,3.0),P.hospital.yaw+1.5-i*3)
	for i in 3: put("constable",off.call("police",-8.0+i*8,5.5),P.police.yaw)
	for i in 4: put("office clerk",off.call("malhar",-14.0+i*8,1.2),rng.randf()*6)
	for i in 3: put("security guard",off.call("malhar",-6.0+i*6,2.2),P.malhar.yaw)
	for i in 3: put("reporter",off.call("ledger",-7.0+i*6,0.1),P.ledger.yaw+i-1)
	for i in 3: put("bus conductor",off.call("busstation",-18.0+i*16,7.0),P.busstation.yaw)
	for i in 8: var a=Vector3(610+rng.randf()*20,0.02,20+i*22); put("dock loader",a,0,{beat=a+Vector3(18,0,rng.randf_range(-6,6)),bspd=0.07})
	for i in 4: put("crane fitter",Vector3(770,0.02,45+i*38),rng.randf()*6)
	for i in 3: put("security guard",Vector3(566+i*4,0.02,75+i*30),PI*1.5)
	for i in 2: put("boat builder",Vector3(690+i*26,0.02,318),0)
	var e=g.roads.edges
	for i in 9: var j=(i*11+3)%60; var q=g.roads.lane_at(j,0,0,e[j].len*0.4); var o=Vector3(q[0].x,0.13,q[0].z)+Vector3(q[1].y,0,-q[1].x)*(e[j].hw-g.roads.lane_off(j,0)+2.2); put("street sweeper",o,0,{beat=o+Vector3(q[1].x,0,q[1].y)*14.0,bspd=0.03})
	for i in 7: var a=_arc(0.08+i*0.12,15.0); put("jogger",a[0],a[1],{run=true})
	for i in 7: var a=_arc(0.12+i*0.105,23.6); put("fisherman",a[0],a[1])
	for i in 3: var a=_arc(0.3+i*0.15,16.0); put("photographer",a[0],a[1])
	for i in 2: var a=_arc(0.22+i*0.3,12.5); put("yoga teacher",a[0],a[1])
	put("busker",v.call("clocktower")+Vector3(3,0,8.5),0.2); put("busker",_arc(0.5,9.0)[0],_arc(0.5,9.0)[1]+PI)
	for i in 3: put("gardener",v.call("park")+Vector3(-14+i*9,0,4+i*3),i)
	for i in 5: put("newspaper seller" if i<3 else "courier",g.roads.foot.get_point_position((i*37+5)%200)+Vector3(0.8,0,0.8),i)
	for i in 6: var j=(i*13+7)%60; var q=g.roads.lane_at(j,1,0,e[j].len*0.62); var o=Vector3(q[0].x,0.13,q[0].z)+Vector3(q[1].y,0,-q[1].x)*(e[j].hw-g.roads.lane_off(j,0)+3.0); put("sign painter" if i%3==0 else "shopkeeper",o,atan2(q[1].y,-q[1].x)+(PI if i%3 else 0.0))
	for i in 4: var j=[20,31,44,52][i]; var n=g.roads.nodes[j]; put("traffic constable",Vector3(n.x,0.02,n.y),i)
	put("tea maker",off.call("cafe",3,0.6),P.cafe.yaw); put("night watchman",Vector3(604,0.02,98),PI*1.5); put("broker",off.call("malhar",10,0.8),1)
	for d in list: d.phase="work" if working(d) else "home"; d.at=d.pos if d.phase=="work" else d.home
func _arc(t:float,inset:float)->Array: # point on the promenade, facing the sea
	var l=[]
	for i in g.roads.edges.size():
		if g.roads.edges[i].cls=="arc" and g.roads.edges[i].len>30: l.append(i)
	var i=l[int(t*l.size())%l.size()]; var e=g.roads.edges[i]; var q=g.roads.at(i,e.len*fmod(t*l.size(),1.0)); var o=Vector2(-q[1].y,q[1].x)
	if o.dot(q[0]-Vector2(0,60))<0: o=-o
	var p=q[0]+o*(e.hw+inset); return [Vector3(p.x,0.14,p.y),atan2(o.x,o.y)]
func working(d)->bool: var h=g.world.hour; return h>=d.h0 and h<d.h1 if d.h0<d.h1 else (h>=d.h0 or h<d.h1)
func work_of(d)->Dictionary: var w={pos=d.pos,yaw=d.yaw,anims=d.anims,item=d.item,each=5.0+(d.key%5)}; w.merge(d.opt); return w
func spawn(d,pos:Vector3)->Npc:
	var n=Npc.make(d); g.add_child(n); n.global_position=pos; n.reset_physics_interpolation(); d.body=n; bodies.append(n); d.resume=resume.bind(d); return n
func resume(d):
	if is_instance_valid(d.get("body")): place(d,d.body)
func place(d,n): # carry on with whatever the timetable says
	if d.get("errand"): n.go(d.errand,d.get("pace",1.35),d.get("done")); return
	if d.phase=="work":
		if n.dist(d.pos)<1.0 or not d.has("home"): 
			n.do_work(work_of(d))
			if not d.opt.has("beat"): n.global_position=d.pos; n.yaw=d.yaw
		else: n.go(d.pos,1.5,func(): n.do_work(work_of(d)))
	else: n.go(d.home,1.4,func(): drop(n))
func drop(n):
	bodies.erase(n)
	if n.info.get("body")==n: n.info.body=null
	if is_instance_valid(n): n.queue_free()
func _physics_process(dt):
	if not g or frozen: return
	tick-=dt
	if tick>0: return
	tick=0.35; var pp=g.player.pos(); var lim=[62.0,72.0,82.0][Env.cfg.quality]; var made=0
	for d in list:
		var ph="work" if working(d) else "home"
		if ph!=d.phase:
			d.phase=ph
			if is_instance_valid(d.body) and d.body.state in ["work","idle","walk"]: place(d,d.body)
		var b=d.body if is_instance_valid(d.body) else null
		if b==null:
			if ph=="work": d.at=d.pos
			else: continue
			var ds=pp.distance_to(d.at)
			if ds<lim and made<2 and (ds>24.0 or not g.cam.sees(d.at+Vector3(0,1,0)) or g.booting): made+=1; place(d,spawn(d,d.at))
		elif pp.distance_to(b.global_position)>lim+16.0 and not b.mission: drop(b)
	# passers-by, each on an errand that fits a trade
	var amb=bodies.filter(func(b): return b.info.has("errand")); var want=[7,12,20][Env.cfg.quality]; var h=g.world.hour
	if h<5.5 or h>23.0: want=int(want*0.35)
	if g.world.rain>0.5: want=int(want*0.7)
	for b in amb:
		if pp.distance_to(b.global_position)>lim+6 and b.state!="down": drop(b)
	amb=amb.filter(func(b): return is_instance_valid(b) and bodies.has(b))
	if amb.size()<want and made==0:
		var room=2 if amb.size()<want/2 else 1
		for k in 8:
			var q=g.roads.side_point(pp+Vector3(rng.randf_range(-1,1),0,rng.randf_range(-1,1)).normalized()*rng.randf_range(26,lim-4.0)); var ds=pp.distance_to(q)
			if ds>20 and ds<lim and (g.booting or ds>40 or not g.cam.sees(q+Vector3(0,1,0))):
				passer(q); room-=1
				if room<=0: break
func passer(q:Vector3)->Npc:
	extra_id+=1; var d=identity(rnd(JOBS.keys().filter(func(k): return k not in ["constable","traffic constable","security guard","dock loader"]))); d.item=d.item if d.job in ["courier","office clerk","newspaper seller"] else ""; d.phase="work"; d.pos=q; d.errand=g.roads.foot.get_point_position(g.roads.foot.get_closest_point(q+Vector3(rng.randf_range(-1,1),0,rng.randf_range(-1,1)).normalized()*rng.randf_range(70,160))); d.pace=rng.randf_range(1.15,1.6) if d.job!="jogger" else 4.2; d.opt={}; var n=spawn(d,q); n.p.hand(d.item if d.item in ["box","paper"] else "")
	d.done=func(): d.errand=g.roads.foot.get_point_position(g.roads.foot.get_closest_point(n.global_position+Vector3(rng.randf_range(-90,90),0,rng.randf_range(-90,90)))); n.do_work({anims=d.anims,item=d.item,each=5.0}); n.get_tree().create_timer(rng.randf_range(8,20),false).timeout.connect(n.move_on)
	place(d,n); return n
func near(p:Vector3,r:float,f=null)->Npc:
	var best=null; var bd=r
	for b in g.get_tree().get_nodes_in_group("npcs"):
		var ds=b.global_position.distance_to(p)
		if ds<bd and (f==null or f.call(b)): bd=ds; best=b
	return best
func panic(p:Vector3,r:float,hard:=false):
	for b in bodies:
		if b.global_position.distance_to(p)<r: b.scare(p,hard)
func special(arch:String,name_:String,pos:Vector3,yaw:=0.0,st:="idle")->Npc: # story characters
	var n=Npc.make({arch=arch,name=name_,job="",lines=[]}); n.mission=true; n.state=st; g.add_child(n); n.global_position=pos; n.yaw=yaw; n.reset_physics_interpolation(); return n

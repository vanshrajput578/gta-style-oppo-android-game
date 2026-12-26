class_name Roads extends RefCounted
# Road graph for traffic and routes, pavement graph for people. Traffic keeps left.
var nodes:Array=[]; var edges:Array=[]; var inc:Array=[]; var sig={}; var foot:=AStar3D.new(); var flinks={}; var corner_edges={}
func left(h:Vector2)->Vector2: return Vector2(h.y,-h.x)
func setup(city:Dictionary):
	for n in city.nodes: nodes.append(Vector2(n[0],n[1])); inc.append([])
	for i in city.edges.size():
		var e=city.edges[i]; var p=PackedVector2Array(); var y=PackedFloat32Array(); var c=PackedFloat32Array(); var l=0.0
		for q in e.pts:
			var v=Vector2(q[0],q[1]); if p.size(): l+=p[-1].distance_to(v)
			p.append(v); c.append(l); y.append(q[2] if q.size()>2 else 0.0)
		edges.append({a=int(e.a),b=int(e.b),p=p,y=y,c=c,len=l,hw=float(e.hw),lanes=int(e.lanes),cls=e.cls,name=e.name,ta=0.0,tb=0.0}); inc[int(e.a)].append(i); inc[int(e.b)].append(i)
	for i in edges.size():
		var e=edges[i]
		for q in [["a","ta"],["b","tb"]]:
			var m=0.0
			for j in inc[e[q[0]]]:
				if j!=i:
					m=maxf(m,edges[j].hw)
			e[q[1]]=minf((m+5.5) if inc[e[q[0]]].size()>2 else (2.0 if m>0 else 9.0),e.len*0.42)
	for s in city.signals: sig[Vector2i(int(s[0]),int(s[1]))]=true
	build_foot()
func at(i:int,s:float)->Array: # position, heading, height at distance s along the edge
	var e=edges[i]; s=clampf(s,0,e.len); var k=1
	while k<e.c.size()-1 and e.c[k]<s: k+=1
	var t=inverse_lerp(e.c[k-1],e.c[k],s) if e.c[k]>e.c[k-1] else 0.0; return [e.p[k-1].lerp(e.p[k],t),(e.p[k]-e.p[k-1]).normalized(),lerpf(e.y[k-1],e.y[k],t)]
func lane_off(i:int,lane:int)->float: var e=edges[i]; return (5.1 if lane==0 else 1.9) if e.lanes==2 else (2.0 if e.cls!="dock" else 2.6)
func lane_at(i:int,dir:int,lane:int,s:float,extra:=0.0)->Array: # s measured in travel direction; returns Vector3 position, Vector2 heading
	var e=edges[i]; var q=at(i,s if dir==0 else e.len-s); var h:Vector2=q[1] if dir==0 else -q[1]; var p:Vector2=q[0]+left(h)*(lane_off(i,lane)+extra); return [Vector3(p.x,q[2],p.y),h]
func ends(i:int,dir:int)->Array: var e=edges[i]; return [e.ta,e.len-e.tb] if dir==0 else [e.tb,e.len-e.ta]
func nxt(i:int,dir:int)->int: return edges[i].b if dir==0 else edges[i].a
func exits(i:int,dir:int,amb:=true)->Array: # [edge,dir,turn] continuing after this edge
	var n=nxt(i,dir); var r=[]; var h:Vector2=lane_at(i,dir,0,ends(i,dir)[1])[1]
	for j in inc[n]:
		if j==i: continue
		if amb and edges[j].cls=="ghat" and edges[j].name=="Lighthouse Road": continue
		for d in 2:
			if (edges[j].a if d==0 else edges[j].b)==n:
				var g:Vector2=lane_at(j,d,0,ends(j,d)[0])[1]; r.append([j,d,h.angle_to(g)])
	return r
func nearest(p:Vector3)->Array: # [edge, s from a, distance from centre line]
	var q=Vector2(p.x,p.z); var best=[0,0.0,1e9]
	for i in edges.size():
		var e=edges[i]
		for k in range(1,e.p.size()):
			var c=Geometry2D.get_closest_point_to_segment(q,e.p[k-1],e.p[k]); var d=c.distance_to(q); if d<best[2]: best=[i,e.c[k-1]+e.p[k-1].distance_to(c),d]
	return best
func nearest_lane(p:Vector3,h:Vector2)->Array: # [edge,dir,lane,s]
	var n=nearest(p); var d=0 if at(n[0],n[1])[1].dot(h)>=0 else 1; return [n[0],d,0,n[1] if d==0 else edges[n[0]].len-n[1]]
func route(a:Vector3,b:Vector3,lane:=true,head:=Vector3.ZERO)->PackedVector3Array: # driving line between two places; head = current heading, so nobody is told to turn round on the spot
	var A=nearest(a); var B=nearest(b); var ea=edges[A[0]]; var eb=edges[B[0]]; var out=PackedVector3Array()
	if A[0]==B[0]: return _run(A[0],A[1],B[1],lane)
	var dist={}; var prev={}; var open=[]
	var ah:Vector2=at(A[0],A[1])[1]; var side=ah.dot(Vector2(head.x,head.z))
	for q in [[ea.a,A[1]+(260.0 if side>0.3 else 0.0)],[ea.b,ea.len-A[1]+(260.0 if side<-0.3 else 0.0)]]: dist[q[0]]=q[1]; prev[q[0]]=[-1,A[0]]; open.append(q[0])
	var goal={eb.a:B[1],eb.b:eb.len-B[1]}; var best=1e9; var bn=-1; var shut={}
	while open.size():
		var u=open[0]
		for v in open:
			if dist[v]<dist[u]:
				u=v
		open.erase(u); if shut.has(u): continue
		shut[u]=true; if dist[u]>=best: break
		if goal.has(u) and dist[u]+goal[u]<best: best=dist[u]+goal[u]; bn=u
		for j in inc[u]:
			var e=edges[j]; var v=e.b if e.a==u else e.a; var nd=dist[u]+e.len
			if not dist.has(v) or nd<dist[v]: dist[v]=nd; prev[v]=[u,j]; open.append(v)
	if bn<0: return PackedVector3Array([b])
	var chain=[]; var n=bn
	while prev[n][0]!=-1: chain.push_front([prev[n][1],prev[n][0],n]); n=prev[n][0]
	out.append_array(_run(A[0],A[1],0.0 if ea.a==n else ea.len,lane))
	for c in chain: var e=edges[c[0]]; out.append_array(_run(c[0],0.0,e.len,lane) if e.a==c[1] else _run(c[0],e.len,0.0,lane))
	out.append_array(_run(B[0],0.0 if eb.a==bn else eb.len,B[1],lane)); return out
func _run(i:int,s0:float,s1:float,lane:bool)->PackedVector3Array:
	var r=PackedVector3Array(); var d=0 if s1>=s0 else 1; var e=edges[i]; var lo=e.ta*0.8; var hi=e.len-e.tb*0.8; var a=clampf(s0,lo,hi) if s0<=0.01 or s0>=e.len-0.01 else s0; var b=clampf(s1,lo,hi) if s1<=0.01 or s1>=e.len-0.01 else s1; var n=maxi(1,int(absf(b-a)/9.0))
	for k in n+1: var s=lerpf(a,b,float(k)/n); var q=lane_at(i,d,1,s if d==0 else e.len-s) if lane else [Vector3(at(i,s)[0].x,at(i,s)[2],at(i,s)[0].y)]; r.append(q[0])
	return r
# ---------------- pavements
func build_foot():
	var corners={} # node -> sorted incident edges; corner k lies between edge k and k+1
	for n in nodes.size():
		var l=[]
		for i in inc[n]:
			var e=edges[i]; if e.cls=="ghat": continue
			var d:Vector2=(at(i,8.0)[0]-nodes[n]) if e.a==n else (at(i,e.len-8.0)[0]-nodes[n]); l.append([d.angle(),i,d.normalized()])
		l.sort_custom(func(a,b): return a[0]<b[0]); var ids=[]
		for k in l.size():
			var A=l[k]; var B=l[(k+1)%l.size()]; var oa=edges[A[1]].hw+2.0; var ob=edges[B[1]].hw+2.0; var na=Vector2(-A[2].y,A[2].x); var nb=Vector2(B[2].y,-B[2].x); var p0=nodes[n]+na*oa; var q0=nodes[n]+nb*ob; var c
			if l.size()==1: c=nodes[n]+na*oa
			else:
				var x=Geometry2D.line_intersects_line(p0,A[2],q0,B[2]); c=x if x!=null and x.distance_to(nodes[n])<26.0 else (p0+q0)*0.5
			var id=foot.get_available_point_id(); foot.add_point(id,Vector3(c.x,0.13,c.y)); ids.append(id)
		corners[n]=[l,ids]
		if l.size()>1:
			for k in l.size():
				link(ids[(k-1+l.size())%l.size()],ids[k],l[k][1],true) # cross the road
	for i in edges.size():
		var e=edges[i]; if e.cls=="ghat": continue
		var ka=corners[e.a]; var kb=corners[e.b]; var ia=-1; var ib=-1
		for k in ka[0].size():
			if ka[0][k][1]==i:
				ia=k
		for k in kb[0].size():
			if kb[0][k][1]==i:
				ib=k
		var na=ka[0].size(); var nb=kb[0].size(); link(ka[1][ia],kb[1][(ib-1+nb)%nb],i,false,1.0); link(ka[1][(ia-1+na)%na],kb[1][ib],i,false,-1.0)
func link(a:int,b:int,e:int,cross:bool,side:=0.0): if a!=b: foot.connect_points(a,b); flinks[Vector2i(a,b)]=[e,cross,side,true]; flinks[Vector2i(b,a)]=[e,cross,side,false]
func expand(a:int,b:int)->Array: # way points between two corners along the kerb line; cross flag as second value
	var l=flinks.get(Vector2i(a,b)); var pb=foot.get_point_position(b); if l==null or l[1]: return [[pb,l!=null and l[1],l[0] if l else -1]]
	var e=edges[l[0]]; var r=[]; var n=int(e.len/14.0)
	for k in range(1,n):
		var s=e.len*k/n; if s<e.ta or s>e.len-e.tb: continue
		var q=at(l[0],s if l[3] else e.len-s); var h:Vector2=q[1]; var o=Vector2(-h.y,h.x)*l[2]*(e.hw+2.0); r.append([Vector3(q[0].x+o.x,0.13,q[0].y+o.y),false,l[0]])
	r.append([pb,false,l[0]]); return r
func walk(a:Vector3,b:Vector3)->Array: # list of [position, crossing?, edge]
	var ia=foot.get_closest_point(a); var ib=foot.get_closest_point(b); var ids=foot.get_id_path(ia,ib); var r=[[foot.get_point_position(ia),false,-1]]
	for k in range(1,ids.size()): r.append_array(expand(ids[k-1],ids[k]))
	# skip the first/last corner when it would mean walking back
	if r.size()>1 and a.distance_to(r[1][0])<r[0][0].distance_to(r[1][0]) and not r[1][1]: r.pop_front()
	if r.size()>1 and b.distance_to(r[-2][0])<r[-1][0].distance_to(r[-2][0]) and not r[-1][1]: r.pop_back()
	r.append([b,false,-1]); return r
func side_point(p:Vector3)->Vector3: # nearest pavement spot
	var n=nearest(p); var e=edges[n[0]]; var q=at(n[0],clampf(n[1],e.ta+2,e.len-e.tb-2)); var o:Vector2=Vector2(-q[1].y,q[1].x); var s=1.0 if (Vector2(p.x,p.z)-q[0]).dot(o)>0 else -1.0; var v=q[0]+o*s*(e.hw+2.0); return Vector3(v.x,q[2]+0.13,v.y)

func length(p:PackedVector3Array)->float:
	var l=0.0
	for i in range(1,p.size()): l+=p[i].distance_to(p[i-1])
	return l

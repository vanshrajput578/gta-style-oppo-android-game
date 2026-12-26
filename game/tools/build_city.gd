extends SceneTree
# Turns the Blender output (*.bin) into compressed Godot meshes, colliders and prop meshes.
# godot --headless --path game -s tools/build_city.gd
const OUT="res://world/"
var mats={}
func rd(path:String)->Dictionary:
	var f=FileAccess.open(path,FileAccess.READ); var n=f.get_32(); var r={}
	for i in n:
		var name=f.get_buffer(f.get_32()).get_string_from_utf8(); var nv=f.get_32(); var ni=f.get_32(); var d={}
		d.p=v3(f.get_buffer(nv*12).to_float32_array()); d.n=v3(f.get_buffer(nv*12).to_float32_array()); d.uv=v2(f.get_buffer(nv*8).to_float32_array())
		var c=f.get_buffer(nv*16).to_float32_array(); var cc=PackedColorArray(); cc.resize(nv)
		for k in nv: cc[k]=Color(c[k*4],c[k*4+1],c[k*4+2],c[k*4+3])
		d.c=cc; d.k=v2(f.get_buffer(nv*8).to_float32_array()); d.i=f.get_buffer(ni*4).to_int32_array(); r[name]=d
	return r
func v3(a:PackedFloat32Array)->PackedVector3Array:
	var r=PackedVector3Array(); r.resize(a.size()/3)
	for i in r.size(): r[i]=Vector3(a[i*3],a[i*3+1],a[i*3+2])
	return r
func v2(a:PackedFloat32Array)->PackedVector2Array:
	var r=PackedVector2Array(); r.resize(a.size()/2)
	for i in r.size(): r[i]=Vector2(a[i*2],a[i*2+1])
	return r
func subset(d:Dictionary,tris:PackedInt32Array)->Dictionary:
	var m={}; var r={p=PackedVector3Array(),n=PackedVector3Array(),uv=PackedVector2Array(),c=PackedColorArray(),k=PackedVector2Array(),i=PackedInt32Array()}
	for v in tris:
		if not m.has(v): m[v]=r.p.size(); r.p.append(d.p[v]); r.n.append(d.n[v]); r.uv.append(d.uv[v]); r.c.append(d.c[v]); r.k.append(d.k[v])
		r.i.append(m[v])
	return r
func mesh(d:Dictionary,mat:Material,into:ArrayMesh=null)->ArrayMesh:
	var a=[]; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX]=d.p; a[Mesh.ARRAY_NORMAL]=d.n; a[Mesh.ARRAY_TEX_UV]=d.uv; a[Mesh.ARRAY_TEX_UV2]=d.k; a[Mesh.ARRAY_COLOR]=d.c; a[Mesh.ARRAY_INDEX]=d.i
	var m=into if into else ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a); m.surface_set_material(m.get_surface_count()-1,mat); return m
func shader_mat(sh:String,tex:Array,params:={})->ShaderMaterial:
	var m=ShaderMaterial.new(); m.shader=load("res://shaders/%s.gdshader"%sh)
	if tex: m.set_shader_parameter("t_alb",load("res://assets/tex/%s_albedo.png"%tex[0])); m.set_shader_parameter("t_nrm",load("res://assets/tex/%s_nrm.png"%tex[0]))
	for k in params: m.set_shader_parameter(k,params[k])
	return m
func save(r:Resource,name:String): var p=OUT+name; r.take_over_path(p); var e=ResourceSaver.save(r,p,ResourceSaver.FLAG_COMPRESS); assert(e==OK,p)
func _init():
	DirAccess.make_dir_recursive_absolute(OUT); var t0=Time.get_ticks_msec()
	mats.ground=shader_mat("surf",["surf"],{ground=true}); mats.det=shader_mat("surf",["surf"]); mats.prop=shader_mat("surf",["surf"],{dynamic_ao=true}); mats.fac=shader_mat("facade",["fac"]); mats.terr=shader_mat("terrain",["surf"]); mats.sign=shader_mat("sign",[],{t_sign=load("res://assets/tex/signs.png")}); mats.leaf=shader_mat("leaf",[],{t_leaf=load("res://assets/tex/leaves.png")})
	for k in mats: save(mats[k],"mat_%s.tres"%k)
	var idx=[]; var tot={}
	var cp=JSON.parse_string(FileAccess.get_file_as_string("res://assets/city/city.json")).poi.clocktower; var ct=Vector2(cp.x,cp.z)
	for f in DirAccess.get_files_at("res://assets/city"):
		if not f.ends_with(".bin") or not f.begins_with("c_"): continue
		var c=f.trim_suffix(".bin").split("_"); var ci=int(c[1]); var cj=int(c[2]); var d=rd("res://assets/city/"+f); var col=PackedVector3Array()
		var base=ArrayMesh.new()
		for k in ["ground","paint","terr"]:
			if d.has(k):
				mesh(d[k],mats.terr if k=="terr" else mats.ground,base)
				if k!="paint": for i in d[k].i: col.append(d[k].p[i])
		if base.get_surface_count(): save(base,"b_%d_%d.res"%[ci,cj]); idx.append(["base","b_%d_%d.res"%[ci,cj]])
		var s=ConcavePolygonShape3D.new(); s.set_faces(col); s.backface_collision=true; save(s,"k_%d_%d.res"%[ci,cj]); idx.append(["col","k_%d_%d.res"%[ci,cj]])
		for k in ["fac","det","sign"]:
			if not d.has(k): continue
			var q=d[k]; var cells={}
			for t in range(0,q.i.size(),3):
				var a:Vector3=q.p[q.i[t]]; var b:Vector3=q.p[q.i[t+1]]; var e:Vector3=q.p[q.i[t+2]]; var m=(a+b+e)/3.0; var kind:String=k
				if k=="det": var ar=(b-a).cross(e-a).length()*0.5; kind="mass" if ar>2.6 or (m.y>17.0 and ar>0.7) or Vector2(m.x-ct.x,m.z-ct.y).length()<9.0 or ci<=-4 or ci>=4 else "det"
				var key=kind+"_%d_%d"%[floori(m.x/100.0),floori(m.z/100.0)]
				if not cells.has(key): cells[key]=PackedInt32Array()
				cells[key].append(q.i[t]); cells[key].append(q.i[t+1]); cells[key].append(q.i[t+2])
			for key in cells:
				var kind=key.split("_")[0]; var sd=subset(q,cells[key]); tot[kind]=tot.get(kind,0)+sd.i.size()/3; save(mesh(sd,mats[k]),"%s_%d_%d.res"%[key,ci,cj]); idx.append([kind,"%s_%d_%d.res"%[key,ci,cj]])
	var pd=rd("res://assets/models/props.bin"); var props={}
	for k in pd:
		var n=k.split(":"); props[n[0]]=mesh(pd[k],mats.prop if n[1]=="surf" else mats.leaf,props.get(n[0]))
	for k in props: save(props[k],"prop_%s.res"%k)
	var city=JSON.parse_string(FileAccess.get_file_as_string("res://assets/city/city.json")); city.files=idx; var fo=FileAccess.open(OUT+"city.json",FileAccess.WRITE); fo.store_string(JSON.stringify(city)); fo.close()
	DirAccess.copy_absolute("res://assets/city/height.bin",OUT+"height.dat")
	print("tris ",tot," files ",idx.size()," props ",props.size()," ms ",Time.get_ticks_msec()-t0); quit()

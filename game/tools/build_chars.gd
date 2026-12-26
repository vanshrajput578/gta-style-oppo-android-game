extends SceneTree
# Character scenes from the Blender output. godot --headless --path . -s tools/build_chars.gd [-- name name]; build_models.gd calls the same function.
const BN=["pelvis","spine_01","spine_02","spine_03","neck_01","head","clavicle_l","upperarm_l","lowerarm_l","hand_l","fingers_l","thigh_l","calf_l","foot_l","ball_l","clavicle_r","upperarm_r","lowerarm_r","hand_r","fingers_r","thigh_r","calf_r","foot_r","ball_r"]
func _init():
	var a=OS.get_cmdline_user_args()
	for f in DirAccess.get_files_at("res://assets/chars"):
		if f.ends_with(".bin") and (a.is_empty() or f.trim_suffix(".bin") in a): character(f.trim_suffix(".bin"))
	quit()
static func v3(a:PackedFloat32Array)->PackedVector3Array: return a.to_byte_array().to_vector3_array()
static func v2(a:PackedFloat32Array)->PackedVector2Array: return a.to_byte_array().to_vector2_array()
static func character(n:String):
	var f=FileAccess.open("res://assets/chars/%s.bin"%n,FileAccess.READ); var nb=f.get_32(); var ns=f.get_32(); var sk=Skeleton3D.new(); sk.name="Skel"; var pos=[]; var skin=Skin.new()
	for i in nb:
		var p=f.get_32(); if p>=0x80000000: p-=0x100000000
		var v=Vector3(f.get_float(),f.get_float(),f.get_float()); pos.append(v); sk.add_bone(BN[i]); if p>=0: sk.set_bone_parent(i,p)
		var r=Transform3D(Basis(),v-(pos[p] if p>=0 else Vector3.ZERO)); sk.set_bone_rest(i,r); sk.set_bone_pose(i,r); skin.add_bind(i,Transform3D(Basis(),-v))
	var im=ImporterMesh.new(); var tex=load("res://assets/chars/%s.png"%n); var texn=load("res://assets/chars/%s_n.png"%n); var xf=[]
	for i in nb: xf.append(Transform3D(Basis(),pos[i]))
	for s in ns:
		var nv=f.get_32(); var ni=f.get_32(); var arr=[]; arr.resize(Mesh.ARRAY_MAX); arr[0]=v3(f.get_buffer(nv*12).to_float32_array()); arr[1]=v3(f.get_buffer(nv*12).to_float32_array()); arr[Mesh.ARRAY_TANGENT]=f.get_buffer(nv*16).to_float32_array(); arr[Mesh.ARRAY_TEX_UV]=v2(f.get_buffer(nv*8).to_float32_array()); arr[Mesh.ARRAY_TEX_UV2]=v2(f.get_buffer(nv*8).to_float32_array()); var c=f.get_buffer(nv*16).to_float32_array(); var cc=PackedColorArray()
		for k in nv: cc.append(Color(c[k*4],c[k*4+1],c[k*4+2],c[k*4+3]))
		arr[Mesh.ARRAY_COLOR]=cc; arr[Mesh.ARRAY_BONES]=f.get_buffer(nv*16).to_int32_array(); arr[Mesh.ARRAY_WEIGHTS]=f.get_buffer(nv*16).to_float32_array(); arr[Mesh.ARRAY_INDEX]=f.get_buffer(ni*4).to_int32_array(); if s==1: arr[Mesh.ARRAY_TEX_UV2]=null
		var m=ShaderMaterial.new(); m.shader=load("res://shaders/%s.gdshader"%["char","hair"][s]); m.set_shader_parameter("t_atlas",tex); m.set_shader_parameter("t_nrm",texn); if s==0: m.set_shader_parameter("t_detail",load("res://assets/chars/detail.png"))
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES,arr,[],{},m,["solid","hair"][s])
	im.generate_lods(35.0,25.0,xf); var mesh_=im.get_mesh(); var root_=Node3D.new(); root_.name=n; var mi=MeshInstance3D.new(); mi.name="Mesh"; mi.mesh=mesh_; mi.skin=skin; sk.add_child(mi); mi.skeleton=NodePath(".."); mi.layers=3; mi.lod_bias=0.8; mi.custom_aabb=AABB(Vector3(-1.1,-0.4,-1.1),Vector3(2.2,2.6,2.2)); root_.add_child(sk); sk.owner=root_; mi.owner=root_
	root_.set_meta("hip",pos[0].y); root_.set_meta("height",pos[5].y+0.2); var ps=PackedScene.new(); ps.pack(root_); ResourceSaver.save(ps,"res://world/char_%s.scn"%n,ResourceSaver.FLAG_COMPRESS); print(n," lods ",range(ns).map(func(s): return range(im.get_surface_lod_count(s)).map(func(l): return [im.get_surface_lod_indices(s,l).size()/3,snappedf(im.get_surface_lod_size(s,l),0.0001)]))); root_.free()

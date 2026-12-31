extends SceneTree
# Writes the left hand as Godot imported it, and where its bones stand in a few poses. See README.md.
const NAMES = ["WaveBone_1","WaveBone_3","WaveBone_4","WaveBone_5","WaveBone_7","WaveBone_8","WaveBone_9","WaveBone_12","WaveBone_13","WaveBone_14","WaveBone_17","WaveBone_18","WaveBone_19","WaveBone_22","WaveBone_23","WaveBone_24"]
const AT = [[30,179,20],[45,40,30],[55,0,-35],[80,0,0],[85,0,0],[75,0,0],[60,0,0],[85,0,0],[85,0,0],[60,0,0],[85,0,0],[85,0,0],[60,0,0],[85,0,0],[85,0,0],[60,0,0]]
const POSES = {
	"rest": [0,0,0,0,0,0,0,0,0],
	"fist": [1,-1,1,1,1,1,0,0,0],
	"pinch": [0.6,0.5,0.6,0,0,0,0,0,0]}
func find(n, t):
	if n.is_class(t): return n
	for c in n.get_children():
		var r = find(c, t)
		if r: return r
	return null
func xf(t: Transform3D):
	var b = t.basis
	return [b.x.x,b.x.y,b.x.z,b.y.x,b.y.y,b.y.z,b.z.x,b.z.y,b.z.z,t.origin.x,t.origin.y,t.origin.z]
func flat3(a):
	var o = []
	for v in a: o.append_array([v.x,v.y,v.z])
	return o
func _initialize():
	var root = load("res://models/WVRLeftHand_1106_ASCII.fbx").instantiate()
	get_root().add_child(root)
	var sk: Skeleton3D = find(root, "Skeleton3D")
	var mi: MeshInstance3D = find(root, "MeshInstance3D")
	var out = {"surfaces": mi.mesh.get_surface_count(), "bones": [], "binds": [], "poses": {}}
	for i in sk.get_bone_count():
		out.bones.append({"name": sk.get_bone_name(i), "parent": sk.get_bone_parent(i), "rest": xf(sk.get_bone_rest(i)), "pose": xf(sk.get_bone_pose(i))})
	for i in mi.skin.get_bind_count():
		var b = mi.skin.get_bind_bone(i)
		if b < 0: b = sk.find_bone(mi.skin.get_bind_name(i))
		out.binds.append({"bone": b, "pose": xf(mi.skin.get_bind_pose(i))})
	var a = mi.mesh.surface_get_arrays(0)
	out["vertex"] = flat3(a[Mesh.ARRAY_VERTEX]); out["normal"] = flat3(a[Mesh.ARRAY_NORMAL])
	out["joint"] = Array(a[Mesh.ARRAY_BONES]); out["weight"] = Array(a[Mesh.ARRAY_WEIGHTS]); out["index"] = Array(a[Mesh.ARRAY_INDEX])
	# Skeleton and mesh placement under the scene root the VHI instances.
	var chain = Transform3D(); var n = sk
	while n != root: chain = n.transform * chain; n = n.get_parent()
	out["skeleton_in_root"] = xf(chain)
	out["root"] = xf(root.transform)
	var meta = sk.find_bone("WaveBone_2"); var prox = sk.find_bone("WaveBone_3")
	var rest = sk.get_bone_rest(meta)
	var along = (rest.basis * sk.get_bone_rest(prox).origin).normalized()
	var mrest = rest.basis.get_rotation_quaternion(); var axis = along.cross(Vector3.DOWN).normalized()
	for name in POSES:
		var p = POSES[name]
		for j in 16:
			var e: Vector3
			if j == 0: e = Vector3(p[6]*AT[0][0], p[8]*AT[0][1], p[7]*AT[0][2])
			elif j <= 3: e = Vector3(p[0]*AT[j][0], p[0]*AT[j][1], p[1]*AT[j][2])
			else: e = Vector3(p[2 + (j-4)/3]*AT[j][0], 0, 0)
			sk.set_bone_pose_rotation(sk.find_bone(NAMES[j]), Quaternion(Basis.from_euler(e * PI / 180.0)))
		sk.set_bone_pose_rotation(meta, Quaternion(axis, deg_to_rad(max(0.0, p[1]) * 45.0)) * mrest)
		await process_frame
		await process_frame
		var g = []
		for i in sk.get_bone_count(): g.append(xf(sk.get_bone_global_pose(i)))
		out.poses[name] = {"standard": p, "globals": g}
	var f = FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	f.store_string(JSON.stringify(out, "", false, true)); f.close()
	print("bones ", sk.get_bone_count(), ", vertices ", a[Mesh.ARRAY_VERTEX].size(), ", triangles ", a[Mesh.ARRAY_INDEX].size() / 3)
	quit()

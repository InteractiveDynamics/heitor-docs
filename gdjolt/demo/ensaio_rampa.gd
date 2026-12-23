extends SceneTree

# Rampa chegando do plano, sem janela. No fim para na subida e arranca de novo.
#   godot --headless --path demo --fixed-fps 60 --script ensaio_rampa.gd -- GRAUS VEL SUBPASSOS GRAVIDADE
func _initialize() -> void: roda.call_deferred()
func roda() -> void:
	var a := OS.get_cmdline_user_args()
	var r = ClassDB.instantiate("JoltRover")
	r.terrain = 2; r.gravity = float(a[3]); r.ramp_deg = float(a[0]); r.target_speed = float(a[1]); r.substeps = int(a[2])
	root.add_child(r)
	var s := "g " + a[3] + " " + "%s° %s m/s sub %s |" % [a[0], a[1], a[2]]
	r.set_driver_input(0, 0)
	for i in 60: await physics_frame
	for fase in [[1, 40], [0, 3], [1, 12]]:
		r.set_driver_input(fase[0], 0)
		for k in int(fase[1] / (10 if fase[1] == 40 else fase[1])):
			var p: Vector3 = r.get_rover_transform().origin
			var n: int = 60 * (10 if fase[1] == 40 else fase[1])
			for i in n: await physics_frame
			var q: Vector3 = r.get_rover_transform().origin
			s += " %s%.1f cm/s (z %.1f, incl %.0f°)" % ["" if fase[1] == 40 else ("PARA " if fase[0] == 0 else "ARRANCA "), 100 * p.distance_to(q) / (n / 60.0), q.z, r.get_tilt()]
	print(s); quit()

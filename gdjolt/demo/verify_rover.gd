extends SceneTree

# Verificações do rover lunar sem janela:
#   godot --headless --path demo --fixed-fps 60 --script verify_rover.gd
var falhas := 0

func ok(nome: String, cond: bool, valor: Variant) -> void:
	print("%s  %s  (%s)" % ["ok   " if cond else "FALHA", nome, valor])
	if not cond: falhas += 1

func novo(terreno: int, g := 1.62, rampa := 15.0) -> Node3D:
	var r: Node3D = ClassDB.instantiate("JoltRover")
	r.terrain = terreno
	r.gravity = g
	r.ramp_deg = rampa
	root.add_child(r)
	return r

func andar(r: Node3D, s: float, f: float, c := 0.0) -> float:
	r.set_driver_input(f, c)
	var pior := 0.0
	for i in int(s * 60):
		await physics_frame
		pior = maxf(pior, r.get_tilt())
	return pior

func _initialize() -> void:
	_rodar.call_deferred()

func _rodar() -> void:
	var r := novo(0)
	await andar(r, 4, 0)
	var soma := 0.0
	for i in 6: soma += r.get_wheel_load(i)
	ok("carga das rodas = m·g", absf(soma - 26.0 * 1.62) < 0.4, "%.2f N" % soma)
	ok("parado e nivelado", r.get_tilt() < 0.2, "%.3f°" % r.get_tilt())
	var z: float = r.get_rover_transform().origin.z
	await andar(r, 5, 1)
	var dz: float = r.get_rover_transform().origin.z - z
	ok("anda para +z", dz > 0.85 and dz < 1.0, "%.3f m em 5 s a 0,2 m/s" % dz)
	ok("deixa sulco", r.take_dirty_rut_layers().size() > 0, "")
	await andar(r, 4, 0, 1)
	var b: Vector3 = r.get_rover_transform().basis.z
	ok("direita vira para -x", b.x < -0.15, "%.0f°" % rad_to_deg(atan2(b.x, b.z)))
	r.queue_free()
	r = novo(3)
	await andar(r, 2, 0)
	var pior := await andar(r, 26, 1)
	ok("passa o campo de pedras", r.get_rover_transform().origin.z > 4.2 and pior < 25, "z %.2f m, inclinação máx %.1f°" % [r.get_rover_transform().origin.z, pior])
	ok("diferencial: rockers opostos", absf(r.get_rocker_angle(0) + r.get_rocker_angle(1)) < 0.6, "%.2f / %.2f" % [r.get_rocker_angle(0), r.get_rocker_angle(1)])
	r.queue_free()
	for c in [[15.0, true], [25.0, false]]:
		r = novo(2, 1.62, c[0])
		await andar(r, 24, 1)
		var y: float = r.get_rover_transform().origin.y
		ok("rampa de %d° %s" % [c[0], "sobe" if c[1] else "não sobe"], (y > 0.55) == c[1], "y %.2f m, z %.2f" % [y, r.get_rover_transform().origin.z])
		r.queue_free()
	r = novo(1)
	r.respawn()
	pior = await andar(r, 20, 1)
	ok("relevo, 20 s em frente", pior < 40, "inclinação máx %.1f°" % pior)
	r.queue_free()
	print("%d verificação(ões) falharam" % falhas)
	quit(1 if falhas else 0)

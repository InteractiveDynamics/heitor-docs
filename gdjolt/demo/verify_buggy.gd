extends SceneTree

# Verificação headless da cena do buggy (buggy.tscn).
# Confere que as malhas do Buggy_2 carregam e ficam penduradas nos nós que o
# JoltCar move, e que o buggy (preset 1) sobe o degrau de 0,20 m como no banco.
#
#   godot --headless --path demo --script verify_buggy.gd

var scene: Node = null
var buggy: Node3D = null
var frames := 0
var checks_failed := 0


func check(ok: bool, label: String) -> void:
	print(("  ok   " if ok else "  FALHA") + " · " + label)
	if not ok:
		checks_failed += 1


func _initialize() -> void:
	print("=== verificação da cena do buggy ===")
	var packed: PackedScene = load("res://buggy.tscn")
	check(packed != null, "buggy.tscn carrega")
	if packed == null:
		quit(1)
		return
	# O comparativo.gd lê o degrau no _enter_tree; a manobra é o "going" dele.
	Engine.set_meta("comparativo_step", 0.2)
	scene = packed.instantiate()
	buggy = scene.get_node("BuggyCar")
	check(buggy.preset == 1, "BuggyCar usa o preset Buggy")
	for n in ["Chassis", "Wheel0", "Wheel1", "Wheel2", "Wheel3"]:
		var meshes := buggy.get_node(n).find_children("*", "MeshInstance3D", true, false)
		check(meshes.size() > 0, "%s tem malha do modelo (%d)" % [n, meshes.size()])
	scene.auto = true # o _ready do comparativo faz going = auto
	root.add_child(scene)


func _physics_process(_delta: float) -> bool:
	frames += 1
	if frames < 60 * 10:
		return false
	# Roda traseira além da face (z = 6): z do chassi > 6 + entre-eixos/2 + raio.
	var z: float = buggy.get_chassis_z()
	check(z > 6.0 + 1.086 + 0.347, "buggy subiu o degrau de 0,20 m (z = %.2f)" % z)
	var w0: Node3D = buggy.get_node("Wheel0")
	var ch: Node3D = buggy.get_node("Chassis")
	var rel := ch.global_transform.affine_inverse() * w0.global_position
	check(absf(rel.x - 0.709) < 0.02 and absf(rel.z - 1.086) < 0.02,
			"Wheel0 na posição da física, dianteira +x (rel = %s)" % str(rel))
	print("inclinação máxima na cena: carro-caixa %.2f° · buggy %.2f°"
			% [scene.lanes[0]["max_tilt"], scene.lanes[1]["max_tilt"]])
	print("%d verificação(ões) falharam" % checks_failed)
	quit(1 if checks_failed > 0 else 0)
	return true

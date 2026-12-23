extends Node3D

# O Pragyan num terreno lunar sintético, para dirigir e para gravar.
#
#   godot --path demo lua.tscn
#   godot --path demo lua.tscn -- --terreno=rampa --rampa=15
#
# Linha de comando (depois de "--"):
#   --terreno=lua|rampa|pedras|plano   --rampa=GRAUS   --g=1.62   --vel=0.2
#   --cam=0..3   --giro=GRAUS   --secs=S   --record=DIR   (grava 1920x1080 a 30 quadros/s)
# Gravar: --fixed-fps 60, e guardar os quadros em disco e não em /tmp.

const TERRENOS := ["plano", "lua", "rampa", "pedras"]
const NOMES := ["Plano", "Relevo lunar", "Rampa", "Pedras"]
const CAMERAS := ["perseguição", "lateral", "roda", "alto"]
const LUA := 1.62
const TERRA := 9.81
# Roteiro do vídeo no relevo: (x, z) por onde passar.
const ROTA: Array[Vector2] = [Vector2(0.3, 2.2), Vector2(-1.6, 4.0), Vector2(-3.6, 5.2), Vector2(-3.4, 8.0)]

@onready var rover: JoltRover = $Rover
var terreno := 1
var rampa := 15.0
var g := LUA
var vel := 0.2
var cam := 0
var secs := 0.0
var record_dir := ""
var t := 0.0
var quadro := 0
var tique := 0
var alvo_rota := 0
var andou := 0.0
var pos_antes := Vector3.ZERO
var giro := 0.0
var altura := 0.42
var dist := 2.3
var camera: Camera3D
var hud: Label
var ajuda: Label
var camada: CanvasLayer
var sulcos := Texture2DArray.new()
var material_chao := ShaderMaterial.new()


func _enter_tree() -> void:
	# Tudo o que muda o mundo tem que ser decidido antes do _ready do rover.
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--terreno="): terreno = maxi(0, TERRENOS.find(a.substr(10)))
		elif a.begins_with("--rampa="): rampa = float(a.substr(8))
		elif a.begins_with("--g="): g = float(a.substr(4))
		elif a.begins_with("--vel="): vel = float(a.substr(6))
		elif a.begins_with("--cam="): cam = int(a.substr(6)) % CAMERAS.size()
		elif a.begins_with("--giro="): giro = deg_to_rad(float(a.substr(7)))
		elif a.begins_with("--secs="): secs = float(a.substr(7))
		elif a.begins_with("--record="): record_dir = a.substr(9)
	if Engine.has_meta("lua_estado"):
		var e: Dictionary = Engine.get_meta("lua_estado")
		terreno = e.terreno; g = e.g; rampa = e.rampa; cam = e.cam
	var r: JoltRover = get_node("Rover")
	r.terrain = terreno
	r.ramp_deg = rampa
	r.gravity = g
	r.target_speed = vel


func _ready() -> void:
	_montar_ambiente()
	_montar_chao()
	_montar_pedras()
	_montar_rover()
	_montar_hud()
	pos_antes = rover.get_rover_transform().origin
	if record_dir != "":
		_preparar_gravacao()
	_mover_camera(1.0)


# --- cena -------------------------------------------------------------------

func _montar_ambiente() -> void:
	var sol := DirectionalLight3D.new()
	sol.rotation_degrees = Vector3(-24, 128, 0) # baixo: sombra longa, sulco visível
	sol.light_energy = 3.2
	sol.light_color = Color(1.0, 0.98, 0.95)
	sol.light_angular_distance = 0.5
	sol.light_specular = 0.12 # contra o sol baixo, o reflexo estourava o teto do rover
	sol.shadow_enabled = true
	sol.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sol.directional_shadow_max_distance = 26.0
	sol.directional_shadow_split_1 = 0.14
	sol.shadow_bias = 0.05
	sol.shadow_normal_bias = 2.0
	add_child(sol)
	var ceu := Sky.new()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://lua_ceu.gdshader")
	ceu.sky_material = mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = ceu
	# Sem atmosfera, quem clareia a sombra é só a luz que volta do chão.
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.60, 0.57)
	env.ambient_light_energy = 0.32
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.15
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	camera = Camera3D.new()
	camera.fov = 48.0
	camera.near = 0.03
	camera.far = 400.0
	add_child(camera)
	camera.current = true


func _montar_chao() -> void:
	var n: int = rover.get_rut_layers_per_side()
	var imagens: Array[Image] = []
	var vazio := Image.create_empty(256, 256, false, Image.FORMAT_R8)
	for i in n * n:
		imagens.append(vazio)
	sulcos.create_from_images(imagens)
	material_chao.shader = load("res://lua_chao.gdshader")
	material_chao.set_shader_parameter("sulcos", sulcos)
	material_chao.set_shader_parameter("lado", float(n))
	material_chao.set_shader_parameter("grao_normal", _ruido(0.03, 5, true))
	material_chao.set_shader_parameter("manchas", _ruido(0.01, 4, false))
	var malha := ArrayMesh.new()
	malha.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, rover.get_terrain_arrays())
	malha.surface_set_material(0, material_chao)
	var chao := MeshInstance3D.new()
	chao.mesh = malha
	add_child(chao)
	# Do lado de fora dos 51 m de física, uma saia só para o horizonte não acabar.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var raios := [25.5, 34.0, 50.0, 80.0, 130.0, 220.0]
	var ruido := FastNoiseLite.new()
	ruido.frequency = 0.02
	var passos := 96
	for k in raios.size():
		for i in passos:
			var a := TAU * i / passos
			var dir := Vector2(cos(a), sin(a))
			var p := dir * float(raios[k])
			if k == 0: # contorno quadrado do relevo
				p = dir * (25.5 / maxf(absf(dir.x), absf(dir.y)))
			var y: float = rover.get_ground_height(p.x, p.y) - 0.03
			if k > 0:
				p *= 1.45
				y = ruido.get_noise_2d(p.x, p.y) * (0.6 + 0.05 * p.length())
			st.add_vertex(Vector3(p.x, y, p.y))
	for k in raios.size() - 1:
		for i in passos:
			var a := k * passos + i
			var b := k * passos + (i + 1) % passos
			for v in [a, a + passos, b, b, a + passos, b + passos]:
				st.add_index(v)
	st.generate_normals()
	var saia := MeshInstance3D.new()
	saia.mesh = st.commit()
	saia.material_override = material_chao
	saia.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(saia)


func _ruido(freq: float, oitavas: int, normal: bool) -> NoiseTexture2D:
	var tx := NoiseTexture2D.new()
	var fn := FastNoiseLite.new()
	fn.frequency = freq
	fn.fractal_octaves = oitavas
	tx.width = 512
	tx.height = 512
	tx.seamless = true
	tx.generate_mipmaps = true
	tx.as_normal_map = normal
	tx.bump_strength = 5.0
	tx.noise = fn
	return tx


func _montar_pedras() -> void:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.17, 0.165, 0.158)
	mat.roughness = 1.0
	mat.metallic_specular = 0.1
	var ru := NoiseTexture2D.new()
	ru.seamless = true
	ru.as_normal_map = true
	ru.bump_strength = 6.0
	ru.noise = FastNoiseLite.new()
	(ru.noise as FastNoiseLite).frequency = 0.03
	mat.normal_enabled = true
	mat.normal_texture = ru
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(4, 4, 4)
	for r in rover.get_rocks():
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, r[1])
		m.surface_set_material(0, mat)
		var mi := MeshInstance3D.new()
		mi.mesh = m
		mi.position = r[0]
		add_child(mi)


func _mat(cor: Color, metal: float, rug: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = cor
	m.metallic = metal
	m.roughness = rug
	return m


func _celulas() -> StandardMaterial3D:
	# Células de 5 cm com filete claro.
	var img := Image.create_empty(64, 64, false, Image.FORMAT_RGB8)
	for y in 64:
		for x in 64:
			var borda := x < 2 or y < 2
			var fio := x % 21 == 10
			img.set_pixel(x, y, Color(0.45, 0.47, 0.52) if borda else (Color(0.10, 0.14, 0.30) if fio else Color(0.025, 0.045, 0.16)))
	img.generate_mipmaps()
	var m := _mat(Color.WHITE, 0.3, 0.25)
	m.albedo_texture = ImageTexture.create_from_image(img)
	m.uv1_triplanar = true
	m.uv1_scale = Vector3(20, 20, 20)
	return m


func _montar_rover() -> void:
	# Sem céu claro para refletir, metal puro fica preto: metálico pela metade.
	var folha := _mat(Color(0.74, 0.44, 0.11), 0.4, 0.62)
	var amassado := NoiseTexture2D.new()
	amassado.as_normal_map = true
	amassado.seamless = true
	amassado.bump_strength = 10.0
	var fn := FastNoiseLite.new()
	fn.noise_type = FastNoiseLite.TYPE_CELLULAR
	fn.frequency = 0.025
	amassado.noise = fn
	folha.normal_enabled = true
	folha.normal_texture = amassado
	folha.normal_scale = 0.7
	folha.uv1_triplanar = true
	folha.uv1_scale = Vector3(3, 3, 3)
	var mats := {
		"foil": folha,
		"silver_metal": _mat(Color(0.42, 0.42, 0.44), 0.4, 0.45),
		"black": _mat(Color(0.05, 0.05, 0.055), 0.2, 0.5),
		"solar_001": _celulas(),
		"Material_002": _mat(Color(0.5, 0.5, 0.5), 0.2, 0.5),
		"glass": _mat(Color(0.02, 0.02, 0.03), 0.3, 0.1),
		"red_sensor": _mat(Color(0.6, 0.05, 0.04), 0.0, 0.4),
	}
	for no in rover.get_children():
		for mi: MeshInstance3D in no.find_children("*", "MeshInstance3D", true, false):
			for s in mi.mesh.get_surface_count():
				var nome := mi.mesh.surface_get_material(s).resource_name.replace(".", "_")
				if mats.has(nome):
					mi.set_surface_override_material(s, mats[nome])


func _montar_hud() -> void:
	camada = CanvasLayer.new()
	add_child(camada)
	hud = Label.new()
	ajuda = Label.new()
	var fundo := StyleBoxFlat.new()
	fundo.bg_color = Color(0.03, 0.03, 0.035, 0.62)
	fundo.set_content_margin_all(12)
	fundo.set_corner_radius_all(4)
	for l: Label in [hud, ajuda]:
		l.add_theme_stylebox_override("normal", fundo)
		var est := LabelSettings.new()
		var f := SystemFont.new()
		f.font_names = PackedStringArray(["IBM Plex Mono", "JetBrains Mono", "monospace"])
		est.font = f
		est.font_size = 22 if record_dir != "" else 15
		est.font_color = Color(0.93, 0.91, 0.87)
		l.label_settings = est
		camada.add_child(l)
	hud.position = Vector2(24, 20)
	ajuda.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	ajuda.grow_vertical = Control.GROW_DIRECTION_BEGIN
	ajuda.offset_left = 24
	ajuda.offset_bottom = -18
	ajuda.offset_top = -18
	ajuda.text = "W/S ou ↑/↓ anda · A/D ou ←/→ gira · Shift 3× · C câmera · mouse arrasta e roda aproxima\nT terreno · G Lua/Terra · [ ] rampa · R volta ao início · H esconde"
	ajuda.visible = record_dir == ""


func _preparar_gravacao() -> void:
	var sv := SubViewport.new()
	sv.size = Vector2i(1920, 1080)
	sv.msaa_3d = Viewport.MSAA_4X
	sv.positional_shadow_atlas_size = 0
	sv.world_3d = get_viewport().world_3d
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(sv)
	camera.reparent(sv, false)
	camera.current = true
	camada.reparent(sv, false)
	get_viewport().disable_3d = true # a janela não precisa desenhar de novo
	DirAccess.make_dir_recursive_absolute(record_dir)
	RenderingServer.frame_post_draw.connect(func() -> void:
		tique += 1
		if tique % 2 == 0: # 60 passos de física por segundo, 30 quadros
			sv.get_texture().get_image().save_jpg("%s/%05d.jpg" % [record_dir, quadro], 0.95)
			quadro += 1)


# --- a cada passo -----------------------------------------------------------

func _physics_process(delta: float) -> void:
	t += delta
	var f := 0.0
	var c := 0.0
	if record_dir != "" or secs > 0.0:
		var cmd := _piloto()
		f = cmd.x
		c = cmd.y
	else:
		f = float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)) \
				- float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN))
		c = float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)) \
				- float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT))
		rover.target_speed = vel * (3.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 1.0)
	rover.set_driver_input(f, c)

	var p := rover.get_rover_transform().origin
	andou += Vector2(p.x - pos_antes.x, p.z - pos_antes.z).length()
	pos_antes = p
	# Caiu para fora dos 51 m de física ou capotou: volta sozinho.
	if absf(p.x) > 24.5 or absf(p.z) > 24.5 or rover.get_tilt() > 80.0:
		_voltar()
	if secs > 0.0 and t >= secs:
		print(hud.text)
		if record_dir == "":
			print("quadros por segundo: %d" % Engine.get_frames_per_second())
		get_tree().quit()


func _process(delta: float) -> void:
	for i in rover.take_dirty_rut_layers():
		sulcos.update_layer(Image.create_from_data(256, 256, false, Image.FORMAT_R8, rover.get_rut_layer(i)), i)
	_mover_camera(1.0 - exp(-4.0 * delta))
	_atualizar_hud()


func _piloto() -> Vector2:
	if t < 1.5:
		return Vector2.ZERO
	if terreno != 1:
		return Vector2(1, 0)
	if alvo_rota >= ROTA.size():
		return Vector2(1, 0)
	var x := rover.get_rover_transform()
	var alvo := ROTA[alvo_rota]
	var d := Vector3(alvo.x - x.origin.x, 0, alvo.y - x.origin.z)
	if d.length() < 0.35:
		alvo_rota += 1
	var erro := x.basis.z.signed_angle_to(d.normalized(), Vector3.UP)
	return Vector2(1.0 if absf(erro) < 0.6 else 0.3, clampf(-1.6 * erro, -0.8, 0.8))


func _mover_camera(k: float) -> void:
	var x := rover.get_rover_transform()
	var frente := Vector3(x.basis.z.x, 0, x.basis.z.z).normalized()
	var esq := Vector3.UP.cross(frente)
	var o := x.origin
	var onde: Vector3
	var olha := o + Vector3(0, 0.08, 0)
	match cam:
		0:
			var a := giro + (0.12 * t if record_dir != "" else 0.0)
			onde = o + (-frente).rotated(Vector3.UP, a) * dist + Vector3(0, dist * altura, 0)
		1:
			# Pelo lado do sol, um pouco de frente, para os dois rockers aparecerem.
			var lado := (esq * 0.90 + frente * 0.44).rotated(Vector3.UP, giro)
			onde = o + lado * dist * 0.85 + Vector3(0, 0.22 + 0.5 * (altura - 0.42), 0)
			olha = o + Vector3(0, 0.10, 0) - frente * 0.12
		2:
			onde = o + esq * 0.95 - frente * 0.75 + Vector3(0, 0.12, 0)
			olha = o + esq * 0.34 - frente * 0.12 - Vector3(0, 0.19, 0)
		_:
			onde = o + Vector3(0, dist * 2.6, 0) - frente * dist * 0.9
	onde.y = maxf(onde.y, rover.get_ground_height(onde.x, onde.z) + 0.10)
	camera.position = camera.position.lerp(onde, k)
	camera.look_at(olha)
	camera.h_offset = -0.42 if cam == 1 else 0.0 # rover à direita, livre do texto


func _atualizar_hud() -> void:
	var g_nome := "Lua" if is_equal_approx(g, LUA) else ("Terra" if is_equal_approx(g, TERRA) else "g")
	var ls := PackedStringArray()
	ls.append("Pragyan · %.0f kg · %s %.2f m/s² · %s%s" % [rover.get_mass(), g_nome, g, NOMES[terreno],
			" %.0f°" % rampa if terreno == 2 else ""])
	ls.append("alvo %3.0f cm/s   anda %5.1f cm/s   %.1f m" % [rover.target_speed * 100, rover.get_speed() * 100, andou])
	ls.append("inclinação %4.1f°   rocker %+5.1f° / %+5.1f°   bogie %+5.1f° / %+5.1f°" % [rover.get_tilt(),
			rover.get_rocker_angle(0), rover.get_rocker_angle(1), rover.get_bogie_angle(0), rover.get_bogie_angle(1)])
	ls.append("roda          frente   meio   trás")
	for lado in 2:
		var pat := ""
		var afu := ""
		for k in 3:
			var i := lado * 3 + k
			pat += "%5.0f%%" % (100.0 * rover.get_wheel_slip(i))
			afu += "%5.1f " % (1000.0 * rover.get_wheel_sinkage(i))
		ls.append("%s patina  %s   afunda mm %s" % ["esq." if lado == 0 else "dir.", pat, afu])
	ls.append("solo Bekker–Janosi, projeto do LRV")
	hud.text = "\n".join(ls)


# --- teclado e mouse --------------------------------------------------------

func _unhandled_input(ev: InputEvent) -> void:
	if record_dir != "":
		return
	if ev is InputEventMouseMotion and ev.button_mask & MOUSE_BUTTON_MASK_LEFT:
		giro -= ev.relative.x * 0.006
		altura = clampf(altura + ev.relative.y * 0.004, 0.02, 1.6)
	elif ev is InputEventMouseButton and ev.pressed:
		if ev.button_index == MOUSE_BUTTON_WHEEL_UP: dist = maxf(0.9, dist * 0.9)
		elif ev.button_index == MOUSE_BUTTON_WHEEL_DOWN: dist = minf(12.0, dist * 1.1)
	elif ev is InputEventKey and ev.pressed and not ev.echo:
		match ev.physical_keycode:
			KEY_R: _voltar()
			KEY_C: cam = (cam + 1) % CAMERAS.size()
			KEY_H: camada.visible = not camada.visible
			KEY_T:
				terreno = (terreno + 1) % TERRENOS.size()
				_recarregar()
			KEY_G:
				g = TERRA if g < 5.0 else LUA
				_recarregar()
			KEY_BRACKETLEFT, KEY_BRACKETRIGHT:
				rampa = clampf(rampa + (2.5 if ev.physical_keycode == KEY_BRACKETRIGHT else -2.5), 0.0, 35.0)
				if terreno == 2: _recarregar()


func _voltar() -> void:
	rover.respawn()
	pos_antes = rover.get_rover_transform().origin
	andou = 0.0


func _recarregar() -> void:
	Engine.set_meta("lua_estado", { "terreno": terreno, "g": g, "rampa": rampa, "cam": cam })
	get_tree().reload_current_scene()

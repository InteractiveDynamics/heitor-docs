shader_type sky;
// Céu sem ar: preto, estrelas, o disco do Sol e a Terra baixa no horizonte.
uniform vec3 terra_dir = vec3(-0.35, 0.22, 0.9);
float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
void sky() {
	vec3 d = EYEDIR;
	vec3 c = floor(d * 260.0);
	float h = hash(c);
	float est = step(0.9988, h) * smoothstep(0.42, 0.0, length(fract(d * 260.0) - 0.5)) * (0.3 + 0.7 * fract(h * 7919.0));
	vec3 cor = vec3(est);
	vec3 t = normalize(terra_dir);
	float a = acos(clamp(dot(d, t), -1.0, 1.0)), r = 0.040;
	if (a < r) {
		vec3 u = normalize(cross(t, vec3(0, 1, 0))), v = cross(u, t);
		vec2 q = vec2(dot(d, u), dot(d, v)) / r;
		vec3 n = vec3(q, sqrt(max(0.0, 1.0 - dot(q, q))));
		float nuv = smoothstep(0.35, 0.8, sin(q.x * 5.0 + sin(q.y * 7.0) * 1.7) * 0.5 + 0.5);
		vec3 terra = mix(vec3(0.05, 0.16, 0.45), vec3(0.85), nuv * 0.7);
		cor = terra * max(0.02, dot(n, normalize(vec3(0.7, 0.35, 0.5)))) * smoothstep(1.0, 0.94, length(q));
	}
	if (LIGHT0_ENABLED) cor += vec3(1.0, 0.98, 0.95) * 12.0 * smoothstep(0.99990, 0.99996, dot(d, LIGHT0_DIRECTION));
	COLOR = cor;
}

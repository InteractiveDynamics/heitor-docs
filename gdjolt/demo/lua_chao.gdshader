shader_type spatial;
// Regolito: cinza escuro, sem brilho, com grão fino. Os sulcos vêm da física:
// uma camada por bloco de 2,56 m, 1 cm por texel, 1,0 = 40 mm de afundamento.
uniform sampler2DArray sulcos : filter_linear, repeat_disable;
uniform sampler2D grao_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D manchas : filter_linear_mipmap, repeat_enable;
uniform float lado = 20.0;       // blocos por lado
uniform float origem = -25.55;   // canto do relevo, em m
uniform float forca = 1.0;
varying vec3 mundo;

float sulco(vec2 xz) {
	vec2 b = (xz - origem) / 2.56;
	if (any(lessThan(b, vec2(0.0))) || any(greaterThanEqual(b, vec2(lado)))) return 0.0;
	return texture(sulcos, vec3(fract(b), floor(b.y) * lado + floor(b.x))).r * 0.040;
}
void vertex() { mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = mundo.xz;
	float e = 0.010;
	float s = sulco(p);
	// Inclinação do sulco + grão do regolito, somadas à normal do relevo.
	vec2 g = -vec2(sulco(p + vec2(e, 0)) - sulco(p - vec2(e, 0)), sulco(p + vec2(0, e)) - sulco(p - vec2(0, e))) / (2.0 * e);
	// Duas escalas do mesmo grão, giradas, para a repetição não aparecer.
	vec2 q = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p;
	vec2 gg = (texture(grao_normal, p / 0.9).xy - 0.5) * 0.9 + (texture(grao_normal, q / 4.7).xy - 0.5) * 0.7;
	vec3 nw = normalize(inverse(mat3(VIEW_MATRIX)) * NORMAL);
	nw = normalize(nw - vec3(g.x, 0.0, g.y) * forca - vec3(gg.x, 0.0, gg.y));
	NORMAL = normalize(mat3(VIEW_MATRIX) * nw);
	float tom = 0.13 + 0.05 * (texture(manchas, p / 23.0).r - 0.5) + 0.05 * (texture(manchas, q / 1.9).r - 0.5);
	ALBEDO = vec3(1.0, 0.975, 0.94) * tom * (1.0 - 0.45 * smoothstep(0.0005, 0.006, s));
	ROUGHNESS = 1.0; SPECULAR = 0.05;
}

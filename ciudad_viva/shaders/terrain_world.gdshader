shader_type canvas_item;

uniform sampler2D detail_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D water_mask_tex : filter_linear;
uniform sampler2D water_tex : repeat_enable, filter_linear_mipmap;

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	// Doble escala de microdetalle organico para nitidez a cualquier nivel de zoom
	float d1 = texture(detail_tex, UV * 34.0).r;
	float d2 = texture(detail_tex, UV * 92.0).r;
	float d = mix(d1, d2, 0.42);
	float wmask = texture(water_mask_tex, UV).r;

	vec3 land = clamp(base.rgb * (0.90 + 0.20 * d), 0.0, 1.0);

	// Oleaje suave animado sobre el oceano + espuma viva cerca de la orilla
	vec2 wuv1 = UV * 26.0 + vec2(TIME * 0.015, TIME * 0.009);
	vec2 wuv2 = UV * 17.0 - vec2(TIME * 0.011, -TIME * 0.013);
	vec3 w1 = texture(water_tex, wuv1).rgb;
	vec3 w2 = texture(water_tex, wuv2).rgb;
	vec3 sea = mix(base.rgb, (w1 + w2) * 0.5, 0.40);
	float shore_band = smoothstep(0.04, 0.22, wmask) * (1.0 - smoothstep(0.35, 0.72, wmask));
	float shimmer = smoothstep(0.56, 0.82, 0.5 + 0.5 * sin(TIME * 1.4 + UV.y * 120.0 + d1 * 6.0));
	sea = mix(sea, vec3(0.92, 0.97, 1.0), shore_band * shimmer * 0.16);

	float ocean_t = smoothstep(0.08, 0.85, wmask);
	// Desvanecimiento suave en los 4 bordes exteriores del poligono sobre el oceano de fondo
	float edge_e = smoothstep(0.88, 0.985, UV.x);
	float edge_w = 1.0 - smoothstep(0.015, 0.09, UV.x);
	float edge_n = 1.0 - smoothstep(0.015, 0.09, UV.y);
	float edge_s = smoothstep(0.91, 0.985, UV.y);
	float border_fade = 1.0 - max(max(edge_e, edge_w), max(edge_n, edge_s)) * ocean_t;

	COLOR = vec4(mix(land, sea, ocean_t), base.a * border_fade);
}

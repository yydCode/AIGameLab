shader_type canvas_item;

// Keeps LPC characters readable while bringing their palette closer to the office scene.
uniform float saturation : hint_range(0.65, 1.0) = 0.88;
uniform float outline_softness : hint_range(0.0, 0.35) = 0.14;
uniform vec4 tint : source_color = vec4(1.0, 0.98, 0.94, 1.0);

void fragment() {
	vec4 source = texture(TEXTURE, UV);
	float luminance = dot(source.rgb, vec3(0.299, 0.587, 0.114));
	vec3 softened = mix(vec3(luminance), source.rgb, saturation);
	float dark_edge = 1.0 - smoothstep(0.02, 0.22, luminance);
	softened = mix(softened, softened + vec3(0.035, 0.03, 0.02), dark_edge * outline_softness);
	vec4 adjusted = vec4(softened, source.a) * tint;
	COLOR = mix(adjusted, source, step(source.a, 0.001));
}

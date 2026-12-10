"""Procedural night/dawn sky: gradient, stars, moon and mountain silhouettes."""

SKY_VERT = """
#version 330 core
in vec2 in_pos;
in vec2 in_uv;
uniform mat4 u_inv_view_proj;
out vec3 v_dir;
void main() {
    vec4 far = u_inv_view_proj * vec4(in_pos, 1.0, 1.0);
    v_dir = far.xyz / far.w;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

SKY_FRAG = """
#version 330 core
in vec3 v_dir;
uniform vec3 u_horizon;
uniform vec3 u_zenith;
uniform vec3 u_moon_dir;
uniform vec3 u_moon_col;
uniform float u_stars;
uniform float u_time;
out vec4 f_color;

float hash(vec3 p) {
    return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}

float noise(float x, float seed) {
    float i = floor(x);
    float f = fract(x);
    float a = hash(vec3(i, seed, 0.0));
    float b = hash(vec3(i + 1.0, seed, 0.0));
    return mix(a, b, f * f * (3.0 - 2.0 * f));
}

// Periodic ridge line over the azimuth, so there is no seam behind the camera.
float ridge(float az, float freq, float seed) {
    float t = (az / 6.28318 + 0.5);
    float h = noise(t * freq, seed) * 0.65 + noise(t * freq * 3.0, seed + 7.0) * 0.35;
    float h0 = noise(0.0, seed) * 0.65 + noise(0.0, seed + 7.0) * 0.35;
    return mix(h, h0, smoothstep(0.95, 1.0, t));
}

void main() {
    vec3 d = normalize(v_dir);
    float up = clamp(d.y, 0.0, 1.0);
    vec3 col = mix(u_horizon, u_zenith, pow(up, 0.55));

    vec3 cell = floor(d * 190.0);
    float star = step(0.9965, hash(cell));
    float twinkle = 0.65 + 0.35 * sin(u_time * 2.0 + hash(cell + 3.0) * 40.0);
    col += vec3(0.9, 0.93, 1.0) * star * twinkle * smoothstep(0.08, 0.35, d.y) * u_stars;

    float m = dot(d, normalize(u_moon_dir));
    float disc = smoothstep(0.99905, 0.99935, m);
    float crater = noise(d.x * 140.0, 3.0) * noise(d.y * 140.0, 5.0);
    col = mix(col, u_moon_col * (1.25 - crater * 0.35), disc);
    col += u_moon_col * (pow(max(m, 0.0), 600.0) * 0.35 + pow(max(m, 0.0), 40.0) * 0.12);

    float az = atan(d.x, d.z);
    float far_h = 0.07 + 0.17 * ridge(az, 11.0, 1.0);
    float near_h = 0.03 + 0.11 * ridge(az, 23.0, 2.0);
    col = mix(col, mix(u_horizon, u_zenith, 0.45) * 0.72, smoothstep(far_h + 0.004, far_h, d.y));
    col = mix(col, u_horizon * 0.55, smoothstep(near_h + 0.004, near_h, d.y));
    col = mix(u_horizon, col, smoothstep(-0.01, 0.035, d.y));
    f_color = vec4(col, 1.0);
}
"""

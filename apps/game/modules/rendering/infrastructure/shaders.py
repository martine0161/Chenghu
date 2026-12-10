"""GLSL for lit scene geometry, the shadow map pass and the procedural character rig."""

# Skeleton-free animation: the character meshes are authored in A-pose with no bones,
# so limbs are selected by their position in model space and rotated around a joint.
RIG_GLSL = """
uniform int u_rig;
uniform float u_height;
uniform float u_walk;
uniform float u_phase;
uniform float u_gesture;
uniform float u_anim_time;

mat3 rot_x(float a) {
    float c = cos(a), s = sin(a);
    return mat3(1.0, 0.0, 0.0, 0.0, c, s, 0.0, -s, c);
}

mat3 rot_z(float a) {
    float c = cos(a), s = sin(a);
    return mat3(c, s, 0.0, -s, c, 0.0, 0.0, 0.0, 1.0);
}

void apply_rig(inout vec3 p, inout vec3 n) {
    if (u_rig == 0) return;
    if (u_rig == 2) {
        // Four-legged gallop: front and hind pairs swing in opposite phase.
        float low = 1.0 - smoothstep(0.30, 0.55, p.y / u_height);
        if (low > 0.001) {
            bool front = p.z > 0.0;
            float lag = (front ? 0.0 : 3.14159) + (p.x < 0.0 ? 0.0 : 0.6);
            vec3 joint = vec3(p.x, 0.55 * u_height, front ? 0.32 * u_height : -0.38 * u_height);
            // Only vertices near a leg swing, so the tail and head stay put.
            float near_leg = 1.0 - smoothstep(0.30, 0.60, abs(p.z - joint.z) / u_height);
            mat3 r = rot_x(sin(u_phase + lag) * 0.65 * u_walk * low * near_leg);
            p = joint + r * (p - joint);
            n = r * n;
        }
        return;
    }
    float H = u_height;
    float h = p.y / H;
    float side = p.x < 0.0 ? -1.0 : 1.0;
    float ax = abs(p.x) / H;

    float arm = smoothstep(0.095, 0.135, ax)
        * smoothstep(0.33, 0.40, h) * (1.0 - smoothstep(0.80, 0.85, h));
    float leg = (1.0 - smoothstep(0.38, 0.50, h)) * (1.0 - arm);

    if (arm > 0.001) {
        vec3 shoulder = vec3(side * 0.11 * H, 0.765 * H, 0.0);
        float drop = -side * 0.50;
        float swing = -side * sin(u_phase) * 0.55 * u_walk
            + sin(u_anim_time * 1.6 + side) * 0.035;
        if (side > 0.0) {
            swing -= u_gesture * (0.80 + 0.22 * sin(u_anim_time * 6.5));
        }
        mat3 r = rot_x(swing * arm) * rot_z(drop * arm);
        p = shoulder + r * (p - shoulder);
        n = r * n;
    }
    if (leg > 0.001) {
        vec3 hip = vec3(p.x, 0.49 * H, 0.0);
        mat3 r = rot_x(side * sin(u_phase) * 0.45 * u_walk * leg);
        p = hip + r * (p - hip);
        n = r * n;
    }
    float chest = smoothstep(0.55, 0.65, h) * (1.0 - smoothstep(0.74, 0.82, h));
    p.z *= 1.0 + 0.035 * sin(u_anim_time * 2.1) * chest;
}
"""

SCENE_VERT = (
    """
#version 330 core
in vec3 in_pos;
in vec3 in_norm;
in vec2 in_uv;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;
"""
    + RIG_GLSL
    + """
out vec3 v_world_pos;
out vec3 v_normal;
out vec2 v_uv;
out float v_height;
out float v_reach;

void main() {
    v_height = in_pos.y;
    v_reach = abs(in_pos.x);
    vec3 p = in_pos;
    vec3 n = in_norm;
    apply_rig(p, n);
    vec4 wp = u_model * vec4(p, 1.0);
    v_world_pos = wp.xyz;
    // Normal matrix: keeps normals perpendicular even under non-uniform scale.
    v_normal = normalize(transpose(inverse(mat3(u_model))) * n);
    v_uv = in_uv;
    gl_Position = u_proj * u_view * wp;
}
"""
)

SHADOW_VERT = (
    """
#version 330 core
in vec3 in_pos;
uniform mat4 u_model;
uniform mat4 u_light_vp;
"""
    + RIG_GLSL
    + """
void main() {
    vec3 p = in_pos;
    vec3 n = vec3(0.0, 1.0, 0.0);
    apply_rig(p, n);
    gl_Position = u_light_vp * u_model * vec4(p, 1.0);
}
"""
)

SHADOW_FRAG = """
#version 330 core
void main() {}
"""

MAX_BLOBS = 40

SCENE_FRAG = """
#version 330 core
in vec3 v_world_pos;
in vec3 v_normal;
in vec2 v_uv;
in float v_height;
in float v_reach;
// Clothing dye: colour and strength, applied below the neck and short of the hands.
uniform vec4 u_dye;
uniform float u_dye_top;
uniform float u_dye_reach;

uniform sampler2D u_tex;
uniform int u_has_tex;
uniform vec4 u_base_color;
uniform vec3 u_cam_pos;
uniform vec3 u_fog_color;
uniform float u_fog_density;
uniform vec3 u_ambient_sky;
uniform vec3 u_ambient_ground;
uniform vec3 u_sun_dir;
uniform vec3 u_sun_col;
uniform vec3 u_light_pos[3];
uniform vec3 u_light_col[3];
uniform float u_emissive;
uniform vec3 u_rim_color;
uniform float u_rim_power;
uniform float u_uv_scale;
uniform sampler2D u_shadow_map;
uniform mat4 u_light_vp;
uniform vec3 u_blobs[40];
uniform int u_blob_count;
uniform int u_shadows_on;
uniform int u_lights_on;
uniform int u_fog_on;
uniform int u_wet;
uniform int u_clip_floor;
uniform sampler2D u_reflection;
uniform vec2 u_screen;

out vec4 f_color;

float hash21(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float value_noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
               mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Planar reflection: the scene rendered from a camera mirrored under the floor is
// sampled at the same screen position, rippled a little and weighted by Fresnel.
vec3 wet_ground(vec3 dry, vec3 V) {
    vec2 world = v_world_pos.xz;
    float puddle = smoothstep(0.46, 0.66, value_noise(world * 0.34) * 0.7 + value_noise(world * 1.1) * 0.3);
    vec2 ripple = vec2(value_noise(world * 5.0), value_noise(world * 5.0 + 17.0)) - 0.5;
    vec2 uv = gl_FragCoord.xy / u_screen + ripple * mix(0.022, 0.004, puddle);
    vec3 mirrored = texture(u_reflection, clamp(uv, 0.001, 0.999)).rgb;
    float fresnel = 0.05 + 0.95 * pow(1.0 - clamp(V.y, 0.0, 1.0), 4.0);
    float strength = mix(0.10, 0.85, puddle) * clamp(0.28 + fresnel, 0.0, 1.0);
    return mix(dry * mix(1.0, 0.62, puddle), mirrored, strength);
}

// 1.0 = fully lit by the moon, 0.0 = fully occluded. 3x3 percentage-closer filtering.
float moon_visibility(vec3 N, vec3 L) {
    vec4 lp = u_light_vp * vec4(v_world_pos + N * 0.06, 1.0);
    vec3 c = lp.xyz / lp.w * 0.5 + 0.5;
    if (c.x <= 0.0 || c.x >= 1.0 || c.y <= 0.0 || c.y >= 1.0 || c.z >= 1.0) return 1.0;
    float bias = max(0.0022 * (1.0 - dot(N, L)), 0.0006);
    vec2 texel = 1.0 / vec2(textureSize(u_shadow_map, 0));
    float lit = 0.0;
    for (int x = -1; x <= 1; x++) {
        for (int y = -1; y <= 1; y++) {
            float depth = texture(u_shadow_map, c.xy + vec2(x, y) * texel * 1.4).r;
            lit += c.z - bias <= depth ? 1.0 : 0.0;
        }
    }
    return lit / 9.0;
}

// Soft ambient-occlusion discs that visually anchor characters and props to the floor.
float contact_shadow() {
    if (v_world_pos.y > 0.08) return 1.0;
    float shade = 1.0;
    for (int i = 0; i < u_blob_count; i++) {
        float d = length(v_world_pos.xz - u_blobs[i].xy) / u_blobs[i].z;
        shade *= 1.0 - 0.62 * (1.0 - smoothstep(0.25, 1.0, d));
    }
    return shade;
}

void main() {
    // The reflection pass must not see anything below the mirror plane.
    if (u_clip_floor == 1 && v_world_pos.y < -0.01) discard;
    vec4 tex_col = u_has_tex == 1 ? texture(u_tex, v_uv * u_uv_scale) : vec4(1.0);
    vec3 albedo = tex_col.rgb * u_base_color.rgb;
    if (u_dye.a > 0.0 && v_height < u_dye_top && v_reach < u_dye_reach) {
        // Keep the folds of the texture, swap its colour.
        float shade = dot(albedo, vec3(0.299, 0.587, 0.114));
        albedo = mix(albedo, u_dye.rgb * (0.35 + 1.3 * shade), u_dye.a);
    }
    float alpha = tex_col.a * u_base_color.a;
    if (alpha < 0.05) discard;

    vec3 N = normalize(v_normal);
    vec3 V = normalize(u_cam_pos - v_world_pos);
    vec3 L_sun = normalize(u_sun_dir);

    // Hemisphere ambient + shadowed directional moonlight/dawn
    float hemi = clamp(N.y * 0.5 + 0.5, 0.0, 1.0);
    float visibility = u_shadows_on == 1 ? moon_visibility(N, L_sun) : 1.0;
    vec3 lighting = mix(u_ambient_ground, u_ambient_sky, hemi) * mix(0.72, 1.0, visibility);
    lighting += u_sun_col * max(dot(N, L_sun), 0.0) * visibility;

    // 3 attenuated lantern point lights with Blinn-Phong specular
    for (int i = 0; i < 3 * u_lights_on; i++) {
        vec3 to_l = u_light_pos[i] - v_world_pos;
        float dist = length(to_l);
        vec3 L = to_l / max(dist, 0.001);
        float atten = 1.0 / (1.0 + 0.07 * dist + 0.018 * dist * dist);
        float diff = max(dot(N, L), 0.0);
        vec3 H = normalize(L + V);
        // A light behind the surface cannot make it shine.
        float spec = diff > 0.0 ? pow(max(dot(N, H), 0.0), 28.0) * 0.35 : 0.0;
        lighting += u_light_col[i] * (diff + spec) * atten * 1.15;
    }

    // Warm glow pooled under each lantern garland
    float rows[6] = float[](11.0, 3.0, -4.5, -11.0, -18.0, -22.5);
    for (int i = 0; i < 6 * u_lights_on; i++) {
        vec3 to_g = vec3(clamp(v_world_pos.x, -4.0, 4.0), 4.2, rows[i]) - v_world_pos;
        float d2 = dot(to_g, to_g);
        lighting += vec3(1.0, 0.45, 0.20) * max(dot(N, normalize(to_g)), 0.0) * 1.9 / (1.0 + d2 * 0.22);
    }

    // Subtle player torchlight so foreground is always legible
    float cdist = length(u_cam_pos - v_world_pos);
    float catten = 1.0 / (1.0 + 0.14 * cdist + 0.03 * cdist * cdist);
    lighting += vec3(0.28, 0.27, 0.25) * max(dot(N, V), 0.0) * catten;

    float contact = u_shadows_on == 1 ? contact_shadow() : 1.0;
    vec3 lit = albedo * lighting * contact + albedo * u_emissive;
    if (u_wet == 1) lit = wet_ground(lit, V);

    // Fresnel rim lighting for Fear Vision auras & Spectral Tiger
    if (u_rim_power > 0.0) {
        float rim = pow(1.0 - max(dot(N, V), 0.0), u_rim_power);
        lit += u_rim_color * rim * 1.65;
    }

    // Exponential squared atmospheric fog
    float fog_factor = u_fog_on == 1 ? clamp(exp(-pow(cdist * u_fog_density, 2.0)), 0.0, 1.0) : 1.0;
    f_color = vec4(mix(u_fog_color, lit, fog_factor), alpha);
}
"""

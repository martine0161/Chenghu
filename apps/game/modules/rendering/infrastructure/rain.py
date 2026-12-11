"""A very light drizzle: thin streaks that fall in a box around the camera."""

from __future__ import annotations

import numpy as np

DROPS = 420
# Width, height and depth of the box that follows the player.
BOX = (18.0, 9.0, 18.0)
STREAK = 0.32

RAIN_VERT = """
#version 330 core
in vec3 in_seed;
in float in_tail;
uniform mat4 u_view;
uniform mat4 u_proj;
uniform vec3 u_cam;
uniform vec3 u_box;
uniform float u_time;
uniform float u_streak;
out float v_alpha;
void main() {
    // Drops stay fixed in the world and wrap around as the player walks.
    vec3 p;
    p.xz = u_cam.xz + mod(in_seed.xz * u_box.xz - u_cam.xz, u_box.xz) - u_box.xz * 0.5;
    float speed = 7.0 + 3.0 * fract(in_seed.x * 13.7);
    p.y = mod(in_seed.y * u_box.y - u_time * speed, u_box.y);
    p.y += in_tail * u_streak;
    p.x -= in_tail * u_streak * 0.08;
    gl_Position = u_proj * u_view * vec4(p, 1.0);
    // The tail fades, and drops right in front of the eyes are faint.
    v_alpha = (1.0 - in_tail) * smoothstep(0.6, 2.5, distance(p, u_cam));
}
"""

RAIN_FRAG = """
#version 330 core
in float v_alpha;
out vec4 f_color;
void main() {
    f_color = vec4(0.72, 0.80, 0.95, v_alpha * 0.38);
}
"""


def rain_vertices(drops: int = DROPS, seed: int = 11) -> np.ndarray:
    """Two vertices per drop: (seed x, y, z, 0 at the head or 1 at the tail)."""
    seeds = np.random.default_rng(seed).random((drops, 3))
    ends = np.repeat(seeds, 2, axis=0)
    tail = np.tile((0.0, 1.0), drops)[:, None]
    return np.hstack([ends, tail]).astype(np.float32)

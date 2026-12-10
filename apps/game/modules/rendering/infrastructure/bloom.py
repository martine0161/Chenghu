"""Multi-pass bloom: bright areas are blurred down a mip chain and added back up."""

from __future__ import annotations

import moderngl
import numpy as np

_VERT = """
#version 330 core
in vec2 in_pos;
in vec2 in_uv;
out vec2 v_uv;
void main() {
    v_uv = in_uv;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

# 4-tap box filter. The first level also keeps only what is bright, measured on the
# strongest channel so that saturated red lanterns glow as much as white windows.
_DOWN = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_src;
uniform vec2 u_texel;
uniform float u_threshold;
out vec4 f_color;
void main() {
    vec3 c = texture(u_src, v_uv + u_texel * vec2(-1.0, -1.0)).rgb
           + texture(u_src, v_uv + u_texel * vec2( 1.0, -1.0)).rgb
           + texture(u_src, v_uv + u_texel * vec2(-1.0,  1.0)).rgb
           + texture(u_src, v_uv + u_texel * vec2( 1.0,  1.0)).rgb;
    c *= 0.25;
    if (u_threshold > 0.0) {
        float peak = max(c.r, max(c.g, c.b));
        c *= max(peak - u_threshold, 0.0) / max(peak, 0.0001);
    }
    f_color = vec4(c, 1.0);
}
"""

# 3x3 tent filter, blended additively onto the next larger level.
_UP = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_src;
uniform vec2 u_texel;
out vec4 f_color;
void main() {
    vec3 c = vec3(0.0);
    for (int x = -1; x <= 1; x++) {
        for (int y = -1; y <= 1; y++) {
            float w = (2.0 - abs(float(x))) * (2.0 - abs(float(y)));
            c += texture(u_src, v_uv + u_texel * vec2(x, y)).rgb * w;
        }
    }
    f_color = vec4(c / 16.0, 1.0);
}
"""

THRESHOLD = 0.82
LEVELS = 5


class BloomChain:
    def __init__(self, ctx: moderngl.Context, width: int, height: int) -> None:
        self._ctx = ctx
        quad = np.asarray(
            [-1, -1, 0, 0, 1, -1, 1, 0, 1, 1, 1, 1, -1, -1, 0, 0, 1, 1, 1, 1, -1, 1, 0, 1],
            dtype=np.float32,
        )
        vbo = ctx.buffer(quad.tobytes())
        self._down = ctx.program(vertex_shader=_VERT, fragment_shader=_DOWN)
        self._up = ctx.program(vertex_shader=_VERT, fragment_shader=_UP)
        self._down_vao = ctx.vertex_array(self._down, [(vbo, "2f 2f", "in_pos", "in_uv")])
        self._up_vao = ctx.vertex_array(self._up, [(vbo, "2f 2f", "in_pos", "in_uv")])
        self._levels: list[tuple[moderngl.Texture, moderngl.Framebuffer]] = []
        for level in range(1, LEVELS + 1):
            size = (max(1, width >> level), max(1, height >> level))
            texture = ctx.texture(size, 4, dtype="f2")
            texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
            texture.repeat_x = False
            texture.repeat_y = False
            self._levels.append((texture, ctx.framebuffer([texture])))

    def render(self, scene: moderngl.Texture) -> moderngl.Texture:
        """Return the half-resolution glow of `scene`. Expects depth testing disabled."""
        source = scene
        self._ctx.disable(moderngl.BLEND)
        for index, (texture, fbo) in enumerate(self._levels):
            fbo.use()
            source.use(0)
            self._down["u_src"].value = 0
            self._down["u_texel"].value = (1.0 / source.width, 1.0 / source.height)
            self._down["u_threshold"].value = THRESHOLD if index == 0 else 0.0
            self._down_vao.render(moderngl.TRIANGLES)
            source = texture

        self._ctx.enable(moderngl.BLEND)
        self._ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        for index in range(LEVELS - 1, 0, -1):
            texture = self._levels[index][0]
            self._levels[index - 1][1].use()
            texture.use(0)
            self._up["u_src"].value = 0
            self._up["u_texel"].value = (1.0 / texture.width, 1.0 / texture.height)
            self._up_vao.render(moderngl.TRIANGLES)
        self._ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        return self._levels[0][0]

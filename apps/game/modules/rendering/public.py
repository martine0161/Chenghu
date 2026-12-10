"""Public API for the rendering module."""

from .infrastructure.glb_loader import GlbMeshPart, load_glb_parts
from .infrastructure.moderngl_renderer import ModernGLStoryRenderer
from .infrastructure.obj_loader import ObjMesh, load_obj, normalize_mesh
from .infrastructure.opengl_renderer import OpenGLStoryRenderer
from .infrastructure.views import TownspersonView

__all__ = [
    "GlbMeshPart",
    "ModernGLStoryRenderer",
    "ObjMesh",
    "OpenGLStoryRenderer",
    "TownspersonView",
    "load_glb_parts",
    "load_obj",
    "normalize_mesh",
]

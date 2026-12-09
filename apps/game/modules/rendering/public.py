"""Public API for the rendering module."""

from .infrastructure.obj_loader import ObjMesh, load_obj, normalize_mesh
from .infrastructure.opengl_renderer import OpenGLStoryRenderer

__all__ = ["ObjMesh", "OpenGLStoryRenderer", "load_obj", "normalize_mesh"]

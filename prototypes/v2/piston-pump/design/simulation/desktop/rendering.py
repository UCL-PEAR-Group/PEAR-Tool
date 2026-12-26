"""Software 3D inspection for Qt Quick. Projection never drives a solver."""
import ctypes as C
from functools import lru_cache
import math
from pathlib import Path
import sys

from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

from cad import FEATURE_KEYS

LIBRARY = Path(__file__).resolve().parent.parent / "build" / (
    "assembly.dll" if sys.platform == "win32" else "assembly.so")
KEYS = ("bore_mm", "rod_mm", "length_mm", "plunger_mm", "design_stroke_mm", *FEATURE_KEYS)


def dimensions_key(case, features):
    dims = {**case, **features}
    return ",".join(str(float(dims[k])) for k in KEYS)


@lru_cache(maxsize=1)
def renderer():
    library = C.CDLL(str(LIBRARY))
    view = [C.c_int, C.c_int, C.POINTER(C.c_double),
            C.c_double, C.c_double, C.c_double, C.c_double, C.c_int]
    library.pear_render_selection.argtypes = [C.c_void_p, *view, C.c_int]
    library.pear_render_selection.restype = C.c_int
    library.pear_pick.argtypes = [*view, C.c_int, C.c_int]
    library.pear_pick.restype = C.c_int
    return library


def _view(key, width, height, z, yaw, pitch, zoom, mode):
    dims = [float(v) for v in key.split(",")]
    if (len(dims) != len(KEYS) or not all(math.isfinite(v) for v in (*dims,z,yaw,pitch,zoom))
            or zoom <= 0 or not 0 <= mode <= 3 or not 0 < width <= 3072 or not 0 < height <= 2048):
        raise ValueError("Invalid assembly view")
    return width, height, (C.c_double * len(dims))(*dims), z, yaw, pitch, zoom, mode


def pick(key, width, height, z, yaw, pitch, zoom, mode, x, y):
    """Visible component at a frame pixel, measured from the top left. Zero is background."""
    view = _view(key, width, height, z, yaw, pitch, zoom, mode)
    if not (0 <= x < width and 0 <= y < height):
        return 0
    part = renderer().pear_pick(*view, int(x), int(y))
    if part < 0:
        raise ValueError("Invalid assembly geometry")
    return part


def render(key, width, height, z, yaw, pitch, zoom, mode, selected=0):
    view = _view(key, width, height, z, yaw, pitch, zoom, mode)
    if not 0 <= selected <= 5:
        raise ValueError("Unknown assembly component")
    image = QImage(width, height, QImage.Format_RGBA8888)
    buffer = (C.c_ubyte * image.sizeInBytes()).from_buffer(image.bits())
    if renderer().pear_render_selection(buffer, *view, selected):
        raise ValueError("Invalid assembly geometry")
    return image


class AssemblyProvider(QQuickImageProvider):
    """Immutable geometry and pose travel in each request, never across QObject threads."""
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, identifier, size, requested_size):
        try:
            key, w, h, z, yaw, pitch, zoom, mode, *selection = identifier.split("/", 8)
            image = render(key, int(w), int(h), float(z), float(yaw), float(pitch), float(zoom),
                           int(mode), int(selection[0]) if selection else 0)
        except (ValueError, OSError, AttributeError):
            return QImage()  # Qt reports Image.Error and the view explains how to rebuild.
        size.setWidth(image.width())
        size.setHeight(image.height())
        return image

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
    draw = library.pear_render
    draw.argtypes = [C.c_void_p, C.c_int, C.c_int, C.POINTER(C.c_double),
                     C.c_double, C.c_double, C.c_double, C.c_double, C.c_int]
    draw.restype = C.c_int
    return draw


def render(key, width, height, z, yaw, pitch, zoom, mode):
    dims = [float(v) for v in key.split(",")]
    if (len(dims) != len(KEYS) or not all(math.isfinite(v) for v in (*dims,z,yaw,pitch,zoom))
            or not 0 <= mode <= 3 or not 0 < width <= 3072 or not 0 < height <= 2048):
        raise ValueError("Invalid assembly view")
    image = QImage(width, height, QImage.Format_RGBA8888)
    buffer = (C.c_ubyte * image.sizeInBytes()).from_buffer(image.bits())
    parameters = (C.c_double * len(dims))(*dims)
    if renderer()(buffer, width, height, parameters, z, yaw, pitch, zoom, mode):
        raise ValueError("Invalid assembly geometry")
    return image


class AssemblyProvider(QQuickImageProvider):
    """Immutable geometry and pose travel in each request, never across QObject threads."""
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, identifier, size, requested_size):
        try:
            key, w, h, z, yaw, pitch, zoom, mode = identifier.split("/")
            image = render(key, int(w), int(h), float(z), float(yaw), float(pitch), float(zoom), int(mode))
        except (ValueError, OSError, AttributeError):
            return QImage()  # Qt reports Image.Error and the view explains how to rebuild.
        size.setWidth(image.width())
        size.setHeight(image.height())
        return image

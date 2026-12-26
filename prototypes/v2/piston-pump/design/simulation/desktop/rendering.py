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
    doubles = C.POINTER(C.c_double)
    view = [C.c_int, C.c_int, doubles, C.c_double, C.c_double, C.c_int, doubles]
    library.pear_frame.argtypes = [C.c_void_p, *view, C.c_int]
    library.pear_frame.restype = C.c_int
    library.pear_inspect.argtypes = [*view, C.c_int, C.c_int, doubles]
    library.pear_inspect.restype = C.c_int
    return library


def _view(key, width, height, z, yaw, pitch, zoom, mode, camera):
    dims = [float(v) for v in key.split(",")]
    if (len(dims) != len(KEYS) or not all(math.isfinite(v) for v in (*dims,z,yaw,pitch,zoom))
            or zoom <= 0 or not 0 <= mode <= 3 or not 0 < width <= 3072 or not 0 < height <= 2048):
        raise ValueError("Invalid assembly view")
    if camera is None:
        # Standard two-angle projection for static views and regression tests.
        a, b = math.radians(yaw), math.radians(pitch)
        camera = (0, 0, 0, 0, -math.sin(a), math.cos(a), math.cos(b),
                  -math.sin(b)*math.cos(a), -math.sin(b)*math.sin(a), 0, 0, 0, 0)
    if len(camera) != 13 or not all(map(math.isfinite, camera)):
        raise ValueError("Invalid camera")
    right, up = camera[3:6], camera[6:9]
    if (abs(math.hypot(*right)-1) > 1e-5 or abs(math.hypot(*up)-1) > 1e-5
            or abs(sum(a*b for a, b in zip(right, up))) > 1e-5):
        raise ValueError("Invalid camera axes")
    return width, height, (C.c_double * len(dims))(*dims), z, zoom, mode, (C.c_double * 13)(*camera)


def inspect(key, width, height, z, yaw, pitch, zoom, mode, x, y, camera=None):
    """World-space target, unzoomed frame height and frontmost surface [mm]."""
    view = _view(key, width, height, z, yaw, pitch, zoom, mode, camera)
    out = (C.c_double * 7)()
    part = renderer().pear_inspect(*view, int(x), int(y), out)
    if part < 0:
        raise ValueError("Invalid assembly geometry")
    return dict(part=part, target=out[:3], span=out[3], point=out[4:] if part else [])


def pick(key, width, height, z, yaw, pitch, zoom, mode, x, y, camera=None):
    """Visible component at a frame pixel, measured from the top left. Zero is background."""
    if not (0 <= x < width and 0 <= y < height):
        return 0
    return inspect(key, width, height, z, yaw, pitch, zoom, mode, x, y, camera)["part"]


def render(key, width, height, z, yaw, pitch, zoom, mode, selected=0, camera=None):
    view = _view(key, width, height, z, yaw, pitch, zoom, mode, camera)
    if not 0 <= selected <= 5:
        raise ValueError("Unknown assembly component")
    image = QImage(width, height, QImage.Format_RGBA8888)
    buffer = (C.c_ubyte * image.sizeInBytes()).from_buffer(image.bits())
    if renderer().pear_frame(buffer, *view, selected):
        raise ValueError("Invalid assembly geometry")
    return image


def decode(identifier):
    """The rendering and picking paths share one immutable frame description."""
    key, w, h, z, zoom, mode, selected, camera = identifier.split("/")
    return (key, int(w), int(h), float(z), 0, 0, float(zoom), int(mode)), int(selected), [
        float(v) for v in camera.split(",")]


class AssemblyProvider(QQuickImageProvider):
    """Immutable geometry and pose travel in each request, never across QObject threads."""
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, identifier, size, requested_size):
        try:
            args, selected, camera = decode(identifier)
            image = render(*args, selected, camera)
        except (ValueError, OSError, AttributeError):
            return QImage()  # Qt reports Image.Error and the view explains how to rebuild.
        size.setWidth(image.width())
        size.setHeight(image.height())
        return image

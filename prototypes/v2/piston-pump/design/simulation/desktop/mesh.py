"""CPU preview of imported STEP solids in the placement and units of the CAD reader.

The worker alone tessellates CadQuery shapes. Each .npy is an array of triangles
with three corners, each storing XYZ in world mm and its outward display normal.
Machining dimensions and volumes always come from the original solid.
"""
import ctypes as C
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import math
from pathlib import Path
from secrets import token_hex
import sys
from threading import Lock
import warnings

import numpy as np
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider


LIBRARY = Path(__file__).resolve().parent.parent / "build" / (
    "mesh.dll" if sys.platform == "win32" else "mesh.so")
MAX_TRIANGLES = 500_000
MAX_BYTES = MAX_TRIANGLES * 3 * 6 * 8 + 16384


def tessellate(shape, path):
    """Write one display mesh without flattening assembly placement or shifting its datum."""
    # CadQuery's tolerance is relative to edge size. Angular deflection is in radians.
    points, cells = shape.tessellate(0.002, 0.07)
    if not cells or len(cells) > MAX_TRIANGLES:
        raise ValueError(f"Preview needs between 1 and {MAX_TRIANGLES:,} triangles per solid")
    xyz = np.array([p.toTuple() for p in points], dtype=np.float64)
    indices = np.asarray(cells, dtype=np.intp)
    if not np.isfinite(xyz).all() or np.any(indices < 0) or np.any(indices >= len(xyz)):
        raise ValueError("Invalid STEP triangulation")
    # Vertices are shared within each CAD face. Averaging its triangle normals
    # smooths curved surfaces without softening the boundaries of adjacent faces.
    a, b, c = (xyz[i] for i in indices.T)
    area = np.cross(b-a, c-a)
    keep = np.any(area != 0, axis=1)
    if not np.any(keep):
        raise ValueError("The preview contains no non-degenerate triangles")
    normals = np.zeros_like(xyz)
    for i in indices.T:
        np.add.at(normals, i, area)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    np.divide(normals, lengths, out=normals, where=lengths > 0)
    mesh = np.column_stack((xyz, normals))[indices[keep]]
    if not np.isfinite(mesh).all():
        raise ValueError("Invalid STEP display normals")
    with Path(path).open("xb") as stream:
        np.save(stream, mesh, allow_pickle=False)
    return len(mesh)


def _load(path, digest):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Invalid preview cache")
    data = path.read_bytes()
    if digest is not None and sha256(data).hexdigest() != digest:
        raise ValueError("The preview cache has changed")
    if not data.startswith(b"\x93NUMPY"):
        raise ValueError("Expected a NumPy preview mesh")
    mesh = np.load(BytesIO(data), allow_pickle=False)
    if (not isinstance(mesh, np.ndarray) or mesh.dtype != np.float64 or mesh.shape[1:] != (3, 6)
            or not 0 < len(mesh) <= MAX_TRIANGLES or not mesh.flags.c_contiguous
            or not np.isfinite(mesh).all() or np.max(np.abs(mesh)) > 1e15):
        raise ValueError("Invalid preview mesh")
    mesh.flags.writeable = False
    return mesh


@lru_cache(maxsize=1)
def _renderer():
    library = C.CDLL(str(LIBRARY))
    doubles = C.POINTER(C.c_double)
    # Older renderers accept the same pointer and read its first 7 or 16 doubles.
    draw = getattr(library, "pear_mesh_access", None)
    if draw is None:
        draw = getattr(library, "pear_mesh_overlay", None)
        missing = "Tool and fixture outlines" if draw else "Tool, fixture, marker and tube outlines"
        warnings.warn(f"{missing} require a new renderer. Close PEAR, run pear.py build and restart.",
                      RuntimeWarning)
        if draw is None:
            draw = library.pear_mesh
    draw.argtypes = [doubles, C.c_int, C.c_int, C.c_int, C.c_double, doubles,
                     doubles, C.c_void_p, C.c_int, C.c_int, doubles]
    draw.restype = C.c_int
    return draw


def _parse(identifier):
    # image://mesh/token/width/height/zoom/rightXYZ,upXYZ,targetXYZ,span/stock[/marker[/access]]
    # A zero span fits the selected part, blank, tool and fixture.
    key, w, h, zoom, camera, stock = identifier.split("/", 5)
    stock, sep, tail = stock.partition("/")
    marker, extra, access = tail.partition("/")
    marker = list(map(float, marker.split(","))) if sep else [0.]
    access = list(map(float, access.split(","))) if extra else [0.]
    w, h, zoom = int(w), int(h), float(zoom)
    camera = list(map(float, camera.split(",")))
    stock = list(map(float, stock.split(",")))
    if (not 0 < w <= 3072 or not 0 < h <= 2048 or not 1e-6 <= zoom <= 100
            or len(camera) != 10 or not all(abs(x) <= 1e15 for x in camera+stock+marker+access)
            or (camera[9] != 0 and camera[9] < 1e-12)):
        raise ValueError("Invalid camera")
    right, up = camera[:3], camera[3:6]
    if (abs(math.hypot(*right)-1) > 1e-5 or abs(math.hypot(*up)-1) > 1e-5
            or abs(sum(a*b for a, b in zip(right, up))) > 1e-5):
        raise ValueError("Invalid camera axes")
    # World mm. Block [1,centreXYZ,sizeXYZ], round [2,centreXYZ,axis,OD,length,optional ID].
    # The marker stores diameters at the negative and positive ends of the chosen axis.
    block = len(stock) == 7 and stock[0] == 1 and min(stock[4:]) > 0
    cylinder = (len(stock) in (7, 8) and stock[0] == 2 and stock[4] in (0, 1, 2)
                and min(stock[5:]) > 0 and (len(stock) == 7 or stock[7] < stock[5]))
    if stock != [0] and not (block or cylinder):
        raise ValueError("Invalid blank")
    if marker != [0] and not (len(marker) == 8 and marker[0] == 1
                              and marker[4] in (0, 1, 2) and min(marker[5:]) > 0):
        raise ValueError("Invalid feature marker")
    # Access [1,tipXYZ,axis,sign,cutterOD,flute,shankOD,projection,holderOD,
    #         holderLength, optional fixtureMinXYZ,fixtureMaxXYZ].
    if access != [0]:
        if (len(access) not in (12, 18) or access[0] != 1 or access[4] not in (0, 1, 2)
                or access[5] not in (-1, 1) or min(access[6:12]) <= 0 or access[7] > access[9]):
            raise ValueError("Invalid tool envelope")
        if len(access) == 18 and any(access[i] >= access[i+3] for i in range(12, 15)):
            raise ValueError("Invalid fixture bounds")
    overlay = (C.c_double * 34)()
    overlay[:len(stock)] = stock
    overlay[8:8+len(marker)] = marker
    overlay[16:16+len(access)] = access
    return key, w, h, zoom, (C.c_double * 10)(*camera), overlay


class MeshProvider(QQuickImageProvider):
    """Opaque URL tokens map to worker outputs. Keep only the last part in memory."""
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._lock = Lock()
        self._files = {}
        self._current = (None, None)

    def register(self, path, digest=None):
        key = token_hex(16)
        with self._lock:
            self._files[key] = (Path(path), digest)
        return key

    def clear(self):
        with self._lock:
            self._files.clear()
            self._current = (None, None)

    def _view(self, identifier):
        key, *params = _parse(identifier)
        with self._lock:
            if key == self._current[0]:
                return self._current[1], params
            source = self._files[key]
        mesh = _load(*source)
        with self._lock:
            if key in self._files:
                self._current = (key, mesh)
        return mesh, params

    def requestImage(self, identifier, size, requested_size):
        try:
            mesh, params = self._view(identifier)
            image = QImage(*params[:2], QImage.Format_RGBA8888)
            pixel = (C.c_ubyte * image.sizeInBytes()).from_buffer(image.bits())
            ptr = mesh.ctypes.data_as(C.POINTER(C.c_double))
            if _renderer()(ptr, len(mesh), *params, pixel, 0, 0, None) < 0:
                return QImage()
        except (ValueError, OSError, AttributeError, KeyError, EOFError, OverflowError):
            return QImage()
        size.setWidth(image.width())
        size.setHeight(image.height())
        return image

    def inspectFrame(self, frame, u, v):
        """Return the same pivot data as the parametric SolidView. Ignore wireframes."""
        if frame.scheme() != "image" or frame.host() != "mesh" or not (0 <= u < 1 and 0 <= v < 1):
            return {}
        try:
            mesh, params = self._view(frame.path().lstrip("/"))
            ptr = mesh.ctypes.data_as(C.POINTER(C.c_double))
            out = (C.c_double * 7)()
            part = _renderer()(ptr, len(mesh), *params, None,
                                         int(u*params[0]), int(v*params[1]), out)
        except (ValueError, OSError, AttributeError, KeyError, EOFError, OverflowError):
            return {}
        if part < 0:
            return {}
        return dict(part=part, target=out[:3], span=out[3], point=out[4:] if part else [])

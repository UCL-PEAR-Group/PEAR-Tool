"""Headless geometry checks against the compiled desktop renderer."""
import json
import unittest

import numpy as np

import cad
import run
from .rendering import dimensions_key, render


class AssemblyRendering(unittest.TestCase):
    def setUp(self):
        self.case = json.loads((run.HERE / "example.json").read_bytes())
        self.features = json.loads((run.HERE / "features.json").read_bytes())
        self.key = dimensions_key(self.case, self.features)
        self.dims = cad.dimensions(self.case, self.features)

    def frame(self, mode, yaw, pitch=0, *, key=None, pose="bdc_mm"):
        image = render(key or self.key, 540, 300, self.dims[pose], yaw, pitch, 1, mode)
        pixels = np.frombuffer(image.constBits(), np.uint8).reshape(300, 540, 4).copy()
        alpha = pixels[:, :, 3]
        self.assertTrue((alpha == 255).any())
        self.assertFalse(alpha[[0, -1]].any() or alpha[:, [0, -1]].any())
        return pixels

    def test_modes_cameras_and_ports(self):
        views = [self.frame(mode, -30, 18) for mode in range(4)]
        rear, cap = self.frame(0, -90), self.frame(0, 90)
        self.assertEqual(len({v.tobytes() for v in [*views, rear, cap]}), 6)
        widened = dimensions_key(self.case, dict(self.features, port_diameter_mm=16))
        self.assertFalse(np.array_equal(cap, self.frame(0, 90, key=widened)))

    def test_side_view_keeps_the_camera_fixed(self):
        # At 1x the barrel OD spans 90% of the height. The leftmost opaque
        # point on the centreline is the tip of the translating rod.
        bdc, tdc = [self.frame(1, 0, pose=p) for p in ("bdc_mm", "tdc_mm")]
        tips = [np.flatnonzero(v[150, :, 3] >= 128)[0] for v in (bdc, tdc)]
        scale = .9 * 300 / self.dims["barrel_od_mm"]
        self.assertAlmostEqual(tips[1] - tips[0], scale * self.case["stroke_mm"], delta=1)
        np.testing.assert_array_equal(bdc[:, :, 3].max(axis=1), tdc[:, :, 3].max(axis=1))

    def test_invalid_view_requests(self):
        args = [self.key, 540, 300, self.dims["bdc_mm"], -30, 18, 1, 1]
        for i, value in [(0, "1,2"), (1, 0), (2, 2049), (3, float("nan")), (6, 0), (7, 4)]:
            with self.subTest(index=i, value=value), self.assertRaises(ValueError):
                render(*args[:i], value, *args[i+1:])

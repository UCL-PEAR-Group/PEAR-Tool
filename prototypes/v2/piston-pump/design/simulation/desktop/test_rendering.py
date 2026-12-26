"""Headless geometry checks against the compiled desktop renderer."""
import json
import unittest

import numpy as np

import cad
import run
from .rendering import dimensions_key, pick, render


class AssemblyRendering(unittest.TestCase):
    def setUp(self):
        self.case = json.loads((run.HERE / "example.json").read_bytes())
        self.features = json.loads((run.HERE / "features.json").read_bytes())
        self.key = dimensions_key(self.case, self.features)
        self.dims = cad.dimensions(self.case, self.features)

    def frame(self, mode, yaw, pitch=0, *, key=None, pose="bdc_mm", selected=0):
        image = render(key or self.key, 540, 300, self.dims[pose], yaw, pitch, 1, mode, selected)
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
        with self.assertRaises(ValueError):
            render(*args, selected=6)

    def test_selection_uses_visible_surfaces(self):
        def at(x, y, mode=0, yaw=0, pose="bdc_mm"):
            return pick(self.key, 540, 300, self.dims[pose], yaw, 0, 1, mode, x, y)

        # Same pixel, first occluded by the wall and then exposed by the cut.
        self.assertEqual(at(300, 150), 1)
        self.assertEqual([at(x, 150, 1) for x in (293, 300, 318)], [4, 4, 4])
        self.assertEqual(at(300, 150, 1, pose="tdc_mm"), 5)
        # At either end the plunger is visible through the ports. Only the
        # rear plate exposes the rod at the centre.
        for yaw, plate, centre in [(-90, 2, 5), (90, 3, 3)]:
            self.assertEqual(at(270, 150, yaw=yaw), centre)
            self.assertEqual(at(220, 150, yaw=yaw), plate)
            self.assertEqual(at(270, 90, yaw=yaw), 4)
        self.assertEqual(at(-1, 150), 0)
        self.assertEqual(at(0, 0), 0)

    def test_exploded_highlight_matches_pick(self):
        # At BDC each isolated component crosses the horizontal centreline.
        xs = (32, 125, 220, 380, 507)
        parts = [pick(self.key, 540, 300, self.dims["bdc_mm"], 0, 0, 1, 2, x, 150) for x in xs]
        self.assertEqual(parts, [2, 5, 4, 1, 3])
        baseline = self.frame(2, 0)
        for part in parts:
            highlighted = self.frame(2, 0, selected=part)
            np.testing.assert_array_equal(highlighted[:, :, 3], baseline[:, :, 3])
            changed = (highlighted[150, xs] != baseline[150, xs]).any(axis=1)
            self.assertEqual(changed.tolist(), [i == part for i in parts])

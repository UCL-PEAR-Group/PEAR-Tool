"""Headless geometry checks against the compiled desktop renderer."""
import json
import unittest

import numpy as np

import cad
import run
from .rendering import dimensions_key, inspect, pick, render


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

    def test_rolled_camera_hits_the_analytic_surface_after_pan_and_zoom(self):
        w, h, zoom, span = 451, 251, 1.8, 130
        args = self.key, w, h, self.dims["bdc_mm"], 0, 0, zoom, 0
        dx, dy = 37, 19
        x, y = w//2 + dx, h//2 + dy
        radius = self.dims["barrel_od_mm"]/2
        # An off-axis ray through the barrel wall. Rotate across both X poles
        # of the legacy yaw/pitch camera and roll the screen axes about the eye.
        for degrees in (-11, 0, 11, 180, 223):
            with self.subTest(degrees=degrees):
                a, roll = np.radians([degrees, 31])
                eye = np.array([np.cos(a), np.sin(a), 0])
                tangent = np.array([np.sin(a), -np.cos(a), 0])
                axial = np.array([0, 0, 1])
                right = np.cos(roll)*axial + np.sin(roll)*tangent
                up = np.cos(roll)*tangent - np.sin(roll)*axial
                ray = axial*self.case["length_mm"]/2 + 8*tangent
                target = ray - (dx*right - dy*up)*span/(zoom*h)
                camera = (0, 0, 0, *right, *up, *target, span)
                hit = inspect(*args, x, y, camera)
                self.assertEqual(hit["part"], 1)
                self.assertEqual(pick(*args, x, y, camera), hit["part"])
                np.testing.assert_allclose(hit["target"], target)
                self.assertAlmostEqual(hit["span"], span)
                expected = ray + np.sqrt(radius**2 - 8**2)*eye
                np.testing.assert_allclose(hit["point"], expected, atol=1e-10, rtol=0)
                image = render(*args, camera=camera)
                # The same projection puts the silhouette between these rays.
                for offset, part in ((radius - 2, 1), (radius + 2, 0)):
                    step = (offset - 8)*zoom*h/span
                    px = round(x + step*np.dot(tangent, right))
                    py = round(y - step*np.dot(tangent, up))
                    self.assertEqual(pick(*args, px, py, camera), part)
                    self.assertEqual(image.pixelColor(px, py).alpha(), 255 if part else 0)

    def test_drive_is_occluded_by_cap_and_occludes_rod_from_rear(self):
        args = self.key, 451, 251, self.dims["bdc_mm"], 0, 0, 1, 0
        for kind in (1, 2):
            with self.subTest(kind=kind):
                for side, part in ((-1, 3), (1, 6)):
                    # Same axial ray, viewed from opposite ends of the pump.
                    camera = (kind, self.case["stroke_mm"], 0,
                              0, side, 0, 1, 0, 0, 0, 0, 0, 150)
                    hit = inspect(*args, 225, 125, camera)
                    self.assertEqual(hit["part"], part)
                    self.assertEqual(pick(*args, 225, 125, camera), part)
                    pump = inspect(*args, 225, 125, (0, *camera[1:]))
                    if part == 6:
                        self.assertEqual(pump["part"], 5)
                        self.assertLess(hit["point"][2], pump["point"][2])
                    else:
                        self.assertEqual(hit["point"], pump["point"])
                        self.assertAlmostEqual(hit["point"][2], self.case["length_mm"] + self.features["plate_mm"])

    def test_drive_moves_in_a_fixed_frame_through_the_cycle(self):
        w, h = 451, 251
        stroke = self.case["stroke_mm"]
        bdc = self.dims["bdc_mm"]
        tip = bdc - self.case["plunger_mm"]/2 - self.dims["rod_length_mm"]
        for kind in (1, 2):
            with self.subTest(kind=kind):
                frames = []
                for quarter, fraction in enumerate((0, .5, 1, .5, 0)):
                    angle = 2*np.pi*stroke*fraction/12 if kind == 1 else quarter*np.pi/2
                    camera = (kind, stroke, angle, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0)
                    args = self.key, w, h, bdc + stroke*fraction, 0, 0, 1, 1
                    fit = inspect(*args, -1, -1, camera)
                    if not quarter:
                        initial = fit
                    self.assertEqual(fit, initial)
                    image = render(*args, camera=camera)
                    rgba = np.frombuffer(image.constBits(), np.uint8).reshape(h, w, 4)
                    self.assertFalse(rgba[[0, -1], :, 3].any() or rgba[:, [0, -1], 3].any())
                    # Compare only the region behind the furthest rod tip, so
                    # movement of the pump alone cannot satisfy the test.
                    world_z = fit["target"][2] + (np.arange(w) - w//2)*fit["span"]/h
                    frames.append(rgba[:, world_z < tip - 1].copy())
                self.assertTrue(frames[0][:, :, 3].any())
                self.assertFalse(np.array_equal(frames[0], frames[2]))
                # Mid-stroke on opposite half-turns places the pin on opposite
                # sides of the slot. The reversing screw retraces the same pose.
                self.assertEqual(np.array_equal(frames[1], frames[3]), kind == 1)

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

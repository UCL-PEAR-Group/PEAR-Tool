"""Verify the STEP preview with a two-plane fixture, without a CAD runtime."""
import ctypes as C
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import numpy as np
from PySide6.QtCore import QSize, QUrl

from .mesh import LIBRARY, MeshProvider, _renderer, tessellate


class StepMesh(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/"part.npy"
        self.provider = MeshProvider()
        # View along +Y with a small object far from the CAD datum. Draw the
        # rear face last to ensure visibility and picking use the depth buffer.
        self.points = [Mock(toTuple=lambda x=x, y=y, z=z: (100000000+x, y, z))
                       for y in (4, 2) for x, z in [(-1, -2), (-1, 2), (1, 0)]]
        self.shape = Mock()
        self.shape.tessellate.return_value = self.points, [(0, 1, 2), (3, 4, 5), (0, 0, 0)]
        self.assertEqual(tessellate(self.shape, self.path), 2)
        self.key = self.provider.register(self.path, sha256(self.path.read_bytes()).hexdigest())
        self.view = "0,0,1,1,0,0,0,0,0,0"

    def frame(self, stock="0", view=None):
        return f"{self.key}/301/201/1/{view or self.view}/{stock}"

    def render(self, frame):
        size = QSize()
        image = self.provider.requestImage(frame, size, QSize())
        self.assertEqual(size, QSize(301, 201))
        self.assertEqual(image.size(), size)
        return image

    def probe(self, frame, u=.5, v=.5):
        return self.provider.inspectFrame(QUrl("image://mesh/"+frame), u, v)

    def test_view_and_picking(self):
        frame = self.frame()
        image = self.render(frame)
        self.assertEqual(image.pixelColor(150, 100).alpha(), 255)
        self.assertEqual(image.pixelColor(0, 0).alpha(), 0)
        hit = self.probe(frame)
        self.assertEqual(hit["target"], [100000000, 3, 0])
        self.assertEqual(hit["point"], [100000000, 4, 0])
        self.assertEqual(self.probe(frame, 0, 0)["part"], 0)
        self.assertEqual(self.probe(frame, 1, .5), {})
        # Reverse eye and shift the screen centre by a quarter of a millimetre.
        reverse = self.frame(view="0,0,-1,1,0,0,100000000,3,0.25,4")
        self.assertEqual(self.probe(reverse)["point"], [100000000, 2, .25])

    def test_blank_fit(self):
        for stock, vertical in [("1,100000000,3,0,8,10,6", 8),
                                ("2,100000000,3,0,0,6,8", 8),
                                ("2,100000000,3,0,1,6,8", 6),
                                ("2,100000000,3,0,2,6,8", 6)]:
            with self.subTest(stock=stock):
                frame = self.frame(stock)
                hit = self.probe(frame)
                self.assertAlmostEqual(hit["span"], vertical/.84)
                self.assertEqual(hit["point"], [100000000, 4, 0])
                # Top stock edge is visible but the probe passes through it.
                self.assertGreater(self.render(frame).pixelColor(150, 16).red(), 230)
                self.assertEqual(self.probe(frame, .5, 16/201)["part"], 0)

    def test_tube_and_marker_layer_order_without_refitting(self):
        # Fixed 50 pixels per mm. See the tube end-on, each marker rim
        # coinciding with one of the stock rings.
        view = "0,0,1,1,0,0,100000000,3,0,4.02"
        stock = "2,100000000,3,0,1,3,2"
        bar = self.frame(stock, view)
        tube = self.frame(stock+",2", view)
        marker = "/1,100000000,3,0,1,3,2,2"
        self.assertEqual(self.render(bar), self.render(bar+"/0"))
        self.assertLess(self.render(bar).pixelColor(150, 50).red(), 200)
        amber = self.render(tube)
        feature = self.render(tube+marker)
        for y in (25, 50):
            self.assertGreater(amber.pixelColor(150, y).red(), 230)
            self.assertEqual(feature.pixelColor(150, y).getRgb()[:3], (22, 255, 212))
            self.assertEqual(self.probe(bar, .5, y/201), self.probe(tube+marker, .5, y/201))
        # An outlying annotation cannot alter the automatic fit either.
        self.assertEqual(self.probe(self.frame(stock)),
                         self.probe(self.frame(stock+",2")+"/1,100000000,3,0,1,90,95,90"))

    def test_conical_negative_and_positive_end_radii(self):
        frame = self.frame(view="0,0,1,1,0,0,100000000,3,0,4.02")
        cone = self.render(frame+"/1,100000000,3,0,2,2,2,1")
        # Z is screen right. Negative Z carries the larger diameter.
        self.assertEqual(cone.pixelColor(100, 60).green(), 255)
        self.assertEqual(cone.pixelColor(200, 60).alpha(), 0)
        self.assertEqual(cone.pixelColor(200, 80).green(), 255)
        cylinder = self.render(frame+"/1,100000000,3,0,2,2,2,2")
        self.assertEqual(cylinder.pixelColor(200, 60).green(), 255)
        # Cylinder sides connect the two rings. A cone uses only its true rims.
        self.assertGreater(cylinder.pixelColor(150, 50).green(), cone.pixelColor(150, 50).green())

    def test_feature_rims_fade_behind_the_part(self):
        frame = self.frame(view="0,0,1,1,0,0,100000000,3,0,4.02")
        part = self.render(frame)
        hidden = self.render(frame+"/1,100000000,1,0,1,1,1,0.6")
        front = self.render(frame+"/1,100000000,6,0,1,1,1,0.6")
        for y in (75, 85):
            self.assertLess(part.pixelColor(150, y).green(), hidden.pixelColor(150, y).green())
            self.assertLess(hidden.pixelColor(150, y).green(), front.pixelColor(150, y).green())

    def test_tool_sections_and_fixture_are_visible_but_never_picked(self):
        # 20 px/mm. Tip at screen centre and flutes, shank, holder extending
        # along either Z direction. The tool sits in front of the part.
        part = self.frame(view="0,0,1,1,0,0,100000000,3,0,10.05")
        self.assertEqual(self.render(part), self.render(part+"/0/0"))
        for sign in (-1, 1):
            tool = part+f"/0/1,100000000,6,0,2,{sign},1,2,2,3,4,2"
            setup = tool+",99999997,5,-5,99999998,7,-3"
            image = self.render(setup)
            for dx, y in ((20, 90), (50, 80), (80, 60)):
                x = 150+dx*sign
                self.assertEqual(image.pixelColor(x, y).name(), "#c598ff")
                self.assertEqual(self.probe(setup, x/301, y/201), self.probe(part, x/301, y/201))
            self.assertEqual(image.pixelColor(70, 160).name(), "#ff826d")
            self.assertEqual(self.render(tool).pixelColor(70, 160).alpha(), 0)
            self.assertEqual(self.probe(setup, 70/301, 160/201)["part"], 0)
            self.assertEqual(self.probe(setup)["point"], [100000000, 4, 0])

    def test_access_fit_follows_entry_and_fixture(self):
        part = self.frame()+"/0"
        for sign in (-1, 1):
            tool = part+f"/1,100000000,3,0,0,{sign},1,2,2,3,4,2"
            hit = self.probe(tool)
            # Five mm from tip to back of holder. One mm of part opposite.
            self.assertEqual(hit["target"], [100000000+2*sign, 3, 0])
            self.assertAlmostEqual(hit["span"], 6/.84)
            self.assertEqual(hit["part"], 0)
        setup = tool+",99999997,1,-3,99999998,8,3"
        hit = self.probe(setup)
        self.assertEqual(hit["target"], [100000001, 4.5, 0])
        self.assertAlmostEqual(hit["span"], 8/.84)
        # End-on holder dominates the projected width. A projection equal
        # to flute length is valid and leaves no visible shank.
        end = part+"/1,100000000,3,0,1,1,1,2,20,2,6,2"
        hit = self.probe(end)
        self.assertAlmostEqual(hit["span"], 6/.84)
        self.assertEqual(hit["target"], [100000000, 4.5, 0])
        self.assertEqual(hit["point"], [100000000, 4, 0])

    def test_invalid_tool_and_fixture_are_rejected_before_native_rendering(self):
        tool = "1,100000000,3,0,2,1,1,2,2,3,4,2"
        for access in ("", "0/0", tool+",0", tool[:-2], tool+",-1,0,0,1,1,0",
                       tool+",-1,2,0,1,1,4", tool+",nan,0,0,1,1,1", "2"+tool[1:],
                       tool.replace(",2,1,1,", ",3,1,1,"), tool.replace(",2,1,1,", ",2,0,1,"),
                       tool.replace(",2,3,4,", ",2,1,4,"), tool+",0,0,0,1,1,1,1", tool+"e400",
                       tool.replace(",3,4,", ",3,0,")):
            with self.subTest(access=access):
                frame = self.frame()+"/0/"+access
                self.assertEqual(self.probe(frame), {})
                self.assertTrue(self.provider.requestImage(frame, QSize(), QSize()).isNull())

    def test_invalid_overlay_is_rejected_before_native_rendering(self):
        for stock in ("2,0,0,0,0,5,4,0", "2,0,0,0,1,5,4,5", "2,0,0,0,2,5,4,6",
                      "1,0,0,0,1,5,4,2", "2,0,0,0,1,5,4,nan"):
            self.assertEqual(self.probe(self.frame(stock)), {})
        for marker in ("", "0/0/0", "1,0,0,0,0,2,1", "2,0,0,0,1,2,1,1", "1,0,0,0,3,2,1,1",
                       "1,0,0,0,1,0,1,2", "1,0,0,0,0,1,-2,1", "1,0,0,0,0,1,2,inf"):
            frame = self.frame()+"/"+marker
            with self.subTest(marker=marker):
                self.assertEqual(self.probe(frame), {})
                self.assertTrue(self.provider.requestImage(frame, QSize(), QSize()).isNull())

    def test_old_renderer_reads_only_the_legacy_stock(self):
        # Model an installation which updated Python but has not rebuilt C++ yet.
        stock = self.frame("2,100000000,3,0,1,6,8")
        reference = self.render(stock)
        old = SimpleNamespace(pear_mesh=C.CDLL(str(LIBRARY)).pear_mesh)
        _renderer.cache_clear()
        self.addCleanup(_renderer.cache_clear)
        with patch.object(C, "CDLL", return_value=old), self.assertWarnsRegex(RuntimeWarning, "pear.py build"):
            frame = stock+",2/1,100000000,3,0,1,3,2,2"
            self.assertEqual(self.render(frame), reference)
            self.assertEqual(self.probe(frame)["point"], [100000000, 4, 0])

    def test_intermediate_renderer_retains_marker_without_tool(self):
        frame = self.frame("2,100000000,3,0,1,6,8,4")+"/1,100000000,3,0,1,3,2,2"
        reference, hit = self.render(frame), self.probe(frame)
        old = SimpleNamespace(pear_mesh_overlay=C.CDLL(str(LIBRARY)).pear_mesh_overlay)
        _renderer.cache_clear()
        self.addCleanup(_renderer.cache_clear)
        with patch.object(C, "CDLL", return_value=old), self.assertWarnsRegex(RuntimeWarning, "pear.py build"):
            tool = frame+"/1,100000000,3,0,0,1,1,2,2,3,4,2"
            self.assertEqual(self.render(tool), reference)
            self.assertEqual(self.probe(tool), hit)

    def test_cache_and_input_validation(self):
        for frame in (self.frame("2,0,0,0,-1,1,1"), self.frame(view="0,0,1,0,0,1,0,0,0,0"),
                      self.frame().replace("/301/", "/99999/"), self.frame().replace(self.key, "..")):
            self.assertEqual(self.probe(frame), {})
        self.shape.tessellate.return_value = self.points, [(0, 1, 6)]
        with self.assertRaises(ValueError):
            tessellate(self.shape, self.path.with_name("bad.npy"))
        np.save(self.path, np.full((1, 3, 6), np.nan))
        self.assertEqual(self.probe(self.frame()), {})
        self.key = self.provider.register(self.path)
        self.assertEqual(self.probe(self.frame()), {})
        self.path.unlink()
        self.shape.tessellate.return_value = self.points, [(0, 1, 2)]
        tessellate(self.shape, self.path)
        self.render(self.frame())
        self.provider.clear()
        self.assertEqual(self.probe(self.frame()), {})

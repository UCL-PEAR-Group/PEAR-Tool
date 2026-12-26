"""Verify the STEP preview with a two-plane fixture, without a CAD runtime."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import numpy as np
from PySide6.QtCore import QSize, QUrl

from .mesh import MeshProvider, tessellate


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

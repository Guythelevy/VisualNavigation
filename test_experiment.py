import unittest
from types import SimpleNamespace
from unittest.mock import patch
import nav

class FakeCapture:
    def __init__(self, _): self.i = 0
    def get(self, _): return 30
    def grab(self): self.i += 1; return self.i <= 180
    def retrieve(self): return True, self.i
    def release(self): pass

class ExperimentTests(unittest.TestCase):
    def test_disjoint_offsets(self):
        with patch("nav.cv.VideoCapture", FakeCapture):
            a = SimpleNamespace(video="fake", start=0, end=6, step=60, offset=0)
            b = SimpleNamespace(video="fake", start=0, end=6, step=60, offset=30)
            x, y = list(nav.frames(a)), list(nav.frames(b))
            self.assertTrue(x and y)
            self.assertTrue(set(t for t, _ in x).isdisjoint(t for t, _ in y))
    def test_feature_config(self):
        self.addCleanup(nav.configure, "orb")
        nav.configure("sift")
        self.assertEqual(nav.orb.descriptorSize(), 128)
        nav.configure("orb")
        self.assertEqual(nav.orb.descriptorSize(), 32)

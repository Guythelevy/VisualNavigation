import csv
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import nav


class RunRegression(unittest.TestCase):
    @patch("nav.locate", return_value=None)
    @patch("nav.frames")
    def test_no_match_writes_blanks(self, frames, locate):
        frame = np.zeros((4, 4, 3), dtype=np.uint8)
        frames.return_value = [(0.0, frame)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            np.savez(root / "map.npz", origin=[32.0, 34.0])
            (root / "alt.csv").write_text("t,h\n0,50\n1,50\n")
            a = SimpleNamespace(map=root / "map.npz", alt=root / "alt.csv", out=root / "out.csv", pitch=60, hfov=74, k=6)
            nav.run(a)
            with (root / "out.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 1)
        for name in ("lat", "lon", "center_lat", "center_lon"):
            self.assertEqual(rows[0][name], "")
        self.assertEqual(rows[0]["inliers"], "0")
        self.assertEqual(locate.call_args.args[2:], (50, 60, 74, 6))
    def test_invalid_geometry_is_rejected(self):
        for h, pitch, hfov in [(0, 45, 74), (-1, 45, 74), (50, 0, 74), (50, 1, 74), (50, 91, 74), (50, 45, 0), (50, 45, 180), (np.nan, 45, 74), (50, np.nan, 74)]:
            with self.subTest(h=h, pitch=pitch, hfov=hfov):
                self.assertIsNone(nav.locate({}, None, h, pitch, hfov, 6))

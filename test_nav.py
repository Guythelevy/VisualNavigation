import unittest
import numpy as np
import nav


class TestGeometry(unittest.TestCase):
    def test_center(self):
        for angle in [45, 60, 90]:
            p, ok = nav.ground([[0, 0]], 119, angle, 74)
            self.assertTrue(ok[0])
            np.testing.assert_allclose(
                p[0], [0, 119 / np.tan(np.deg2rad(angle))], atol=1e-9
            )

    def test_bearing(self):
        np.testing.assert_allclose(nav.rotate(90) @ [0, 50], [50, 0], atol=1e-9)

    def test_horizon(self):
        self.assertFalse(nav.ground([[0, -0.25]], 50, 10, 74)[1][0])

    def test_reject_blank(self):
        self.assertIsNone(
            nav.locate({}, np.zeros((360, 640, 3), np.uint8), 50, 45, 74, 6)
        )

    def test_interpolation(self):
        x = np.array([[0, 50], [0.2, 52]])
        self.assertEqual(nav.at(x, 0.1)[0], 51)
        with self.assertRaises(ValueError):
            nav.at(x, 1)

    def test_pose_with_outliers(self):
        rng = np.random.default_rng(19)
        xy = rng.normal(size=(50, 2)) * 20
        d = rng.integers(0, 256, (50, 32), dtype=np.uint8)
        world = xy @ nav.rotate(37).T + [15, 20]
        world[:12] += 200
        n, m = nav.align(xy, d, world, d)
        self.assertEqual(n, 38)
        np.testing.assert_allclose(m[:, 2], [15, 20], atol=0.001)


if __name__ == "__main__":
    unittest.main()

import unittest
from mac_guard import Control, level

OK = dict(heat="fair", temp=30, mem=30, swap=0, disk=12, ac=True, charge=80)


class Guard(unittest.TestCase):
    def test_limits(self):
        for key, slow, stop in [
            ("heat", "serious", "critical"),
            ("temp", 38, 42.01),
            ("mem", 19, 9),
            ("swap", 1, 3),
            ("disk", 7, 4),
        ]:
            self.assertEqual(level(dict(OK, **{key: slow}), 0), "slow")
            self.assertEqual(level(dict(OK, **{key: stop}), 0), "stop")
        for key in OK:
            self.assertIn(level(dict(OK, **{key: None}), 0), ("slow", "stop"))
        for charge in (39, 100):
            self.assertEqual(level(dict(OK, ac=False, charge=charge), 0), "stop")

    def test_control(self):
        c = Control()

        def jobs(t, **kw):
            return c.update(dict(OK, **kw), t)[1]

        self.assertEqual([jobs(t) for t in (0, 299, 300, 600, 900)], [3, 3, 4, 5, 5])
        self.assertEqual(jobs(910, temp=38), 3)
        self.assertEqual([jobs(t) for t in (920, 1519, 1520)], [3, 3, 4])
        self.assertEqual(jobs(1530, ac=False), 0)
        self.assertEqual([jobs(t) for t in (1540, 2439, 2440)], [0, 0, 2])

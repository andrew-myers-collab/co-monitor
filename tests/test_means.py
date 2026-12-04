import random
import unittest

from comonitor.means import Means


def run(values):
    m = Means()
    for v in values:
        m.add(v)
    return m


class MeansTest(unittest.TestCase):
    def setUp(self):
        rng = random.Random(3)
        self.vals = [rng.uniform(0, 500) for _ in range(1500)]
        self.m = run(self.vals)

    def test_m1(self):
        self.assertAlmostEqual(self.m.m1, sum(self.vals[-60:]) / 60, places=6)

    def test_m4(self):
        self.assertAlmostEqual(self.m.m4, sum(self.vals[-240:]) / 240, places=6)

    def test_m10(self):
        self.assertAlmostEqual(self.m.m10, sum(self.vals[-600:]) / 600, places=6)

    def test_invalid_until_full(self):
        m = run([100.0] * 59)
        self.assertIsNone(m.m1)
        m.add(100.0)
        self.assertEqual(m.m1, 100.0)
        self.assertIsNone(m.m4)
        self.assertIsNone(m.m10)
        m = run([1.0] * 3599)
        self.assertIsNone(m.m60)
        m.add(1.0)
        self.assertAlmostEqual(m.m60, 1.0)

    def test_m60_from_minute_means(self):
        rng = random.Random(5)
        vals = [rng.uniform(0, 200) for _ in range(5400)]
        m = run(vals)
        last = vals[-3600:]
        minutes = [sum(last[i:i + 60]) / 60 for i in range(0, 3600, 60)]
        self.assertAlmostEqual(m.m60, sum(minutes) / 60, places=6)
        # M60 holds between minute ends.
        before = m.m60
        m.add(10000.0)
        self.assertEqual(m.m60, before)

    def test_step_response(self):
        m = run([0.0] * 600)
        out = []
        for _ in range(60):
            m.add(120.0)
            out.append(m.m1)
        self.assertAlmostEqual(out[29], 60.0)
        self.assertAlmostEqual(out[59], 120.0)
        self.assertAlmostEqual(m.m10, 12.0)


if __name__ == "__main__":
    unittest.main()

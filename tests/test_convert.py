import unittest

from comonitor import config
from comonitor.convert import calibrate, round1, volts_to_ppm


class ConvertTest(unittest.TestCase):
    def test_volts_to_ppm(self):
        self.assertAlmostEqual(volts_to_ppm(0.600), 0.0)
        self.assertAlmostEqual(volts_to_ppm(0.600 + 150 * config.SENS_V_PER_PPM), 150.0)
        self.assertAlmostEqual(volts_to_ppm(1.1, v_zero=0.6, sens=0.005), 100.0)

    def test_cal001_mean(self):
        volts = [0.60 + 0.001 * (i % 5) for i in range(60)]
        code, v = calibrate(volts)
        self.assertEqual(code, "CAL001")
        self.assertAlmostEqual(v, sum(volts) / 60)

    def test_cal002_refusal(self):
        volts = [0.60] * 59 + [0.625]
        code, span = calibrate(volts)
        self.assertEqual(code, "CAL002")
        self.assertAlmostEqual(span, 0.025)
        self.assertEqual(calibrate([0.6] * 30)[0], "CAL002")  # too few seconds

    def test_negative_ppm_kept(self):
        self.assertAlmostEqual(volts_to_ppm(0.52), -32.0)

    def test_rounding_half_up(self):
        self.assertEqual(round1(150.05), 150.1)
        self.assertEqual(round1(0.25), 0.3)
        self.assertEqual(round1(-32.04), -32.0)


if __name__ == "__main__":
    unittest.main()

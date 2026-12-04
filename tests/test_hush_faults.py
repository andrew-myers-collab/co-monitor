import unittest

from comonitor import config
from comonitor.rules import Monitor
from tests.helpers import feed, ids


def in_alarm(level=200.0):
    """Return a Monitor in ALARM (ALM002) and the next t."""
    mon = Monitor()
    _, t = feed(mon, [level] * 600)
    assert mon.alarm
    return mon, t


class HushTest(unittest.TestCase):
    def test_hsh001_240_s(self):
        mon, t = in_alarm()
        ev = mon.step(t, 200.0, button=True)
        self.assertEqual(ids(ev), ["HSH001"])
        self.assertFalse(mon.sound_on())
        self.assertEqual(mon.outputs()["red"], True)  # light keeps flashing
        _, t2 = feed(mon, [200.0] * 239, t + 1)
        self.assertFalse(mon.sound_on())
        mon.step(t2, 200.0)  # t + 240
        self.assertTrue(mon.sound_on())

    def test_sound_back_on_50_percent_rise(self):
        mon, t = in_alarm()
        mon.step(t, 200.0, button=True)
        t += 1
        back = None
        for i in range(120):
            mon.step(t + i, 320.0)
            if mon.sound_on():
                back = t + i
                break
        self.assertIsNotNone(back)
        self.assertGreaterEqual(mon.means.m1, 1.5 * 200.0)
        self.assertLess(back - t, 240)

    def test_hsh002_refused(self):
        mon, t = in_alarm(450.0)
        ev = mon.step(t, 450.0, button=True)
        self.assertEqual(ids(ev), ["HSH002"])
        self.assertTrue(mon.sound_on())


class FaultTest(unittest.TestCase):
    def test_flt001_volts_out_of_range(self):
        mon = Monitor()
        ev, t = feed(mon, [0.0] * 9, volts=3.30)
        self.assertEqual(ev, [])
        ev = mon.step(t, 0.0, volts=3.30)
        self.assertEqual(ids(ev), ["FLT001"])
        ev, _ = feed(Monitor(), [0.0] * 20, volts=0.04)
        self.assertEqual(ids(ev), ["FLT001"])

    def test_flt002_zero_drift(self):
        ev, _ = feed(Monitor(), [-32.0] * 60)
        self.assertEqual([(e["t_s"], e["id"]) for e in ev], [(59, "FLT002")])
        ev, _ = feed(Monitor(), [-19.9] * 120)
        self.assertEqual(ev, [])

    def test_flt003_battery(self):
        mon = Monitor()
        ev, _ = feed(mon, [2.0] * 30, batt_v=3.39)
        self.assertEqual([(e["t_s"], e["id"]) for e in ev], [(29, "FLT003")])
        self.assertEqual(mon.outputs(), {"sound": "chirp", "red": False, "amber": True})
        ev, _ = feed(Monitor(), [2.0] * 60, batt_v=3.40)
        self.assertEqual(ev, [])

    def test_flt004_end_of_life(self):
        self.assertEqual(ids(Monitor(days=config.EOL_DAYS).step(0, 2.0)), [])
        self.assertEqual(ids(Monitor(days=config.EOL_DAYS + 1).step(0, 2.0)), ["FLT004"])

    def test_flt005_v_zero_unset(self):
        mon = Monitor(v_zero_set=False)
        ev, _ = feed(mon, [2.0] * 5)
        self.assertEqual(ids(ev), ["FLT005"])  # logged once

    def test_fault_never_hides_alarm(self):
        mon = Monitor(v_zero_set=False)
        ev, _ = feed(mon, [400.0] * 60, batt_v=3.0)
        self.assertIn("ALM004", ids(ev))
        self.assertIn("FLT003", ids(ev))
        self.assertEqual(mon.outputs(), {"sound": "t4", "red": True, "amber": True})


if __name__ == "__main__":
    unittest.main()

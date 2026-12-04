import unittest

from comonitor.rules import Monitor
from tests.helpers import feed, ids


def first(events, eid):
    return next((e["t_s"] for e in events if e["id"] == eid), None)


class AlarmRuleTest(unittest.TestCase):
    def test_alm001_m4(self):
        ev, _ = feed(Monitor(), [450.0] * 180 + [250.0] * 60)  # M4 = 400.0 at t=239
        self.assertEqual(first(ev, "ALM001"), 239)
        ev, _ = feed(Monitor(), [450.0] * 180 + [249.6] * 60)  # M4 = 399.9
        self.assertNotIn("ALM001", ids(ev))

    def test_alm002_m10(self):
        ev, _ = feed(Monitor(), [150.0] * 600)
        self.assertEqual(first(ev, "ALM002"), 599)
        self.assertEqual(ev[-1]["detail"], "M10=150.0 ppm")
        ev, _ = feed(Monitor(), [149.9] * 600)
        self.assertNotIn("alarm", [e["kind"] for e in ev])

    def test_alm003_m60(self):
        ev, _ = feed(Monitor(), [70.0] * 3600)
        self.assertEqual(first(ev, "ALM003"), 3599)
        ev, _ = feed(Monitor(), [69.9] * 3600)
        self.assertNotIn("alarm", [e["kind"] for e in ev])

    def test_alm004_m1(self):
        ev, _ = feed(Monitor(), [400.0] * 60)
        self.assertEqual(ids(ev), ["ALM004"])
        self.assertEqual(ev[0]["t_s"], 59)
        ev, _ = feed(Monitor(), [399.9] * 200)  # M4 and M10 not yet valid
        self.assertEqual(ev, [])

    def test_ntc001_notice(self):
        mon = Monitor()
        ev, _ = feed(mon, [35.0] * 600)
        self.assertEqual(ids(ev), ["NTC001"])
        self.assertEqual(ev[0]["t_s"], 599)
        self.assertTrue(mon.notice)
        self.assertEqual(mon.outputs(), {"sound": "beep", "red": False, "amber": True})
        ev, _ = feed(Monitor(), [34.9] * 600)
        self.assertEqual(ev, [])

    def test_alarm_ids_once_per_episode_and_no_notice(self):
        ev, _ = feed(Monitor(), [500.0] * 900)
        self.assertEqual(ids(ev), ["ALM004", "ALM001", "ALM002"])

    def test_clr001_needs_300_s(self):
        mon = Monitor()
        feed(mon, [400.0] * 60)
        self.assertTrue(mon.alarm)
        t = 60
        low_since = None
        cleared = None
        while cleared is None and t < 2000:
            ev = mon.step(t, 0.0)
            if low_since is None and mon.means.m1 < 35:
                low_since = t
            if "CLR001" in ids(ev):
                cleared = t
            t += 1
        self.assertEqual(cleared - low_since, 299)
        self.assertFalse(mon.alarm)

    def test_gap_resets_clr001(self):
        mon = Monitor()
        ev, t = feed(mon, [400.0] * 60)
        ev, t = feed(mon, [0.0] * 250, t)  # about 195 s with M1 < 35
        self.assertNotIn("CLR001", ids(ev))
        ev, t = feed(mon, [100.0] * 60, t)  # M1 back over 35: count resets
        self.assertTrue(mon.alarm)
        ev, t2 = feed(mon, [0.0] * 300, t)
        self.assertNotIn("CLR001", ids(ev))  # M1 needs about 40 s to drop first
        ev, _ = feed(mon, [0.0] * 60, t2)
        self.assertIn("CLR001", ids(ev))


if __name__ == "__main__":
    unittest.main()

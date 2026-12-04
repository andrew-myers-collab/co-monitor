import unittest

from comonitor import sound


class SoundTest(unittest.TestCase):
    def test_t4_timing_list(self):
        want = [(True, 100), (False, 100)] * 4 + [(False, 5000)]
        self.assertEqual(list(sound.T4), want)
        # t4_on() follows the list, ms by ms.
        ms = 0
        for on, dur in sound.T4:
            for x in range(ms, ms + dur):
                self.assertEqual(sound.t4_on(x), on, x)
            ms += dur

    def test_cycle_5_8_s(self):
        self.assertEqual(sum(d for _, d in sound.T4), 5800)
        self.assertEqual(sound.T4_CYCLE_MS, 5800)
        for x in range(0, 5800, 7):
            self.assertEqual(sound.t4_on(x), sound.t4_on(x + 5800))

    def test_at_most_3_flashes_in_1_s(self):
        self.assertLessEqual(sound.max_flashes(sound.red_flash_on, 0, 20000), 3)
        self.assertLessEqual(sound.max_flashes(lambda m: (sound.self_test_state(m) or (False, False, False))[1], 0, 5800), 3)
        # The counter does find a pattern that is too fast.
        self.assertEqual(sound.max_flashes(sound.t4_on, 0, 5800), 4)
        out = {"sound": "t4", "red": True, "amber": False}
        self.assertLessEqual(sound.max_flashes(lambda m: sound.output_state(out, m)[1], 0, 20000), 3)

    def test_self_test_cycle(self):
        states = [sound.self_test_state(m) for m in range(5800)]
        self.assertEqual([s[0] for s in states], [sound.t4_on(m) for m in range(5800)])
        self.assertTrue(any(s[1] for s in states))
        self.assertTrue(any(s[2] for s in states))
        self.assertIsNone(sound.self_test_state(5800))


if __name__ == "__main__":
    unittest.main()

import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest

from comonitor import expected, traces
from comonitor.__main__ import main


def call(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = main(argv)
        except SystemExit as e:
            rc = e.code
    return rc, out.getvalue(), err.getvalue()


class TraceCliTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.paths = traces.generate(cls.dir, seed=11)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def path(self, name):
        return os.path.join(self.dir, name)

    def write(self, name, text):
        p = self.path(name)
        with open(p, "w") as f:
            f.write(text)
        return p

    def test_expected_table_all_12_traces(self):
        self.assertEqual(len(self.paths), 12)
        self.assertEqual(sorted(os.path.basename(p) for p in self.paths), sorted(expected.EXPECTED))
        for p in self.paths:
            name = os.path.basename(p)
            events, _ = traces.run(traces.read_csv(p))
            self.assertEqual(expected.check(name, events), [], name)

    def test_exit_codes_0_and_1(self):
        rc, out, _ = call(["simulate", self.path("clean_air.csv")])
        self.assertEqual(rc, 0)
        self.assertIn("no ALARM", out)
        rc, out, _ = call(["simulate", self.path("clean_air.csv"), self.path("step_160.csv")])
        self.assertEqual(rc, 1)
        lines = out.splitlines()
        self.assertIn(self.path("step_160.csv") + ": ALARM ALM002 at ", out)
        alarm = [l for l in lines if "ALM002  alarm" in l][0]
        self.assertRegex(alarm, r"^ +\d+ s  ALM002  alarm  M10=\d+\.\d ppm$")

    def test_bad_csv_and_usage_give_2(self):
        bad = [
            self.write("noheader.csv", "0,1.2\n1,1.3\n"),
            self.write("gap.csv", "t_s,ppm\n0,1\n2,1\n"),
            self.write("text.csv", "t_s,ppm\n0,abc\n"),
            self.write("empty.csv", "t_s,ppm\n"),
            self.write("button.csv", "t_s,ppm,button\n0,1,2\n"),
            self.path("missing.csv"),
        ]
        for p in bad:
            rc, _, err = call(["simulate", p])
            self.assertEqual(rc, 2, p)
            self.assertIn("error", err)
        self.assertEqual(call(["simulate"])[0], 2)
        self.assertEqual(call(["simulate", "--format", "xml", self.path("clean_air.csv")])[0], 2)

    def test_json_keys(self):
        out_file = self.path("out.json")
        rc, _, _ = call(["simulate", self.path("hush.csv"), "--format", "json", "-o", out_file])
        self.assertEqual(rc, 1)
        with open(out_file) as f:
            doc = json.load(f)
        self.assertEqual(list(doc), ["files"])
        f0 = doc["files"][0]
        self.assertEqual(set(f0), {"file", "events", "max_ppm"})
        self.assertEqual(set(f0["events"][0]), {"t_s", "id", "kind", "detail"})
        kinds = {e["kind"] for e in f0["events"]}
        self.assertTrue(kinds <= {"alarm", "notice", "hush", "clear", "fault"})
        self.assertIn("hush", kinds)
        self.assertGreater(f0["max_ppm"], 490)

    def test_volts_wins_over_ppm(self):
        rows = ["t_s,ppm,volts"] + ["%d,0,%.3f" % (t, 0.6 + 0.0025 * 500) for t in range(60)]
        p = self.write("both.csv", "\n".join(rows) + "\n")
        events, max_ppm = traces.run(traces.read_csv(p))
        self.assertEqual([e["id"] for e in events], ["ALM004"])
        self.assertAlmostEqual(max_ppm, 500.0)


if __name__ == "__main__":
    unittest.main()

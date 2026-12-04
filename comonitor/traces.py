"""Trace CSV read, run, and synthetic generation (sections 5 and 7). Desktop only."""

import csv
import os
import random

from . import config
from .convert import round1, volts_to_ppm
from .rules import Monitor


class TraceError(Exception):
    pass


def _num(text, col, line):
    try:
        return float(text)
    except (TypeError, ValueError):
        raise TraceError("line %d: bad %s value %r" % (line, col, text))


def read_csv(path):
    """Read a trace CSV. Return a list of row dicts. Raise TraceError on bad input."""
    try:
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            cols = [c.strip() for c in (reader.fieldnames or [])]
            if "t_s" not in cols or not ("ppm" in cols or "volts" in cols):
                raise TraceError("%s: header with t_s and ppm or volts required" % path)
            reader.fieldnames = cols
            rows = []
            for i, r in enumerate(reader):
                line = i + 2
                try:
                    t = int(r["t_s"])
                except (TypeError, ValueError):
                    raise TraceError("line %d: t_s must be an integer" % line)
                if t != i:
                    raise TraceError("line %d: t_s must start at 0 and step by 1 (got %d)" % (line, t))
                row = {"t_s": t, "ppm": None, "volts": None, "button": False, "batt_v": None}
                for col in ("ppm", "volts", "batt_v"):
                    if col in cols:
                        row[col] = _num(r[col], col, line)
                if "button" in cols:
                    b = r["button"]
                    if b not in ("0", "1"):
                        raise TraceError("line %d: button must be 0 or 1" % line)
                    row["button"] = b == "1"
                rows.append(row)
    except OSError as e:
        raise TraceError("%s: %s" % (path, e))
    except csv.Error as e:
        raise TraceError("%s: %s" % (path, e))
    if not rows:
        raise TraceError("%s: no data rows" % path)
    return rows


def run(rows):
    """Run the rules over rows. Return (events, max_ppm)."""
    mon = Monitor()
    events = []
    max_ppm = None
    for r in rows:
        # Rule 1: volts wins over ppm.
        ppm = volts_to_ppm(r["volts"]) if r["volts"] is not None else r["ppm"]
        max_ppm = ppm if max_ppm is None else max(max_ppm, ppm)
        events.extend(mon.step(r["t_s"], ppm, r["volts"], r["button"], r["batt_v"]))
    return events, round1(max_ppm)


# ---- synthetic traces (section 7) ----
START = 600  # exposure starts here
BASE = 2.0  # clean air ppm


def _step(level, end):
    return lambda t: level if START <= t < end else BASE


def _ramp(t):
    if t < START:
        return BASE
    return min(1200.0, 1200.0 * (t - START) / 1800)


def _hush(t):
    if 600 <= t < 2000:
        return 200.0
    if 2000 <= t < 2700:
        return 500.0
    return BASE


def _batt(t):
    if t < START:
        return 3.7
    return max(3.3, 3.7 - 0.4 * (t - START) / 7200)


# name, rows, ppm(t), kind ("ppm", "volts", or "batt"), press times
TRACES = (
    ("clean_air.csv", 8 * 3600, lambda t: BASE, "ppm", ()),
    ("step_420.csv", 2400, _step(420.0, 1800), "ppm", ()),
    ("step_160.csv", 3600, _step(160.0, 3000), "ppm", ()),
    ("step_75.csv", 8400, _step(75.0, 7800), "ppm", ()),
    ("step_50.csv", 15600, _step(50.0, 15000), "ppm", ()),
    ("generator_ramp.csv", 2400, _ramp, "ppm", ()),
    ("cooking_spike.csv", 3600, _step(120.0, 690), "ppm", ()),
    ("clear_after.csv", 2700, _step(200.0, 1500), "ppm", ()),
    ("hush.csv", 3600, _hush, "ppm", (1300, 2500)),
    ("open_sensor.csv", 1200, None, "volts", ()),
    ("zero_drift.csv", 1200, None, "volts", ()),
    ("low_battery.csv", 8400, lambda t: BASE, "batt", ()),
)


def _volts(name, t, noise):
    if t < START:
        return config.V_ZERO + (BASE + noise) * config.SENS_V_PER_PPM
    if name == "open_sensor.csv":
        return 3.30 + noise * config.SENS_V_PER_PPM
    return 0.52 + noise * config.SENS_V_PER_PPM


def generate(out_dir, seed=11):
    """Write the 12 traces to out_dir. Return the file paths."""
    os.makedirs(out_dir, exist_ok=True)
    rng = random.Random(seed)
    paths = []
    for name, n, level, kind, presses in TRACES:
        path = os.path.join(out_dir, name)
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            if kind == "volts":
                w.writerow(["t_s", "volts"])
            elif kind == "batt":
                w.writerow(["t_s", "ppm", "batt_v"])
            elif presses:
                w.writerow(["t_s", "ppm", "button"])
            else:
                w.writerow(["t_s", "ppm"])
            for t in range(n):
                noise = rng.gauss(0.0, 1.5)
                if kind == "volts":
                    w.writerow([t, "%.4f" % _volts(name, t, noise)])
                elif kind == "batt":
                    w.writerow([t, "%.2f" % (level(t) + noise), "%.3f" % _batt(t)])
                elif presses:
                    w.writerow([t, "%.2f" % (level(t) + noise), 1 if t in presses else 0])
                else:
                    w.writerow([t, "%.2f" % (level(t) + noise)])
        paths.append(path)
    return paths

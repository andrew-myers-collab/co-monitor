"""Expected events for the 12 synthetic traces (section 7).

Each required event is (id, first t_s low, first t_s high), inclusive.
The windows are the section 7 values +/- 15 s. "alarm": False means no ALARM
event is allowed. "quiet": True means no event of any kind is allowed.
"""

EXPECTED = {
    "clean_air.csv": {"events": (), "alarm": False, "quiet": True},
    "step_420.csv": {"events": (("ALM004", 642, 672),)},
    "step_160.csv": {"events": (("NTC001", 716, 746), ("ALM002", 1148, 1178))},
    "step_75.csv": {"events": (("NTC001", 865, 895), ("ALM003", 3945, 3975))},
    "step_50.csv": {"events": (("NTC001", 1005, 1035),), "alarm": False},
    "generator_ramp.csv": {"events": (("ALM004", 1215, 1245),)},
    "cooking_spike.csv": {"events": (), "alarm": False, "quiet": True},
    "clear_after.csv": {"events": (("ALM002", 1035, 1065), ("CLR001", 1835, 1865))},
    # Section 7 gives no time for ALM002 here; the window comes from rule 3
    # (200 ppm from 600 s gives M10 >= 150 at about 1049 s). Presses are at 1300 and 2500 s.
    "hush.csv": {"events": (("ALM002", 1035, 1065), ("HSH001", 1300, 1300), ("HSH002", 2500, 2500))},
    "open_sensor.csv": {"events": (("FLT001", 595, 625),)},
    "zero_drift.csv": {"events": (("FLT002", 645, 675),)},
    # Section 7 gives no time. batt_v (3 decimals) reads below 3.400 V from 6010 s; plus 30 s.
    "low_battery.csv": {"events": (("FLT003", 6024, 6054),)},
}


def first(events, eid):
    for e in events:
        if e["id"] == eid:
            return e["t_s"]
    return None


def check(name, events):
    """Return a list of mismatch texts; an empty list means OK."""
    exp = EXPECTED.get(name)
    if exp is None:
        return ["no expected entry for %s" % name]
    bad = []
    for eid, lo, hi in exp["events"]:
        t = first(events, eid)
        if t is None:
            bad.append("%s missing (want %d-%d s)" % (eid, lo, hi))
        elif not lo <= t <= hi:
            bad.append("%s at %d s (want %d-%d s)" % (eid, t, lo, hi))
    if exp.get("alarm") is False:
        for e in events:
            if e["kind"] == "alarm":
                bad.append("unexpected %s at %d s" % (e["id"], e["t_s"]))
                break
    if exp.get("quiet") and events:
        bad.append("unexpected %s at %d s" % (events[0]["id"], events[0]["t_s"]))
    return bad


def headline(name, events):
    """Return the demo text for a trace: the first expected ALARM, else the first expected event."""
    exp = EXPECTED.get(name, {"events": ()})
    ids = [e[0] for e in exp["events"]]
    pick = [i for i in ids if i.startswith("ALM")] or ids
    if not pick:
        return "no events"
    t = first(events, pick[0])
    return "%s at %s s" % (pick[0], "-" if t is None else t)

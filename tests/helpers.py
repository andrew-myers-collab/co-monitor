from comonitor.rules import Monitor


def feed(mon, values, start=0, **kw):
    """Step the monitor over values from t=start. Return (events, next t)."""
    events = []
    t = start
    for v in values:
        events.extend(mon.step(t, v, **kw))
        t += 1
    return events, t


def ids(events):
    return [e["id"] for e in events]


def alarm_at(level, seconds, pre=600, base=0.0):
    """Return a Monitor and its events after pre s of base, then seconds at level."""
    mon = Monitor()
    ev, t = feed(mon, [base] * pre)
    ev2, t = feed(mon, [level] * seconds, t)
    return mon, ev + ev2, t

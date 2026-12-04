"""Alarm, notice, clear, hush, and fault rules (rules 3 to 7, 10, 11).

Imports only math and sibling core modules (CircuitPython-safe).
Call Monitor.step() once per second. It returns the new events.
"""

from . import config as C
from .convert import round1
from .means import Means


def event(t, eid, kind, detail):
    return {"t_s": t, "id": eid, "kind": kind, "detail": detail}


def fmt(x):
    return "%.1f" % round1(x)


class Monitor:
    def __init__(self, v_zero_set=True, days=0):
        self.means = Means()
        self.v_zero_set = v_zero_set
        self.days = days
        self.alarm = False
        self.alarm_ids = []  # ALM ids logged in this ALARM episode
        self.notice = False
        self.clear_s = 0
        self.hush_until = None
        self.hush_ref = 0.0
        self.fault_s = {"FLT001": 0, "FLT002": 0, "FLT003": 0}
        self.faults = []  # active fault ids
        self.prev_button = False
        self.self_test_at = None
        self.log = []  # RAM ring of the last LOG_SIZE events

    # ---- public state ----
    def hushed(self):
        return self.hush_until is not None

    def sound_on(self):
        return self.alarm and not self.hushed()

    def outputs(self):
        """Return what the sounder and lights must do now.

        A fault never hides an ALARM: in ALARM the T4 sound and red flash win,
        and the amber light still shows the fault.
        """
        if self.alarm:
            sound = None if self.hushed() else "t4"
        elif self.faults:
            sound = "chirp"
        elif self.notice:
            sound = "beep"
        else:
            sound = None
        return {"sound": sound, "red": self.alarm, "amber": bool(self.faults) or self.notice}

    # ---- one second ----
    def step(self, t, ppm, volts=None, button=False, batt_v=None):
        self.means.add(ppm)
        out = []
        self._faults(t, ppm, volts, batt_v, out)
        self._alarms(t, out)
        press = bool(button) and not self.prev_button
        self.prev_button = bool(button)
        if press:
            self._press(t, out)
        self._hush_end(t)
        self._clear(t, out)
        self._notice(t, out)
        for e in out:
            self.log.append(e)
            if len(self.log) > C.LOG_SIZE:
                self.log.pop(0)
        return out

    def _count(self, fid, bad, limit, t, detail, out):
        if not bad:
            self.fault_s[fid] = 0
            if fid in self.faults:
                self.faults.remove(fid)
            return
        self.fault_s[fid] += 1
        if self.fault_s[fid] >= limit and fid not in self.faults:
            self.faults.append(fid)
            out.append(event(t, fid, "fault", detail))

    def _faults(self, t, ppm, volts, batt_v, out):
        if volts is not None:
            bad = volts < C.V_MIN or volts > C.V_MAX
            self._count("FLT001", bad, C.V_BAD_S, t,
                        "V=%.3f outside [%.2f, %.2f] for %d s" % (volts, C.V_MIN, C.V_MAX, C.V_BAD_S), out)
        self._count("FLT002", ppm < C.NEG_PPM, C.NEG_S, t,
                    "ppm=%s below %d for %d s" % (fmt(ppm), C.NEG_PPM, C.NEG_S), out)
        if batt_v is not None:
            self._count("FLT003", batt_v < C.BATT_LOW_V, C.BATT_S, t,
                        "batt_v=%.3f below %.2f for %d s" % (batt_v, C.BATT_LOW_V, C.BATT_S), out)
        if self.days > C.EOL_DAYS and "FLT004" not in self.faults:
            self.faults.append("FLT004")
            out.append(event(t, "FLT004", "fault", "day %d > EOL_DAYS %d" % (self.days, C.EOL_DAYS)))
        if not self.v_zero_set and "FLT005" not in self.faults:
            self.faults.append("FLT005")
            out.append(event(t, "FLT005", "fault", "V_ZERO unset"))

    def _alarms(self, t, out):
        for aid, name, limit in C.ALARM_LIMITS:
            m = self.means.get(name)
            if m is None or m < limit or aid in self.alarm_ids:
                continue
            if not self.alarm:
                self.alarm = True
                self.clear_s = 0
                self.notice = False
            self.alarm_ids.append(aid)
            out.append(event(t, aid, "alarm", "%s=%s ppm" % (name, fmt(m))))

    def _press(self, t, out):
        m1 = self.means.m1
        if not self.alarm:
            self.self_test_at = t  # rule 11: firmware plays the self-test
            return
        if m1 is not None and m1 >= C.HUSH_MAX_PPM:
            out.append(event(t, "HSH002", "hush", "refused, M1=%s ppm" % fmt(m1)))
            return
        ref = m1 if m1 is not None else 0.0
        self.hush_until = t + C.HUSH_S
        self.hush_ref = ref
        out.append(event(t, "HSH001", "hush", "sound off %d s, M1=%s ppm" % (C.HUSH_S, fmt(ref))))

    def _hush_end(self, t):
        if self.hush_until is None:
            return
        m1 = self.means.m1
        rose = m1 is not None and m1 >= C.HUSH_RISE * self.hush_ref
        if t >= self.hush_until or rose:
            self.hush_until = None

    def _clear(self, t, out):
        if not self.alarm:
            return
        m1 = self.means.m1
        if m1 is not None and m1 < C.CLEAR_PPM:
            self.clear_s += 1
        else:
            self.clear_s = 0
        if self.clear_s >= C.CLEAR_S:
            self.alarm = False
            self.alarm_ids = []
            self.hush_until = None
            self.clear_s = 0
            out.append(event(t, "CLR001", "clear", "M1<%d ppm for %d s" % (C.CLEAR_PPM, C.CLEAR_S)))

    def _notice(self, t, out):
        m10 = self.means.m10
        on = not self.alarm and m10 is not None and m10 >= C.NOTICE_PPM
        if on and not self.notice:
            out.append(event(t, "NTC001", "notice", "M10=%s ppm" % fmt(m10)))
        self.notice = on

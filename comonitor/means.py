"""1 Hz moving means by running sums (rule 2). Imports only math (none needed).

M1, M4, M10 use one per-second ring of 600. M60 is the mean of the last 60
per-minute means (ring of 60). A mean is None until its window is full.
"""


class Means:
    def __init__(self):
        self.ring = [0.0] * 600
        self.pos = 0
        self.count = 0
        self.s1 = 0.0
        self.s4 = 0.0
        self.s10 = 0.0
        self.mins = [0.0] * 60
        self.mpos = 0
        self.mcount = 0
        self.s60 = 0.0
        self.acc = 0.0
        self.acc_n = 0
        self.m1 = None
        self.m4 = None
        self.m10 = None
        self.m60 = None

    def add(self, x):
        """Add one per-second ppm value and update all means."""
        r = self.ring
        p = self.pos
        c = self.count
        # Remove the values that leave each window before the ring slot is reused.
        if c >= 60:
            self.s1 -= r[(p - 60) % 600]
        if c >= 240:
            self.s4 -= r[(p - 240) % 600]
        if c >= 600:
            self.s10 -= r[p]
        r[p] = x
        self.s1 += x
        self.s4 += x
        self.s10 += x
        self.pos = (p + 1) % 600
        self.count = c + 1
        if self.count >= 60:
            self.m1 = self.s1 / 60
        if self.count >= 240:
            self.m4 = self.s4 / 240
        if self.count >= 600:
            self.m10 = self.s10 / 600
        # Per-minute mean, then the 60-minute ring.
        self.acc += x
        self.acc_n += 1
        if self.acc_n == 60:
            m = self.acc / 60
            self.acc = 0.0
            self.acc_n = 0
            if self.mcount >= 60:
                self.s60 -= self.mins[self.mpos]
            self.mins[self.mpos] = m
            self.s60 += m
            self.mpos = (self.mpos + 1) % 60
            self.mcount += 1
            if self.mcount >= 60:
                self.m60 = self.s60 / 60

    def get(self, name):
        """Return a mean by name: "M1", "M4", "M10" or "M60"."""
        return {"M1": self.m1, "M4": self.m4, "M10": self.m10, "M60": self.m60}[name]

"""Alarm sound and light patterns (rules 4, 7, 8, 11). Imports only math (none needed).

All times are integer milliseconds.
"""

# T4: 0.1 s on / 0.1 s off four times, then 5.0 s off. (on, ms) segments.
T4 = ((True, 100), (False, 100)) * 4 + ((False, 5000),)
T4_CYCLE_MS = 5800
FLASH_ON_MS = 100  # red flash at 1 Hz, 0.1 s on
BEEP_MS = 100  # NTC001: one short beep every 60 s
CHIRP_MS = 50  # faults: one 50 ms chirp every 60 s
REPEAT_MS = 60000


def t4_on(ms):
    p = ms % T4_CYCLE_MS
    return p < 800 and p % 200 < 100


def red_flash_on(ms):
    return ms % 1000 < FLASH_ON_MS


def beep_on(ms):
    return ms % REPEAT_MS < BEEP_MS


def chirp_on(ms):
    return ms % REPEAT_MS < CHIRP_MS


def output_state(out, ms):
    """Return (sound, red, amber) booleans for Monitor.outputs() at time ms."""
    s = out["sound"]
    snd = (s == "t4" and t4_on(ms)) or (s == "beep" and beep_on(ms)) or (s == "chirp" and chirp_on(ms))
    return snd, bool(out["red"]) and red_flash_on(ms), bool(out["amber"])


def self_test_state(ms):
    """Self-test (rule 11): one full T4 cycle; every light flashes at 1 Hz.

    Return (sound, red, amber), or None when the 5.8 s cycle is over.
    """
    if ms < 0 or ms >= T4_CYCLE_MS:
        return None
    lit = red_flash_on(ms)
    return t4_on(ms), lit, lit


def max_flashes(fn, start_ms, end_ms, window_ms=1000):
    """Return the most flash starts (off to on) in any window of window_ms."""
    starts = []
    prev = fn(start_ms - 1)
    for ms in range(start_ms, end_ms):
        on = fn(ms)
        if on and not prev:
            starts.append(ms)
        prev = on
    best = 0
    lo = 0
    for hi in range(len(starts)):
        while starts[hi] - starts[lo] >= window_ms:
            lo += 1
        best = max(best, hi - lo + 1)
    return best

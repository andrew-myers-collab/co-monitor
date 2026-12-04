"""ADC volts to ppm, and zero calibration (rule 1). Imports only math."""

import math

from . import config


def volts_to_ppm(v, v_zero=None, sens=None):
    """Return ppm for sensor volts. Negative values are kept (FLT002 needs them)."""
    if v_zero is None:
        v_zero = config.V_ZERO
    if sens is None:
        sens = config.SENS_V_PER_PPM
    return (v - v_zero) / sens


def adc_to_volts(raw, vref=3.3):
    """Convert a 16-bit ADC value to volts."""
    return raw * vref / 65535


def mean(values):
    return sum(values) / len(values)


def round1(x):
    """Round half up to 0.1 (the same result on CPython and CircuitPython)."""
    return math.floor(x * 10 + 0.5) / 10


def calibrate(volts):
    """Zero calibration on 60 per-second V values in clean outdoor air.

    Return ("CAL001", v_zero) on success, or ("CAL002", range_v) on refusal.
    """
    if len(volts) < config.CAL_SPAN_S:
        return ("CAL002", None)
    vals = volts[-config.CAL_SPAN_S:]
    span = max(vals) - min(vals)
    if span > config.CAL_MAX_RANGE_V:
        return ("CAL002", span)
    return ("CAL001", mean(vals))

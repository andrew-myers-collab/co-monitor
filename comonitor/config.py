"""Constants for the CO monitor core.

Core modules import only math (CircuitPython-safe). Take sensor values from
the sensor data sheet; a person must check them (see README).
"""

V_ZERO = 0.600  # V in clean air; zero calibration replaces it on the unit
SENS_V_PER_PPM = 0.0025  # sensor sensitivity times amplifier gain, V per ppm
EOL_DAYS = 1825  # sensor life in days

# Firmware reads
ADC_READS = 16  # ADC reads per second; V = mean of these

# Zero calibration (CAL001, CAL002)
CAL_HOLD_S = 10
CAL_SPAN_S = 60
CAL_MAX_RANGE_V = 0.02

# Alarm rules: (id, mean name, limit in ppm). The order sets the log order.
ALARM_LIMITS = (
    ("ALM001", "M4", 400.0),
    ("ALM002", "M10", 150.0),
    ("ALM003", "M60", 70.0),
    ("ALM004", "M1", 400.0),
)
NOTICE_PPM = 35.0  # NTC001 on M10
CLEAR_PPM = 35.0  # CLR001 on M1
CLEAR_S = 300

# Hush (HSH001, HSH002)
HUSH_S = 240
HUSH_MAX_PPM = 400.0
HUSH_RISE = 1.5  # sound returns when M1 >= 1.5 x M1 at the press

# Faults
V_MIN = 0.05
V_MAX = 3.25
V_BAD_S = 10  # FLT001
NEG_PPM = -20.0
NEG_S = 60  # FLT002
BATT_LOW_V = 3.40
BATT_S = 30  # FLT003

LOG_SIZE = 50  # RAM event ring

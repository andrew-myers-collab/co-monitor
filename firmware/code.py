# CircuitPython firmware for the CO monitor reference design. Not a listed CO alarm.
# Copy this file and the comonitor core files to the CIRCUITPY drive (see docs/build.md).
# The alarm logic is the same core code that the desktop tests run.
#
# Pins (change them to suit your board; 3.3 V logic, 5 V DC and below only):
#   A0  sensor module analog output        D5  button to GND (internal pull-up)
#   A1  battery through a 2:1 divider      D6  piezo sounder (through a transistor)
#   D9  red LED (ALARM)                    D10 amber LED (notice, fault)

import struct
import time

import analogio
import board
import digitalio
import microcontroller
import pwmio

from comonitor import config, convert, rules, sound

sensor = analogio.AnalogIn(board.A0)
battery = analogio.AnalogIn(board.A1)
button = digitalio.DigitalInOut(board.D5)
button.switch_to_input(pull=digitalio.Pull.UP)
red = digitalio.DigitalInOut(board.D9)
red.switch_to_output(value=False)
amber = digitalio.DigitalInOut(board.D10)
amber.switch_to_output(value=False)
piezo = pwmio.PWMOut(board.D6, frequency=3100, duty_cycle=0)

# Non-volatile memory layout: [0:4] V_ZERO float, [4] 0xA5 when set, [5:9] powered hours.
NVM = microcontroller.nvm
MARK = 0xA5


def pressed():
    return not button.value


def read_volts(pin):
    # V = mean of 16 ADC reads (rule 1).
    total = 0
    for _ in range(config.ADC_READS):
        total += pin.value
    return convert.adc_to_volts(total / config.ADC_READS, pin.reference_voltage)


def load_v_zero():
    if NVM[4] == MARK:
        return struct.unpack("<f", bytes(NVM[0:4]))[0]
    return None


def save_v_zero(v):
    NVM[0:5] = struct.pack("<f", v) + bytes([MARK])


def load_hours():
    # Erased memory reads 0xFFFFFFFF; count that as hour 0 (first boot).
    h = struct.unpack("<I", bytes(NVM[5:9]))[0]
    return 0 if h == 0xFFFFFFFF else h


def save_hours(h):
    NVM[5:9] = struct.pack("<I", h)


def set_outputs(snd, r, a):
    piezo.duty_cycle = 32768 if snd else 0
    red.value = r
    amber.value = a


def now_ms():
    return time.monotonic_ns() // 1000000


def zero_calibration():
    # CAL001: button held 10 s at start-up in clean outdoor air; then 60 s of V.
    t0 = now_ms()
    while pressed():
        if now_ms() - t0 >= config.CAL_HOLD_S * 1000:
            break
        time.sleep(0.05)
    else:
        return
    print("CAL: release the button; keep the unit in clean outdoor air for 60 s")
    set_outputs(True, False, True)
    time.sleep(0.2)
    set_outputs(False, False, True)
    volts = []
    for _ in range(config.CAL_SPAN_S):
        volts.append(read_volts(sensor))
        time.sleep(1)
    code, value = convert.calibrate(volts)
    if code == "CAL001":
        save_v_zero(value)
        print("CAL001 V_ZERO=%.4f V saved" % value)
    else:
        print("CAL002 refused: range %s V > %.2f V" % (value, config.CAL_MAX_RANGE_V))
    set_outputs(False, False, False)


def main():
    if pressed():
        zero_calibration()
    v_zero = load_v_zero()
    hours = load_hours()
    mon = rules.Monitor(v_zero_set=v_zero is not None, days=hours // 24)
    # FLT005 is raised when V_ZERO is unset; the data sheet value is used until then.
    vz = v_zero if v_zero is not None else config.V_ZERO
    boot = now_ms()
    t = 0
    test_start = None
    while True:
        v = read_volts(sensor)
        bv = read_volts(battery) * 2
        ppm = convert.volts_to_ppm(v, vz)
        for e in mon.step(t, ppm, v, pressed(), bv):
            print("%6d s  %s  %s  %s" % (e["t_s"], e["id"], e["kind"], e["detail"]))
        if mon.self_test_at == t:
            test_start = now_ms()
        state = mon.outputs()
        # Drive the sounder and lights until the next second starts.
        next_ms = boot + (t + 1) * 1000
        while now_ms() < next_ms:
            ms = now_ms()
            st = None
            if test_start is not None and not mon.alarm:
                st = sound.self_test_state(ms - test_start)
            if st is None:
                test_start = None
                st = sound.output_state(state, ms - boot)
            set_outputs(*st)
            time.sleep(0.01)
        t += 1
        if t % 3600 == 0:
            hours += 1
            save_hours(hours)
            mon.days = hours // 24


main()

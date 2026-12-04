> **WARNING:** This is a reference design and a supplement. It is not a listed carbon monoxide alarm and
> does not replace one. It can fail, read wrong, or stay quiet. Install listed CO alarms as the maker
> instructs. Never run a generator indoors, in a garage, or near windows, doors, or vents. If any CO alarm
> sounds, get everyone outside to fresh air at once, then call 911.

# co-monitor

[![ci](https://github.com/andrew-myers-collab/co-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/co-monitor/actions/workflows/ci.yml)

A low-cost, loud carbon monoxide (CO) monitor reference design: alarm logic, CircuitPython firmware,
and build, placement, and test documents.

## Problem

People who run a portable generator during a power outage are at high risk of CO poisoning. CO has no
smell and no color. This repository gives makers and emergency-preparedness volunteers a low-cost,
loud second unit to put next to listed CO alarms, with logic that a reviewer can read and test on a
desktop. It is a supplement only.

## How it works

- The sensor module gives a voltage. The firmware reads the ADC 16 times each second and takes the mean.
- `ppm = (V - V_ZERO) / SENS_V_PER_PPM`. A zero calibration in clean outdoor air sets `V_ZERO`.
- Running sums give four moving means: M1 (60 s), M4 (240 s), M10 (600 s), and M60 (mean of 60 one-minute means).
  A mean is not used until its window is full.
- The rules in `comonitor/rules.py` turn the means into ALARM, notice, hush, clear, and fault events.
- The sounder plays the T4 pattern in ALARM. The red light flashes at 1 Hz, not more than 3 flashes in any 1 s.
- The firmware (`firmware/code.py`) imports the same core modules that the desktop tests run.
  The core modules import only `math`, so they run on CircuitPython.

## Quick start

Python 3.12 or later. Standard library only; nothing to install.

```
python -m comonitor demo                       # generate 12 traces, check every expected event, check docs
python -m comonitor simulate demo-out/step_160.csv
python -m comonitor simulate demo-out/hush.csv --format json -o hush.json
python -m comonitor generate traces --seed 11
python -m comonitor checkdocs
python -m unittest discover -s tests -t .
```

Exit codes: `simulate` gives 0 (no ALARM), 1 (at least one ALARM), 2 (usage or CSV error).
`demo` and `checkdocs` give 0 (all pass) or 1 (any mismatch or failed check).

Trace CSV: a header, one row per second, `t_s` from 0 in steps of 1, then `ppm` or `volts`
(`volts` wins), and optional `button` (0/1) and `batt_v` (V). Example: `t_s,ppm,button` / `0,1.2,0`.

## Sample output

`python -m comonitor demo`:

```
clean_air.csv  no events  OK
step_420.csv  ALM004 at 657 s  OK
step_160.csv  ALM002 at 1161 s  OK
step_75.csv  ALM003 at 3959 s  OK
step_50.csv  NTC001 at 1012 s  OK
generator_ramp.csv  ALM004 at 1230 s  OK
cooking_spike.csv  no events  OK
clear_after.csv  ALM002 at 1048 s  OK
hush.csv  ALM002 at 1048 s  OK
open_sensor.csv  FLT001 at 609 s  OK
zero_drift.csv  FLT002 at 659 s  OK
low_battery.csv  FLT003 at 6039 s  OK
12 trace(s): 12 OK, 0 mismatch
docs: 5 checks passed
```

`python -m comonitor simulate demo-out/step_160.csv` (exit code 1):

```
demo-out/step_160.csv: ALARM ALM002 at 1161 s
   724 s  NTC001  notice  M10=35.0 ppm
  1161 s  ALM002  alarm  M10=150.0 ppm
  3346 s  CLR001  clear  M1<35 ppm for 300 s
  3346 s  NTC001  notice  M10=68.7 ppm
  3599 s  ALM003  alarm  M60=107.4 ppm
```

## Alarm rules table

| ID | Kind | Condition | Output |
|---|---|---|---|
| ALM001 | alarm | M4 >= 400 ppm | T4 sound, red flash 1 Hz |
| ALM002 | alarm | M10 >= 150 ppm | T4 sound, red flash 1 Hz |
| ALM003 | alarm | M60 >= 70 ppm | T4 sound, red flash 1 Hz |
| ALM004 | alarm | M1 >= 400 ppm (fast tier for generator exhaust; a project choice) | T4 sound, red flash 1 Hz |
| NTC001 | notice | M10 >= 35 ppm and no ALARM | one short beep every 60 s, amber light |
| CLR001 | clear | ALARM ends when M1 < 35 ppm for 300 s in a row | sound and red light stop |
| HSH001 | hush | press during ALARM with M1 < 400 ppm | sound off 240 s; light keeps flashing; sound returns at once if M1 rises 50 % above its value at the press |
| HSH002 | hush | press during ALARM with M1 >= 400 ppm | refused and logged |
| FLT001 | fault | V outside [0.05, 3.25] V for 10 s (open or shorted sensor) | 50 ms chirp every 60 s, amber light |
| FLT002 | fault | ppm < -20 for 60 s (zero drift) | same |
| FLT003 | fault | batt_v < 3.40 V for 30 s | same |
| FLT004 | fault | days since first boot > 1825 (sensor life) | same |
| FLT005 | fault | V_ZERO unset | same |
| CAL001 | calibration | button held 10 s at start-up; V_ZERO = mean of the next 60 s | console line |
| CAL002 | calibration | refused when the 60 s range > 0.02 V | console line |

ALM001 to ALM003 take the early edge of the UL 2034 time windows (70 ppm: 60 to 240 min; 150 ppm: 10 to
50 min; 400 ppm: 4 to 15 min). This copies a shape only. It shows no conformance. A fault never hides an
ALARM: in ALARM the T4 sound and red flash continue, and the amber light shows the fault. A short press
with no ALARM plays a self-test (one T4 cycle; every light flashes). The event log is a RAM ring of 50
events printed on the serial console.

T4 sound: 0.1 s on, 0.1 s off, four times, then 5.0 s off (cycle 5.8 s).

## Synthetic results

The demo writes 12 traces (Gaussian noise, sd 1.5 ppm, seed 11; exposure starts at 600 s) and checks
the first time of each expected event against a +/- 15 s window in `comonitor/expected.py`.

| Trace | Content | Expected | Result |
|---|---|---|---|
| clean_air.csv | 8 h, mean 2 ppm | none | none |
| step_420.csv | 420 ppm for 20 min | ALM004 near 657 s | ALM004 at 657 s |
| step_160.csv | 160 ppm for 40 min | NTC001 near 731 s, ALM002 near 1163 s | 724 s, 1161 s |
| step_75.csv | 75 ppm for 2 h | NTC001 near 880 s, ALM003 near 3960 s | 871 s, 3959 s |
| step_50.csv | 50 ppm for 4 h | NTC001 near 1020 s, no ALARM | 1012 s, no ALARM |
| generator_ramp.csv | 0 to 1200 ppm over 30 min | ALM004 near 1230 s | ALM004 at 1230 s (ALM002 is first, at 1119 s) |
| cooking_spike.csv | 120 ppm for 90 s | none | none |
| clear_after.csv | 200 ppm for 15 min | ALM002 near 1050 s, CLR001 near 1850 s | 1048 s, 1848 s |
| hush.csv | 200 then 500 ppm; presses at 1300 and 2500 s | ALM002, HSH001, HSH002 | 1048 s, 1300 s, 2500 s |
| open_sensor.csv | 3.30 V from 600 s | FLT001 near 610 s | 609 s |
| zero_drift.csv | 0.52 V (-32 ppm) from 600 s | FLT002 near 660 s | 659 s |
| low_battery.csv | batt_v 3.7 to 3.3 V over 2 h | FLT003 | 6039 s |

## Build

See [docs/build.md](docs/build.md) for parts, wiring (5 V DC and below only), enclosure, and firmware
load. See [docs/placement.md](docs/placement.md) for placement and generator distance, and
[docs/test-procedure.md](docs/test-procedure.md) for the self-test, zero calibration, sound level check,
gas test, and records.

## What listed CO alarms meet (UL 2034; this design claims none of it)

Listed residential CO alarms in the U.S. are tested to UL 2034, Single and Multiple Station Carbon
Monoxide Alarms (5th ed., 2024; effective 2027). The European counterpart is EN 50291-1:2018 (+AC:2021).
NFPA 72 (2025 edition) gives the temporal-four CO sound pattern. This design copies some numbers from
these documents. It was not tested by any lab and claims nothing against them.

## Human verification status

No item below is done. A person must do them before the repository is public.

- [ ] Gas test by a qualified person at 70, 150, 400 ppm against a calibrated reference: time to alarm, ppm error.
- [ ] Zero calibration repeat: three start-ups in clean air give V_ZERO within 0.01 V.
- [ ] Sound >= 85 dBA at 3 m on a sound level meter; audible through a closed door.
- [ ] Confirm the T4 timing (the 0.1 s pulse comes from a vendor manual) and the alarm windows against the current UL 2034 and NFPA 72 text.
- [ ] Battery life on the chosen cell: hours of normal running and of continuous ALARM.
- [ ] Enclosure: sensor gets air, no water entry, WARNING label. Data sheet: SENS_V_PER_PPM, range, life.

## Limits

- No temperature compensation. Sensor output changes with temperature and humidity.
- Sensor drift: zero drift makes readings wrong. FLT002 catches only large negative drift. Repeat the zero calibration.
- Sensor life: electrochemical sensors wear out. FLT004 starts after 1825 days of powered time; the real life is on the data sheet.
- No span calibration by the user. `SENS_V_PER_PPM` comes from the data sheet; only a qualified person can check it with test gas.
- An out-of-range sensor voltage still feeds the means, so a sensor stuck high gives an ALARM as well as FLT001.
- CLR001 follows the rule exactly. If a longer mean (M10 or M60) is still over its limit, a new ALARM starts at once after the clear.
- No radio, network, or cloud. The event log is lost when the power goes off.
- The sounder level depends on the part and the enclosure; a person must measure it.

## Design notes

- Core modules (`config.py`, `convert.py`, `means.py`, `rules.py`, `sound.py`) use no dataclasses, enum, or typing. A test checks their imports with the AST.
- Each ALM rule logs one event per ALARM episode, so later rules show in the log (for example ALM004 after ALM002 in `generator_ramp.csv`).
- `simulate` text output shows the first ALARM on the header line. The demo line shows the first expected ALARM (or the first expected event) for that trace.

All data is synthetic. The traces come from a seeded random generator; no measured data is included.

## License

MIT. See [LICENSE](LICENSE).

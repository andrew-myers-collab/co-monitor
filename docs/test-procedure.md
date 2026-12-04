# Test procedure

Do these tests before first use and after any repair. Record each result (see Records).

## Self-test

1. Make sure no ALARM is on.
2. Press the button once (short press).
3. Listen for one full T4 cycle: four 0.1 s beeps, then 5.0 s of silence.
4. Look at the lights. The red and amber lights must flash during the cycle.
5. If the sound or a light does not work, do not use the unit.

## Zero calibration

Do this in clean outdoor air, away from roads, engines, and smoke.

1. Disconnect the power.
2. Hold the button down.
3. Connect the power. Keep the button down for 10 s.
4. Release the button after the short beep.
5. Keep the unit still for 60 s.
6. Read the serial console. `CAL001` means the new V_ZERO is saved.
7. If you see `CAL002`, move to cleaner, still air and do the steps again.

Note: CAL002 shows that the sensor output moved more than 0.02 V during the 60 s.

## Sound level check

1. Put the unit on a table in a quiet room.
2. Put a sound level meter (A-weighted) 3 m from the sounder opening.
3. Start the self-test.
4. Record the maximum dBA during the beeps. The target is 85 dBA or more.
5. Close a door between the unit and a person. Record if the person can hear the sound.

## Gas test

Only a qualified person can do this test. Use certified test gas and a calibrated reference CO meter.
Do not make CO, run an engine, or burn anything to test the unit.

1. Put the unit and the reference meter in a test chamber made for CO test gas.
2. Apply the test gas at 70, 150, and 400 ppm, one level at a time.
3. Record the time from gas start to ALARM for each level.
4. Record the unit reading and the reference reading. Calculate the ppm error.
5. Purge the chamber with clean air between levels.

## Records

Record for each test:

- Date, unit serial (for example DEMO-1001), firmware version, and the person who did the test.
- Self-test: pass or fail.
- Zero calibration: CAL001 or CAL002, and the V_ZERO value.
- Sound level: dBA at 3 m, and the closed-door result.
- Gas test: level, time to ALARM, unit ppm, reference ppm, error.
- Battery: hours of normal operation and hours of continuous ALARM on the chosen cell.

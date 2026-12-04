# Build

This unit is a reference design and a supplement. It does not replace a listed CO alarm.
All parts run on 5 V DC or less.

## Parts

Use generic parts. The design names no maker.

| Qty | Part | Notes |
|---|---|---|
| 1 | CircuitPython board | 3.3 V logic, two analog inputs, non-volatile memory (`microcontroller.nvm`) |
| 1 | Electrochemical CO sensor module with analog output | Output 0 V to 3.3 V. Get the sensitivity and gain from its data sheet. |
| 1 | Piezo sounder, 85 dB or more at 30 cm | Driven through an NPN transistor or a small MOSFET |
| 1 | Red LED and resistor | ALARM light |
| 1 | Amber LED and resistor | Notice and fault light |
| 1 | Momentary push button | Hush, self-test, zero calibration |
| 1 | Protected 1-cell lithium battery and charger board | The cell must have its own protection circuit |
| 2 | Resistors, equal value (for example 100 kOhm) | 2:1 divider for the battery voltage |
| 1 | USB power bank | Backup power through the board USB port |

## Wiring

All connections are 5 V DC and below.

| From | To | Note |
|---|---|---|
| Sensor module VCC | Board 3.3 V | Use the supply voltage on the module data sheet |
| Sensor module GND | Board GND | |
| Sensor module analog out | Board A0 | Must stay below the ADC limit (3.3 V) |
| Battery + through 2:1 divider | Board A1 | Firmware multiplies the reading by 2 |
| Button | Board D5 and GND | Internal pull-up; pressed reads low |
| Transistor base (through 1 kOhm) | Board D6 | Piezo between the 5 V USB or battery rail and the transistor |
| Red LED (through resistor) | Board D9 | |
| Amber LED (through resistor) | Board D10 | |
| Charger output | Board battery input | Follow the charger board pin labels |

Do not connect any part of this unit to the mains or to a generator.

## Enclosure

- Put vents in the enclosure wall next to the sensor face. The sensor must get room air.
- Keep the sensor away from the battery and the board regulator. Heat changes the sensor output.
- Put the sounder opening on the outside face. Do not cover it.
- Put the red and amber lights where a person can see them.
- Put the WARNING label on the front (text from the README).
- Keep water out. Do not put the unit where water can drip on it.

## Firmware load

1. Install CircuitPython on the board (use the board's current release).
2. Copy `firmware/code.py` to the root of the CIRCUITPY drive.
3. Make a folder `comonitor` on the drive.
4. Copy `__init__.py`, `config.py`, `convert.py`, `means.py`, `rules.py`, and `sound.py` into that folder.
5. Do not copy the desktop files (`__main__.py`, `traces.py`, `expected.py`, `doccheck.py`).
6. Open the serial console. Events print one line each.
7. Do the zero calibration in `docs/test-procedure.md` before first use.

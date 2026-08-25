# ACSource-PowerMeter-Control-SW

Desktop control software for AC power compliance testing across international
markets (US, EU, JP-50/60Hz, UK, CN, AU, IN, KR).

## Overview

Controls an AC power source and reads measurements from a power meter over
VISA. Select a market preset, apply voltage/frequency to the AC source, power
the device-under-test, and monitor or log live V/I/P readings.

Built with Python and PyQt5 (modern dark-themed UI).

## Features

- Market presets configurable in YAML (voltage + frequency per country)
- Fixed voltage/current ranges on the power meter (prevents NaN readings)
- Configurable data logging rate (default **100 ms**) to timestamped CSV files
- Safety interlocks:
  - AC output disabled until settings are applied
  - Source settings locked while the output is ON (unlock by turning it OFF)
  - Output forced OFF on init/shutdown; front-panel lock; protection limits
- Live measurement readout with blinking REC indicator + elapsed logging
  timer (`HH:MM:SS`)
- Simulation mode with mock instruments - no hardware required

## Architecture

Layered design:

```
ui/main_ui.py          PyQt5 GUI + acquisition QThread worker
        |
controllers/           TestController: orchestration, state interlocks
        |
instruments/           SCPI drivers (ACSource, PowerMeter) + mocks
        |
infrastructure/        VISA manager, CSV data logger
        |
config/settings.yaml   instrument addresses, ranges, markets, logging rate
```

## Hardware

| Instrument  | Interface | Default address                    |
|-------------|-----------|------------------------------------|
| AC source   | Serial    | `ASRL13::INSTR` (COM13 @ 115200)   |
| Power meter | TCP/IP    | `TCPIP0::192.168.0.100::inst0::INSTR` |

## Configuration (`config/settings.yaml`)

- `simulation` - `true` = mock instruments / `false` = real VISA instruments
- Power meter `voltage_range`, `current_range`, `update_rate`
- `logging.interval_ms` - how often samples are written to CSV
- `markets` - country presets; add or edit entries freely, no code changes
  needed

## Setup & Run

Requires Python 3.11+ (32-bit or 64-bit).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Switch between simulation and real hardware via the `simulation` flag in
`config/settings.yaml`.

## Testing

Headless test suite covering logic and offscreen UI (61 tests, no hardware
required):

```powershell
python -m pytest tests -v
```

Bench scripts for real-instrument bring-up live alongside the tests:
`tests/ac_source_bench.py`, `tests/power_meter_bench.py`,
`tests/visa_check.py`.

## Packaging

Build the Windows executable (icon embedded, config bundled):

```powershell
.\.venv\Scripts\python.exe -m PyInstaller ACSource_PowerMeter_Control_SW.spec --noconfirm
```

Output: `dist\ACSource_PowerMeter_Control_SW.exe`

## License Note

This software is built on PyQt5, which is GPL v3 licensed. If you distribute
compiled executables publicly, they must also be released under GPL with
source offered. Internal use is unrestricted.

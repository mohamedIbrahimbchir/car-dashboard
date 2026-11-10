# LabVIEW Car Dashboard

A car instrument cluster built in LabVIEW 2020: dark panel, chrome-ringed speed (0–260 km/h) and
RPM (0–8 ×1000, red zone from 6) gauges, fuel and coolant-temperature half gauges, blinker arrows,
warning LEDs, and a centre display with digital speed, gear badge (D) and odometer.

![Design preview](_preview.png)

![Front panel screenshot](docs/screenshot.png)

## Run
Open `Main.vi` in LabVIEW 2020 and press Run. Controls: ignition, gear, accelerator, brake, blinker, exit.

## Structure
- `Main.vi`: state machine (Init / Wait / Update / Exit) with an event structure, 100 ms update tick
- `Car State.ctl`, `States.ctl`: typedef cluster and state enum
- `Physics.vi`: speed, rpm, fuel, temperature, odometer
- `Blinker.vi`, `Warnings.vi`: blink phase and warning flags (low fuel < 5 L, overheat > 105 °C, overspeed > 130 km/h)
- `Speedo.ctl`, `Tach.ctl`, `FuelGauge.ctl`, `TempGauge.ctl`: gauges with generated face images
- `assets/`, `tools/make_gauges.py`: face images and the Pillow script that generates them (`python tools/make_gauges.py assets`)

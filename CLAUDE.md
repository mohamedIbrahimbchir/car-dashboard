# LabVIEW Car Dashboard: project guide for Claude Code

LabVIEW version: **2020**.

## Goal
A car instrument cluster in LabVIEW: a dark panel, chrome-ringed black gauges (speed 0–260 km/h,
RPM 0–8 ×1000 with a red zone from 6), fuel and coolant-temperature half gauges, blinker arrows,
and a centre display (digital speed, gear, odometer). It starts from an old school-project
`dashboard.vi` (default grey look, gearbox and fuel logic unfinished).

## Hard limits (read first)
- `.vi` / `.ctl` / `.lvproj` are **binary LabVIEW files. Never open, edit or rewrite them as text.**
  The user edits VIs in LabVIEW; Claude gives exact step-by-step build instructions.
- What Claude CAN do here:
  - generate and adjust graphics: `python tools/make_gauges.py assets` (Pillow) → PNGs in `assets/`
  - write the docs and specs (this file, `docs/*.md`) and keep them in sync with the user's VI
  - test VIs through LabVIEW ActiveX from PowerShell or Python: open and run a VI, and read or write
    front-panel control values (`New-Object -ComObject LabVIEW.Application`, then
    `GetVIReference`, `SetControlValue`, `GetControlValue`, `Run`). ActiveX cannot edit block diagrams.
  - git: commit the VIs (binary) and the assets/docs after each working step
- Ask the user for a screenshot of the block diagram or front panel when you need to see the current state.

## Architecture (target)
Event-driven state machine plus subVIs, with all state in one **typedef cluster**.

**`Car State.ctl`** (typedef cluster):
ignition (bool), gear (I32, 1–5, 0 = N), acc (bool), brake (bool), blinker (I32: -1/0/1),
speed (DBL km/h), rpm (DBL), fuel (DBL L, tank 50), temp (DBL °C), odo (DBL km),
blink_phase (bool), warnings (cluster: low_fuel, overheat, overspeed).

**`Main.vi`**: one while loop holds a shift register (`Car State`) and a state enum
`States.ctl` = {Init, Wait, Update, Exit}.
- **Init**: defaults (fuel 50, temp 20, gear 1, odo from an ini file if present), then go to Wait.
- **Wait**: Event structure.
  - Value Change: Ignition, Gear, Blinker, Acc, Brake → write into the cluster, go to Wait.
  - Timeout **100 ms** → go to Update.
  - Exit button (Value Change) + Panel Close (notify) in one event case → go to Exit.
    (Panel Close? is a filter event and cannot share a case with Value Change.)
- **Update**: `Physics.vi`, `Blinker.vi`, `Warnings.vi`, then `UI Update.vi` (writes the
  indicators), then go to Wait.
- **Exit**: save odo to ini, stop.

**SubVIs** (each takes `Car State` in and gives `Car State` out, plus error in/out):
| subVI | job |
|---|---|
| `Physics.vi` | speed, rpm, fuel, temp, odo (formulas below) |
| `Blinker.vi` | `blink_phase = (i mod 10) < 5`; left LED = blinker<0 AND phase AND ignition; right LED = blinker>0 AND phase AND ignition |
| `Warnings.vi` | low_fuel: fuel < 5 · overheat: temp > 105 · overspeed: speed > 130 |
| `UI Update.vi` | takes control references (or is inlined) and writes every indicator |

## Physics (dt = 0.1 s per Update)
- Gear ratios `r = [3.5, 2.1, 1.4, 1.0, 0.8]` (Index Array with gear−1). **No case structure per gear.**
- Engine on = ignition AND fuel > 0.
- `vmax = 6200 / (r * 30)` (redline 7000 rpm, idle 800)
- speed: brake → `−4` (wins over acc) · acc → `+2` (clamped to vmax) · neither → `−0.3` · always ≥ 0.
  In N (gear 0) or with the engine off, acc does not add speed (coasts at −0.3).
- Implemented in `Physics.vi` with Index Array (ratio) + one Formula Node. Verified by hand (ignition, gear 1, acc, speed 10, fuel 50, temp 20 →
  speed 12, rpm 2060, fuel 49.9897, temp 20.653, odo 0.00033).
- rpm: engine off → 0 · N → `acc ? 4000 : 800` · else `800 + speed * r * 30`
- fuel: `fuel −= rpm * 5e-6` (min 0)
- temp: `target = engine_on ? 90 + (rpm − 3000)/200 : 20`; `temp += (target − temp) * 0.01`
- odo: `odo += speed / 36000`

## Visual design
- Panel: `assets/panel_background.png` (1600×760), placed as a decoration and moved to the back.
- Speed gauge `speedo_face.png` (520 px): range 0–260; scale arc from **7:30 (0)** to **4:30 (260)**,
  i.e. −135° to +135° from 12 o'clock.
- RPM gauge `tach_face.png` (520 px): range 0–8, same arc.
- Fuel `fuel_face.png` / temp `temp_face.png` (300×200): arc −50°…+50°, pivot at (150, 160) px.
  Fuel 0–50 L, temp 40–130 °C.
- Needles: orange-red RGB(255,70,20). Colour the native Silver needle (importing `needle_*.png` pivots wrongly).
- Blinkers: Boolean customised with `blinker_*_off.png` (False) and `blinker_*_on.png` (True).
- Centre display: big digital speed (white, 72 pt bold, transparent bg), gear box and odometer
  in cyan RGB(30,200,230) with dark text RGB(10,30,40).
- Warning LEDs: amber (low fuel), red (overheat, overspeed), off = RGB(40,40,40).

### Applying a face image to a LabVIEW gauge (verified in LabVIEW 2020)
1. Place Silver → Numeric → Gauge, Change to Indicator, Properties → Scale: set the range.
2. Right-click → Advanced → Customize…, click the wrench (customize mode).
3. Right-click the dial face → Import from File… → choose the PNG. (No "Edit → Import Picture" in 2020.)
4. Needle: keep the built-in Silver needle and recolour it orange-red with the Coloring tool.
   Importing `needle_*.png` pivots at the wrong point; only try it if really needed.
5. Hide the native scale: Scale → Style → the style with no ticks; untick Show Scale Labels
   (may be under Visible Items). Drag the scale start/end points onto the 0 and max marks of the image.
6. Wrench back to edit mode, set the dropdown to Type Def., save as `Speedo.ctl` etc., close the editor,
   click Yes to replace the original.
7. Test: Visible Items → Digital Display, type min/mid/max with the Operate tool, check the needle, hide it again.

Panel background: drag the PNG from Explorer onto the panel, Reorder → Move to Back, Reorder → Lock.

## Workflow rules
- Small steps: one subVI or one panel element at a time. After each step the user runs the VI,
  confirms it works, and we commit.
- Keep this file current: when the user changes the architecture, update the sections above.
- Replies: short and direct. Give complete files, not templates.

## Known issues
- `tools/test_physics.ps1`: known issue: inputs not reaching the VI over ActiveX.
  Not pursued; subVIs are tested by hand in LabVIEW for now.

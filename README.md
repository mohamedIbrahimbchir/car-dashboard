# LabVIEW V12 Car Instrument Cluster

A digital car instrument cluster built in **LabVIEW 2020**. It has a blue "V12" dashboard with:

- a speedometer (0–260 km/h) and a tachometer (0–8 ×1000 rpm)
- fuel and coolant-temperature gauges
- blinker arrows, warning lights, a gear badge and an odometer
- a rear view of the car on the road

The whole simulation (speed, rpm, fuel, temperature, odometer) runs on **native LabVIEW nodes only**: no formula nodes, no scripts.

![Dashboard running](screenshots/1_dashboard_running.png)

## Run

1. Open `car-dashboard.lvproj` (or `Main.vi` directly) in LabVIEW 2020 (64-bit), open `Main.vi` and press **Run** (Ctrl+R).
2. Switch **Ignition** on and choose a **Gear** (N, 1–5).
3. Hold **Acc** to accelerate and **Brake** to slow down.
4. Use **Blinker** (Left / Off / Right) for the turn signals.
5. Press **Exit** to stop.

---

# How we worked

We split the project into two independent layers:
- **the logic** (state machine and physics)
- **the look** (front panel)

The logic was built and tested first. The full visual redesign later never had to touch it.

## 1. Data model: one typedef cluster and one enum

- **`Car State.ctl`** (typedef cluster) holds the whole car:
  - controls: ignition, gear, acc, brake, blinker
  - values: speed, rpm, fuel, temp, odo
  - blinker state: blink_phase
  - warnings: low_fuel, overheat, overspeed
- **`States.ctl`** (typedef enum) lists the program states: Init, Wait, Update, Exit.

Every subVI takes **Car State in** and returns **Car State out**, so they chain one after another. Changing the cluster updates every VI automatically.

<img src="screenshots/10_car_state_typedef.png" height="420"> <img src="screenshots/11_states_enum.png" height="200">

## 2. Main.vi: event-driven state machine

`Main.vi` is a While Loop with two shift registers: the **car state** and the **next state**. A Case Structure runs one state per iteration.

| State | What it does | Next |
|---|---|---|
| **Init** | Builds the starting car state (fuel 50, temp 20, gear 1) | Wait |
| **Wait** | Event Structure with a **100 ms timeout** | depends on the event |
| **Update** | Physics → Blinker → Warnings, then refreshes every needle and display | Wait |
| **Exit** | Stops the loop | – |

The Wait state reacts to:
- **Value Change** on Ignition, Acc, Brake, Gear or Blinker: the new values are written into the cluster.
- **Exit** button or **Panel Close**: go to Exit.
- **Timeout** (no event for 100 ms): go to Update. This gives the simulation a regular 100 ms tick.

The program never polls the controls and uses no CPU while idle. It still updates the physics 10 times per second.

**Update: the core of the program**
![Update state](screenshots/2_main_diagram_update.png)

**Wait: control events**
![Wait events](screenshots/3_main_diagram_wait_events.png)

<details>
<summary>Other states</summary>

**Wait: 100 ms timeout → Update**
![Wait timeout](screenshots/6_main_diagram_wait_timeout.png)

**Wait: Exit / panel close**
![Wait exit](screenshots/7_main_diagram_wait_exit_event.png)

**Init**
![Init](screenshots/4_main_diagram_init.png)

</details>

## 3. Physics.vi: car model with native nodes

On every 100 ms tick:
- **Speed** rises while Acc is pressed, falls with Brake and natural drag, and is limited by the selected gear.
- **RPM** comes from speed and the gear ratio, with an **800 rpm idle** when the ignition is on.
- **Fuel** decreases according to engine load (rpm).
- **Temperature** rises with load and cools back toward a rest value.
- **Odometer** integrates speed over time (km).

It is built only from primitives: Add, Multiply, Divide, Compare, Select, In Range and Coerce, Bundle/Unbundle by Name.

![Physics](screenshots/5_physics_diagram.png)

## 4. Blinker.vi and Warnings.vi

- **Blinker.vi**: a counter (Quotient & Remainder) produces an on/off phase. It is combined with the blinker direction and the ignition to light the left or right arrow.
- **Warnings.vi**: three comparisons set the warning flags:
  - low fuel `< 5`
  - overheat `> 105 °C`
  - overspeed `> 130 km/h`

![Blinker](screenshots/8_blinker_diagram.png)
![Warnings](screenshots/9_warnings_diagram.png)

## 5. Front panel: the V12 design

### Artwork
1. Took a free, licence-checked V12 dashboard image.
2. Removed the printed needles (inpainting) so the dials were clean.
3. Upscaled it to 1440×810 (Lanczos + sharpening) to fit the panel.
4. Placed it as the panel background, behind everything.

### Needles
Each needle is a **Modern Gauge with a transparent face**, laid exactly over a printed dial:
- the face is transparent, the scale is hidden, the digital display is hidden, and the needle is red
- the gauge size sets the needle length:
  - speed: 480
  - RPM: 420
  - fuel and temp: 240
- the gauge centre sits on the dial pivot

### Calibration
A Modern Gauge sweeps about **315.2°**, while each printed dial uses a smaller arc. The scale was therefore calculated so each needle lands on the printed numbers:

1. Measure the angle of the printed labels on the artwork.
2. Fit a straight line: `angle = k · value + b`.
3. Set the gauge scale to:
   - **min = (−157.6 − b) / k**
   - **max = min + 315.2 / k**

| Needle | Scale min | Scale max | Check |
|---|---|---|---|
| Speed | −2.7 | 319.1 | 120 km/h points at 120 |
| RPM | −2410 | 8506 | 800 rpm idles just under 1 |
| Fuel | −6.1 | 202.6 | full tank points at "1" |
| Temp (inverted) | 34.07 | 380.5 | starts at C, climbs to H |

### Displays and controls
- **Speed**: large white digits inside the left dial.
- **Gear**: cyan `D%d` badge above the V12 logo.
- **Odometer**: under TOTAL.
- **Blinker lights**: on the printed arrows.
- **Warnings**: inside the bezel.
- **Controls**: lined up in the bottom bezel.
- **Car**: the photo was cut out, given a soft shadow and a blue tint, and placed on the road under the V12 logo.

## 6. Test after every step

1. Save and run.
2. Ignition on → about 800 rpm idle.
3. Hold Acc → the digital speed and the needle agree (checked at 98, 120 and 140 km/h).
4. Shift gears → the gear badge and the rpm change.
5. Blinker → the arrow flashes.
6. Above 130 km/h → the overspeed warning lights.
7. Exit → the loop stops cleanly.

## 7. Lessons learned

- **Logic first, graphics second.** The whole redesign never touched the state machine or the physics.
- **Calibrate with measurements, not guesses.** The first try assumed a 270° sweep, and the needle showed 20 when the speed was 35.
- **Large transparent gauges cover other objects.** Use *Find Indicator* from the block diagram to select what is underneath.
- **Set positions in Properties » Appearance** (Left / Top / Width / Height) for pixel-exact placement.

---

## Repository layout

```
car-dashboard.lvproj             LabVIEW project
Main.vi                          state machine + front panel
Physics.vi, Blinker.vi, Warnings.vi   subVIs
Car State.ctl, States.ctl        typedefs
assets/v12/                      V12 dashboard images (background, car, arrows, lights)
screenshots/                     images used in this README
dashboard.vi, Speedo.ctl, Tach.ctl,
FuelGauge.ctl, TempGauge.ctl, tools/   first (older) design, kept for reference
```

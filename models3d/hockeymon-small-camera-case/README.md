# HockeyMON small camera case

The default case uses an **external battery**, **two rear 40 × 40 × 10 mm intake
fans**, and **two continuous USB-C cables** entering through the rear rim. The
lid is closed; the internal battery cradle, retaining bar, large top fan and
fan fairing are omitted.

![Compact case from the rear](docs/images/external_power_rear.png)

![Open case with the retained mechanism and two purchased fan references](docs/images/external_power_open.png)

## Size and retained hardware

| Body envelope | Previous flat-battery case | External-power case |
| --- | ---: | ---: |
| Front to back, X | 248.58 mm | 166.72 mm |
| Across, Y | 231.18 mm | 231.00 mm |
| Closed height, Z | 81.65 mm before top fan | 74.65 mm |

This saves **81.86 mm front to back** and **7 mm in body height**, removes the
entire top fan assembly, and reduces body bounding-box volume by about **39%**.
The existing side knob extends beyond the body envelope.

The camera-side outline, camera positions, cartridge, gears, worm supports,
shaft exit and ±12° physical stops are retained. The rated adjustment remains
±10°, giving 60–80° between the camera axes. The camera and bracket clearances
set the minimum useful height and width. The rear wall is trimmed at X=40 mm;
this leaves room for the internal fans, posts and cable leads without shrinking
the functional mechanism. The shell is still 3.2 mm thick.

The original **bottom bolt seat and captive 1/4-inch nut assembly** remain in
the base. Its position is solved within the shorter shell to keep access clear.
Print the matching new base and lid together; the previous lid is too long.

![Retained bottom mounting seat](docs/images/external_power_bottom.png)

## Cables and cooling

Two **7 mm-wide, round-bottom slots**, 24 mm apart, accept cable jackets up to
**6 mm diameter**. Remove the lid, plug in the cameras, and lay the jackets into
the slots. The lid captures the cables, so connector heads do not need to pass
through the shell. Integral internal ledges have paired 4 × 2.5 mm slots for
small cable ties. Tie the jackets gently and leave a service loop at the
adjustable camera. Each entry reserves a 24 mm straight internal lead.

Fan mounts use **32 mm screw spacing**, **3.4 mm through-holes**, and **36 mm
air openings**. The fans mount inside and blow toward the cameras. Keep loose
cable loops away from their blades and the moving gear. Fan power distribution,
connector sizes and any splitter boards must be checked against the actual
chosen hardware; no electronics or third power entry is modeled.

The two lens openings provide about **2574 mm²** of free exhaust area, versus
**2036 mm²** of gross fan openings. The existing 4.5 mm under-camera gap and
open cartridge floor remain. Final-mesh ray checks retain at least **29.8%**
and **32.5%** unobstructed rear-face coverage for the adjustable and fixed
cameras across the rated yaw range. These are geometric airflow checks,
not measured flow or temperature results. Qualify sustained recording
temperatures and fan noise with the actual cameras, fans and cable routing.

## Build and validation

Run from the repository root:

```sh
make -C models3d hockeymon-small-camera-case
make -C models3d check-hockeymon-small-camera-case check-print-3mf
make -C models3d hockeymon-small-camera-case-renderings
MPLBACKEND=Agg make -C models3d hockeymon-small-camera-case-dim-pdf
make -C models3d check-hockeymon-small-camera-case-dim-pdf-sync
```

The complete **nine-part 3MF** and matching STLs are generated together. The
3MF puts each printable part on its own 250 × 255 mm plate in print orientation.
Purchased fans, cameras and drivetrain references are excluded. Select your
actual printer and material profiles before slicing. The default base is rigid
and the lid is TPU; separate part/material settings remain configurable.

![All nine print plates](docs/images/external_power_print_plates.png)

The build validates manifold solids, the full installed mechanism and service
paths, nut retention, fan envelopes, cable passage and print-bed fit. The
external-power regression also checks drive datums, top-loading cable slots,
open tie slots, solid lid capture and rejection of blocked or blind cable passages.
The guide regression renders explicit, symmetric and automatic fan positions.

The dimension guide is generated from the current source. Its feature catalog
also documents optional legacy configurations. To use an internal battery
again, select a lid-fan mode and enable `REAR_BATTERY_SLOT_ENABLED`; the default
compact rear trim and cable entries apply only in rear-fan mode. Enabling the
optional acoustic cassette requires disabling `REAR_CABLE_ENTRIES_ENABLED` and
revalidating the resulting larger layout.

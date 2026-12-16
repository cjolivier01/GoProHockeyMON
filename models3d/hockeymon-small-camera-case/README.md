# HockeyMON small camera case

The default case uses an **external battery**, **two rear 60 × 60 × 15 mm intake
fans**, and **two continuous USB-C cables** entering through the rear rim. The
lid is closed; the internal battery cradle, retaining bar, large top fan and
fan fairing are omitted.

![Compact case from the rear](docs/images/external_power_rear.png)

![Open case with the retained mechanism and two purchased fan references](docs/images/external_power_open.png)

## Cartridge retention, spring and camera fit

**Print the base, rotating cartridge, spring plunger and both camera brackets
together for this revision.** The old taller pivot and unrelieved tray do
not accept the new retainer. The lid, drive parts, fans, gaskets, cable
clamps and external dimensions are unchanged. Looking down with the lenses
pointing away, the spring guide sits behind the right half of the rotating
cartridge. The plunger presses the rear face so the spring stays straight
and keeps one set of gear flanks loaded as the camera turns.

![Cartridge with the cameras and brackets removed to show the recessed pivot screw and spring guide](docs/images/external_power_retention.png)

### Hardware and installation

1. Fit one **M3 × 3 mm heat-set insert** flush in the stationary Ø8 mm
   pivot. Choose one suitable for the **Ø4.0 × 3.8 mm blind pilot** with
   a 4.8 mm entry. The floor beneath it is 2 mm thick. Keep the outside
   of the journal round and remove any raised plastic. Fit the existing
   **8.5 ID × 16 OD × 0.25 mm low-friction thrust washer** on its land.
2. With the cartridge out, slide the **0.6 mm wire × 6 mm OD × 30 mm
   free-length compression spring** into the guide from the cartridge end.
   Slide the printed plunger in flat end first, flat print face down, with
   the chamfers under the retaining lips. Check it slides freely. The
   rounded end faces the cartridge. Hold it back with a 2 mm pin through
   the slot and the plunger's 2.4 mm hole. Retract about 3 mm beyond its
   zero-yaw position, leaving about 17 mm of spring length.
3. Seat the cartridge at zero on the pivot and stop pin before fitting
   the purchased wheel. Fit a **[3.2 ID × 12 OD × 0.8 mm fender washer](https://belmetric.com/content/A-PDF_Drawings/WFE3X12SS.pdf)**
   and **[M3 × 4 mm ultra-low-head screw](https://www.nbk1560.com/images/ja-JP/product/lowsmallheadscrew/SEC-TBZ/SEC-TBZ_1.pdf)**
   (head at most 0.8 mm high and 7 mm across) from above. Snug the
   screw fully against the fixed post. The washer overhangs the stepped
   bore by 1.875 mm per side and clears the tray by 0.15 mm nominal,
   0.20 mm seated. The new recess leaves 2 mm of journal engagement.
   The head clears the seated camera by only **0.25 mm**. Check the real
   hardware with a straightedge across the camera seats. A taller head,
   proud insert, warped washer or burr can lift the camera or lock the tray.
4. Control the cartridge as you release the pin. Check the motion by
   hand, then hold the cartridge at zero while lowering the wheel and cap
   as described below. For removal,
   return to zero and hold the plunger back before lifting the cartridge.
   Keep control of the plunger as it leaves the open end.

The CAD sweep gives **16.66–27.52 mm installed length** between physical
stops, with a positive **14.09–29.14 mm** moment arm for the contact force.
Use a spring with **solid length at most 13 mm** and rated working travel
of at least 13.4 mm. Wire, OD and free length alone do not establish spring
rate or solid length. Check coil spacing at the short end and continuous
contact at the long end. A stiff spring can overload the teeth. Try the
full travel with the knob before installing cameras and stop if it binds.

### Upper pads and cable

| Bond to the underside of the printed bracket | Free thickness including adhesive | Nominal take-up on seating |
| --- | ---: | ---: |
| Fixed camera, one 7 × 4 mm high-grip foam pad centered on each rail | 1.0 mm | 0.25 mm each |
| Rotating camera, one Ø13.6 mm compliant disk with thin PTFE facing the camera | 1.0 mm total | 0.20 mm |

Use resilient foam and leave the camera-facing surfaces unglued. The fixed
pads are 62 mm apart. The stationary center pad holds the other camera
down against both cartridge seats while its PTFE face lets the camera turn.
The seated value allows for 0.05 mm of downward travel onto the thrust
washer. The old 0.25 mm disk alone leaves a gap. Install both brackets
with the existing M3 thumbscrews and tighten evenly to the post faces.

The fixed camera's right-side USB tee can stay plugged in as the bracket
drops over it. The open notch clears a **12 mm wide × 12 mm high tee
projecting 12 mm** from the camera (about 2 mm beyond the measured
projection). An **8 mm diameter** vertical passage is checked **7 mm
out** from the side. Route the lead straight up, then outboard and back
under the closed lid toward the existing rear entries. The model checks
a 6 mm cable with a 12 mm centerline bend radius around the bracket.
Leave the free run clear of the fan and check the actual cable's bend
radius. There is no new opening through the lid.

![Green USB tee and initial cable bend with the case hidden](docs/images/external_power_usb.png)

Check pad contact with thin paper strips at both fixed rails and under
the sliding disk. With the screws seated, all three should resist a pull.
Check for rocking at each lens, free button travel, and steady motion
through both stops with cables fitted. Correct pad thickness if a strip
slides free or the camera binds. The model verifies geometric take-up
and contact area. Actual pressure, bracket flex, wear, gear backlash
under vibration and cable stiffness still need a bench test.

## Size and retained hardware

| Body envelope | Previous flat-battery case | External-power case |
| --- | ---: | ---: |
| Front to back, X | 248.58 mm | 166.72 mm |
| Across, Y | 231.18 mm | 231.00 mm |
| Closed height, Z | 81.65 mm before top fan | 74.65 mm |

This saves **81.86 mm front to back** and **7 mm in body height**, removes the
entire top fan assembly, and reduces body bounding-box volume by about **39%**.
The existing side knob extends beyond the body envelope.

The camera-side outline, camera positions, pivots, gears, worm supports and
shaft exit are retained. The adjustable camera now travels **−5° to +20°**
relative to its original zero pose, giving **65–90° between the camera axes**.
The rated span is 25°; physical stops are at **−7° and +22°** (63–92° separation).
The cartridge's stop slot and lower wheel pocket follow this asymmetric sweep.
Its lower outer corner is reshaped to the existing cavity, retaining a 5 mm
tray frame around the ventilation openings.
Local base relief clears the cartridge through both physical stops. Its
front-wall pockets have **45° sloping roofs**, removing the unsupported ledge
below the adjustable camera opening. Both clearance passes are constrained
to the original cavity, preserving the **3.2 mm nominal outer wall** instead
of cutting a slot through the lower front. The sloped relief stays inside
that skin, preserving the full camera travel and external case size.

The detail below is a **cropped lower 18 mm section** around the adjustable
camera; the complete base retains the upper wall and camera opening.

![Closed lower front wall below the adjustable camera](docs/images/external_power_front_wall.png)

The lens
mouths are 62 × 60 mm; the adjustable mouth is recessed another 2.5 mm to
retain lens protrusion at the wide end. The lid carries the matching upper opening.

The camera and bracket clearances set the minimum useful height and width.
The rear wall remains at X=40 mm and the shell is still 3.2 mm thick. Placement
uses the original enclosure reference envelope; increasing travel cannot silently
grow the case. The complete installed motion and service paths are validated.

The original **bottom bolt seat and captive 1/4-inch nut assembly** now sit
**11.585 mm farther forward**, toward the cameras, to bring the support closer
to the front-heavy load. The mount moves from **X=−5.014 mm to X=−16.599 mm**
and stays on **Y=0**, the exact left/right centerline. Its preferred position is
the case's fore/aft midpoint; a nearby camera-bracket post limits forward travel.
This moves the support toward the load without claiming an exact balance point
for the purchased cameras, fans and cables.

The **38.25 mm outer support rim** merges into the bracket-post root. The
**24 mm raised nut boss** permits at most **0.4 mm of edge overlap** with the
post's widest profile; its protected interior, nut pocket, snap lips and bolt
passage remain clear. The post remains intact, and the support retains the
same floor, seat and nut-holder dimensions. Tilted optional mounts retain the
original full-rim post clearance.

The detail below shows only the **lower 18 mm** as a section; the actual bracket
posts retain their full height.

![Lower 18 mm section showing the outer rim joining the bracket post beside the raised nut boss](docs/images/external_power_mount.png)

Upgrades from the earlier 40 mm fan / 60–80° case also require the
matching wider-travel lid and both 62 mm fan gaskets.

![Retained bottom mounting seat](docs/images/external_power_bottom.png)

## Two-screw lid retention

The lid uses **two outer M3 screws**, the existing hidden front anchor and the
perimeter locating lip. The retained post centers are **X=1 mm, Y=±95 mm**,
190 mm apart, matching the outer pair from the four-screw lid. Removing the
inner pair clears the space directly in front of the rear fans without changing
the **166.72 × 231.00 × 74.65 mm** body envelope.

Both posts sit beside the **60 mm fans and 62 mm gaskets**, with 3.75 mm from
the post surface to the gasket's outer side. Any lid post that overlaps a fan/
gasket footprint must be at least **50 mm from the inner rear wall to the nearest
post surface**. The solver reserves the larger fan/gasket width plus 1 mm on
each side and enforces that rule for both automatic and manual placement.
The rule applies to lid posts; it does not reserve space for thicker fans among
the cameras and other internal hardware.

Engage the front anchor, lower the lid into its lip and tighten the two screws.
The anchor and wide screw spacing make two screws a reasonable retention layout;
actual TPU rear-edge/corner flex still needs a print check. The wider-range
revision retains this two-screw layout and the 50 mm rear fan reservation rule.

## Pinion-gear post

The print project includes `hockeymon_small_camera_case_pinion_gear_post.stl`:
the original camera case's **4 mm shaft**, **26.75 mm overall length**, and
**8 mm-diameter × 4 mm integral top collar**, without dimensional changes.
It prints with the collar flat on the bed and the shaft pointing up, on its
own red PETG-HF plate with four walls, 100% infill and no supports.

Before installation, slide the removable upper bearing cap onto the post
from its free end, then slide on the purchased wheel. Lower that whole stack
into the base journal, phase the teeth with the worm and fasten the cap's two
M3 screws. The integral collar cannot pass through the cap's bore, so the cap
must go on before the wheel. The complete insertion path is checked in the build.
Verify free rotation and wheel retention with the printed post.

This post is included for the default direct-wheel drive. The optional legacy
coaxial printed-pinion configuration still uses a metal shaft with a filed flat.

## Cables and cooling

Two **7 mm-wide, round-bottom slots**, 24 mm apart, accept cable jackets up to
**6 mm diameter**. Remove the lid, plug in the cameras, and lay the jackets into
the slots. The lid captures the cables, so connector heads do not need to pass
through the shell. Each cable has its own reusable **23 × 10 × 3 mm red PETG-HF
clamp bar**, secured by two **M3 × 12 mm DIN 7991 flat-head screws** into heat-set inserts
in the base. The holes are **3.4 mm clearance**, on **14 mm centers**, with
**6.4 mm / 90° countersinks**. The two bars print flat together with four walls,
100% infill and no supports.

![Reusable cable clamps, with one bar lifted to show the inserts](docs/images/external_power_cable_clamps.png)

Install **four short M3 heat-set inserts**, about **5 mm long**, in the base's
**4.0 mm pilot × 7.0 mm deep** blind pockets with **4.8 mm entry flares**. Check
the insert supplier's recommended pilot size before installing; adjust the
configurable pilot if needed. Seat inserts flush with the support face. The
illustrated brass inserts and screws are purchased-hardware references.

The bars accommodate **4–6 mm cable jackets** independently. Their supports
hold the cable 3 mm below its rim-entry center and farther inward than the old tie ledges, leaving a gentle
bend up to the original rim slots. Flat screw heads remain below the existing
lid; **socket-head screws do not fit this stack**. The specified [DIN 7991 M3 heads](https://s3.amazonaws.com/sbs.pod/CDS/CDS_DIN_7991_V1.pdf)
are 5.7–6.0 mm across; larger heads require different countersinks. The 7 mm
pocket depth reserves screw-tip clearance for length/head tolerances and
light jacket compression across the supported diameter range. Tighten both sides evenly, only until the cable resists a gentle
tug; do not flatten the jacket. Leave a service loop at the adjustable camera.
Thinner cables need a suitable soft sleeve to reach the supported diameter.
Actual cable stiffness, jacket grip and heat-set fit still need a bench check.

To remove a cable, open the lid, unscrew its bar and lift the jacket out of the
rim slot. No disposable ties are needed. The existing reusable clamp bars
and their hardware remain compatible with the wider-range base.

Fan mounts use **50 mm screw spacing** and **55 mm air openings**. Each internal
62 mm square pad now provides at least **7 mm of total wall/pad thickness**.
Install **eight M3 × 5 mm heat-set inserts from outside**, four per fan, into
**4.0 mm pilot × 5.5 mm-deep pockets** with **4.8 × 0.6 mm entry reliefs**.
The remaining **1.5 mm backing** has a **3.4 mm screw-clearance passage**.
Use the insert supplier's recommended pilot diameter if it differs from 4.0 mm;
heat-set fit still needs a print check. The additional pad thickness grows inward,
keeping the case's external dimensions unchanged. A 45° lower ramp supports
the added thickness during printing.

Install fan screws **from inside**, through the fan and 2 mm gasket into the
inserts. The 5 mm inserts seat flush with the outside rear face. Select screw
length for the actual fan, gasket compression, pad stack and desired thread
engagement; do not assume the previous through-bolt length. The fans mount
inside and blow toward the cameras. Their centers are **Y=±55 mm, Z=37 mm**;
this keeps the larger frames clear of the USB clamp bars. Local rear lid-lip
reliefs clear the taller pads and gaskets while retaining the roof and two screws.
The 50 mm pattern follows the [60 mm fan reference mounting dimensions](https://www.noctua.at/en/products/nf-a6x25-pwm/specifications);
the configured fan thickness is the requested **15 mm**. Keep loose
cable loops away from their blades and the moving gear. Fan power distribution,
connector sizes and any splitter boards must be checked against the actual
chosen hardware; no electronics or third power entry is modeled.

The two lens openings provide about **3628 mm²** of free exhaust area, versus
**4752 mm²** of gross fan openings. The existing 4.5 mm under-camera gap and
open cartridge floor remain. The larger lens mouths retain the configured
**0.75 minimum exhaust/inlet area ratio** with the larger fans. Final-mesh ray
checks also verify unobstructed rear-face coverage for both cameras across the
rated range. These are geometric airflow checks, not measured flow or temperature
results. Qualify sustained recording
temperatures and fan noise with the actual cameras, fans and cable routing.

## Lid artwork and materials

The closed lid carries the same **HockeyMON lettering, crossed hockey sticks,
puck and four blocks** as the sports-camera lid. The **0.8 mm flush orange
inlay** faces the camera openings and prints together with the purple lid.
The case dimensions and mechanical interfaces are unchanged.

![Purple lid with orange HockeyMON artwork](docs/images/external_power_lid.png)

| Project filament | Printed parts | Material / color |
| --- | --- | --- |
| 1 | Base | White Bambu PETG HF |
| 2 | Camera clamps, cable clamps, rotating cartridge, spring plunger, bearing caps and pinion-gear post | Red Bambu PETG HF |
| 3 | Lid body | Purple Bambu TPU for AMS |
| 4 | HockeyMON lettering and all symbols | Orange Bambu TPU for AMS |
| 5 (external feed) | Both fan gaskets | Black TPU 85A, custom 0.4 mm profile |
| 6 | Worm-shaft thumb knob | Green Bambu TPU for AMS |

The project embeds the **Bambu Lab P1S 0.4 nozzle** machine settings and
**0.20 mm Standard** process. Its PETG-HF and TPU-for-AMS settings come from
[Bambu Studio's bundled BBL profiles](https://github.com/bambulab/BambuStudio/tree/master/resources/profiles/BBL); the P1S-compatible TPU preset is named
`Bambu TPU for AMS @BBL X1C`. The checked-in settings snapshot includes
standard-flow temperatures, speeds, cooling and start/end G-code, rather
than only preset names. Map each active plate’s materials to the actual AMS
spools; project filaments 1–4 and 6 use AMS. The green TPU knob prints on its own
plate, so it can use a swapped AMS spool without requiring a second AMS.
Each of the six project filaments has a distinct color.
Filament 5 is for external feed when printing the gasket plate. Physical
color-transition quality, lid fit and noise reduction still need a print.

Legacy lid-fan or sloped-lid configurations omit the artwork. Optional
flexible boot seals and TPU fan covers retain purple TPU for AMS.

## Internal fan gaskets

Two **62 × 62 × 2 mm black TPU 85A gaskets** fit between the base's internal
fan pads and the **15 mm fans**. The mounting stack extends **17 mm inward**
from each thickened pad. The case's width, depth and height are unchanged.
Each flat gasket keeps the **55 mm airway**, **50 mm screw spacing** and
**3.4 mm screw-clearance holes**. Allow an additional 2 mm of screw grip length
and tighten only enough to seat the gasket; screw clamping can transmit noise.

Both gaskets share a dedicated plate with **2% gyroid sparse infill**, one wall,
and two top/bottom layers at 0.20 mm. The skin-thickness overrides are zero so
the slicer leaves the requested sparse core inside the 2 mm thickness; the
skins and perimeter still contribute more material than the 2% core setting.

Use external feed for this soft TPU. The **custom P1S 0.4 mm profile** derives
from Bambu's TPU 85A settings (225 °C, 2.2 mm³/s maximum flow). Bambu's supplied
TPU 85A preset lists 0.6/0.8 mm nozzles, so this 0.4 mm adaptation needs print
calibration. It is separate from the lid's TPU-for-AMS material.

## Build and validation

Run from the repository root:

```sh
make -C models3d hockeymon-small-camera-case
make -C models3d check-hockeymon-small-camera-case check-print-3mf
make -C models3d hockeymon-small-camera-case-renderings
MPLBACKEND=Agg make -C models3d hockeymon-small-camera-case-dim-pdf
make -C models3d check-hockeymon-small-camera-case-dim-pdf-sync
```

With Bambu Studio's CLI installed (`bambu-studio`, plus `xvfb-run` on a headless
Linux machine), also run:

```sh
make -C models3d check-hockeymon-small-camera-case-supports
```

This slices the actual base plate with supports disabled and rejects slicing
warnings or support toolpaths. It uses a temporary copy of the project and an
isolated slicer data directory. The generated project's support settings remain
unchanged; disable supports for the base when using this orientation. The
0.20 mm Standard / P1S 0.4 mm project was checked with Bambu Studio 02.09.02.62;
physical print quality still needs verification.

The complete **twelve-plate 3MF** and **sixteen matching STLs** are generated together.
The lid body and artwork form one compound object on the same plate. The
cartridge and plunger share one red PETG-HF plate, the two cable clamps share another,
and both gaskets share the last plate. All plates
use the P1S 256 × 256 mm bed and its excluded front-left corner. Purchased fans, cameras and drivetrain
references are excluded. Use the 3MF to preserve the lid's material assignments;
the separate artwork STL shares the lid STL's print coordinates.

![All twelve print plates](docs/images/external_power_print_plates.png)

The build validates manifold solids, the full installed mechanism and service
paths, nut retention, fan envelopes, cable passage and print-bed fit. The
final lower-front-wall check also verifies a continuous 2.2 mm-thick core
inside the nominal 3.2 mm skin below the camera openings; the 0.5 mm margins
allow the loft surfaces and shallow assembly reliefs. Its regression checks the exported base and rejects
deliberate 1 mm through-holes that still pass single-shell manifold validation.
The external-power regression also checks drive datums, top-loading cable slots,
insert pockets and blind floors, clamp/screw/driver clearances, removable bars,
4–6 mm cable bends, solid lid capture and rejection of blocked or blind cable passages.
The guide regression renders explicit, symmetric and automatic fan positions.
The post regression compares its delivered STL with the original camera case's
shaft/collar mesh and checks the collar-down print orientation.
The lid regression checks the two bores, closed former holes, unchanged envelope
and rejection of manual/automatic posts inside the 50 mm fan reservation.
The range regression checks both actual asymmetric stop contacts, unchanged
pivot/envelope dimensions, outside insert access, retained pilot walls and
backing shoulders, including rejection of a pilot drilled through its shoulder.
The bottom-mount regression checks forward travel, rim/post fusion, the 0.4 mm
boss-edge limit, intact post-root material, nut/bolt access, rejection of excess
overlap in manual placement, and the conservative tilted-mount fallback.

The dimension guide is generated from the current source. Its feature catalog
also documents optional legacy configurations. To use an internal battery
again, select a lid-fan mode and enable `REAR_BATTERY_SLOT_ENABLED`; the default
compact rear trim and cable entries apply only in rear-fan mode. Enabling the
optional acoustic cassette requires disabling `REAR_CABLE_ENTRIES_ENABLED` and
revalidating the resulting larger layout.

# HockeyMON sports camera

The main shell remains **204 × 188 × 54 mm**, or 56.3 mm tall including the access hatch. The elliptical nose, rounded tray and rolled lid enclose two cameras and a **left/right-centered Orin NX**, with its connectors still flush with the rear panel. Power is external; there is no internal battery or battery hold-down. The centered bottom inlet follows the controller. Exhaust vents on both flanks let air leave on either side.

Continuous **recessed perimeter channels** in the base and lid replace the three exposed locating ridges. The middle sleeve has tapered 1.5 mm tongues, with 0.30 mm side clearance and 0.20 mm end clearance. The channels sit behind the outer rim and follow the curved nose, sides and rear; camera openings, rear-panel opening and screw bosses have the necessary local reliefs. Six recessed M3 × 40 screws clamp the stack. The tripod/pole socket is exactly on the left/right centerline, at **X=0, Y=−19 mm**, about 12 mm forward of the body midpoint. This keeps the mount support clear of the cooling inlet. Four Ø14 × 8 mm rubber feet add 7.65 mm below the tray; the front knob adds about 9.3 mm to the body depth.

Looking down with the lenses pointing toward the top of the page, **the left camera rides on a geared cartridge**. Turn the knurled knob between the lenses with the enclosure closed. The drive has three gears, the same set and arrangement as `hockeymon-camera-case`: the original HockeyMON case’s matched single-start module-0.5 worm, its purchased 30-tooth brass wheel, and the printed sector on the cartridge. The wheel turns on a Ø4 mm steel spindle and its hub set screw bears on a flat filed along that spindle. Its own 6 mm tooth band drives the sector directly — there is no printed gear between them. The sector stands on a rim that reaches up to the brass band and has a 110-tooth pitch circle, so one worm start gives a 110:1 drive and 3.27° of yaw per knob revolution. About 7.3 turns cover the nominal 58°–82° separation range. At the 70° center setting, a 75° horizontal field gives about 5° of overlap at long range. If the 56° sensor axis runs horizontally in the installed orientation, the center setting leaves about a 14° gap (about 2° even at the closest stop). Check both live views against a distant reference in the intended capture mode. A pin and arc slot provide mechanical stops. Each camera and lens lifts out on its own carrier with all four PCB screws in place.

The purchased wheel is cut for a worm, so its teeth lean 2.25° across the 6 mm face (±1.12° from mid-face) rather than standing parallel to the printed ones. The sector flanks are drawn back 0.60 mm radially to absorb that, the same allowance `hockeymon-camera-case` uses for its own direct mesh. The printed teeth are trapezoidal rather than involute, again as in the camera case: a module-0.5 involute tip tapers to 0.28 mm, well under one 0.42 mm extrusion bead, so the sector draws 0.78 and 0.40 of the circular pitch at root and tip. The tip fraction is narrower than the camera case's 0.46 so the tooth can stand 0.70 mm proud instead of 0.50 and still fit the wheel's tooth space. That matters: a 1-module addendum only reaches 0.40 mm into the wheel, while the stage journal, the spindle journal and the permitted stage tilt can open the centres by about 0.40 mm between them, so the pair could be pushed out of mesh by its own bearing play. As drawn the mesh is 0.60 mm deep and the two gears only free-run once the centres open **0.58 mm**. Flank thickness runs 0.51 mm at the tip to 0.76 mm where the brass addendum reaches, and total yaw backlash is 0.18°. The single-start worm is self-locking, so that play appears only when the knob reverses, not in the aim it holds. Treat the direct mesh as a prototype and turn the drive by hand from stop to stop before closing the case. Two things to check on the actual wheel first, because the reference model draws it as a straight band and cannot see either:

- **Is the wheel throated?** A single-enveloping wheel's tip radius varies across its face, so it would meet the flat printed rim only near the band edges, or crowd it near them. Measure the tip diameter at mid-face and over the rim edges. If they differ by more than about 0.3 mm, expect contact to concentrate at one height and check for a rub before running the drive under load.
- **Printed tooth thickness.** The slicer lays the flank as two overlapping perimeters with no thin-wall compensation, so a sector tooth typically comes out a few tenths thick. The 0.60 mm backoff is sized for that, but if the knob is stiff, scrape or sand the flanks rather than forcing it.

The sector is now the weakest tooth in the train and it is part of the turntable that carries the camera, where the old printed pinion was a sacrificial ten-minute reprint. About 6 N of finger force on the knob is enough to reach the tooth's working stress, so stop turning when a travel stop takes up rather than forcing past it.

## Hardware fit

| Component | Model and mounting dimensions |
| --- | --- |
| Cameras | Two Arducam **B0273** Jetson IMX477 modules with the 3.9 mm **motorized-focus** M12 lens, 75° horizontal × 56° vertical FOV. The 38 × 38 mm PCB fits the **34 × 34 mm** outer mounting pattern. Arducam specifies a Ø14 × 18.67 mm lens. [B0273 mechanical specifications](https://www.arducam.com/arducam-12mp-imx477-motorized-focus-high-quality-camera-for-jetson.html) · [Jetson motorized-focus camera table](https://docs.arducam.com/Nvidia-Jetson-Camera/Motorized-Focus-Camera/Motorized-Focus-Camera/) |
| Controller | Jetson Orin NX on NVIDIA **P3768-0000** reference carrier with the developer-kit heatsink and fan. The 100 × 79 mm PCB bolts down through the four Ø2.75 mm developer-kit stand holes, an **86 × 58 mm** rectangle. In NVIDIA’s top view with I/O along the bottom, the holes are 4 and 90 mm from the left and 17 and 75 mm from the I/O edge. [NVIDIA mechanical drawing](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf#page=33) · [P3768 A04 fabrication files](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_reference_design_files_a04_20230320.zip) |
| Power | External supply; the case contains no power bank. Use NVIDIA's compatible barrel supply or a USB-C PD bank and fixed 15 V, 3 A trigger lead as described below. |

The P3768 mounts **upside down**, centered at X=0, with its component side on four 32.43 mm standoffs above the floor. The fan faces a seven-slot **bottom inlet** directly underneath it, with about 945 mm² of open area. A short baffle ends 0.8 mm below the cooler. Air enters between the feet and exits through four rows of ten teardrop vents on each flank. Keep the inlet clear of tripod plates, fabric and standing water. The rear I/O plate retains its 2.8 mm tabs, 4.1 mm engagement, 2 mm track walls and 0.30 mm sliding clearance. Its connector apertures keep 0.40 mm nominal clearance per side and their mating faces remain within 0.16 mm of the panel exterior. [NVIDIA reference assembly](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_3d_step_model.zip/)

For a portable supply, use a fixed **15 V USB-C PD to 5.5 × 2.5 mm center-positive barrel** lead rated for 3 A, connected directly to the exposed rear barrel jack. The controller's USB-C data connector is not its power input. Set the NX to the requested **25 W module profile**; carrier, cameras and cooling add to that figure. The external bank needs a USB-C output that maintains 15 V/3 A while a separate USB-C input charges it and USB-A runs the optional fan. Check charger connection/disconnection under load: advertised pass-through charging alone does not guarantee uninterrupted output. The bank's charging connector stays accessible outside the case. A small rear split notch is available for the optional fan lead; use a snug grommet or plug when unused. [NVIDIA carrier power details](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) · [Power modes](https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules/)

The external **AOHI Starship 40,000 mAh / 140 W** is a capacity candidate: [Amazon listing](https://www.amazon.com/dp/B0D7LZLR5Y), [manufacturer](https://iaohi.com/products/starship-140w-40-000mah-power-bank). Its dedicated USB-C input and separate USB-C/USB-A outputs have been tested operating together. About 144 Wh nominal, budgeted at 80% usable, allows roughly **2.6–3.3 hours at a 35–45 W whole-system draw**, excluding the optional fan as requested. This is an estimate, not a measured runtime for this assembly; uninterrupted charger hot-plug still needs a bench test. Amazon price and stock were not verifiable. [Combined-port test](https://www.chargerlab.com/review-of-aohi-starship-40000mah-140w-power-bank-2)

Fit two compatible 22-pin, 0.5 mm pitch CSI ribbons with enough slack for the full yaw sweep. Route them between the electronics bays with a shallow loop at each camera and keep the ribbons below the lid and clear of the Jetson fan. CAM0 is a two-lane port. Follow Arducam’s B0273 camera and focus-driver instructions for the installed JetPack release. Verify both streams and independent focus control together. [Arducam Orin Nano/NX camera setup](https://docs.arducam.com/Nvidia-Jetson-Camera/Nvidia-Jetson-Orin-Series/NVIDIA-Jetson-Orin-Nano%26NX/Quick-Start/)

## Build and print

```sh
make -C models3d hockeymon-sports-camera
make -C models3d hockeymon-sports-camera-renderings
```

For this revision, print **the base, middle band, lid, rear I/O plate and new yaw retainer**. The centered controller, moved case screws and recessed channels require the four shell parts as a matched set. Existing camera carriers, turntable, hatch, lens housings, boots, drive parts and feet remain compatible with the preceding direct-drive revision. Remove the old battery bar; it is no longer included in the print project. The case envelope and camera heights are unchanged.

The build writes `generated/hockeymon_sports_camera.3mf` and 16 individual watertight case-part STLs in the same directory. The 3MF opens in Bambu Studio with the **Bambu Lab P1S 0.4 mm nozzle** preset. It has five 256 × 256 mm plates, clears the 18 × 28 mm front-left exclusion zone, and has separate material slots for PETG and 95A TPU. The base, middle sleeve and lid each occupy a plate alone. For headless slicing, load the P1S printer and process presets, both filament presets, and a build plate compatible with those materials.

Two additional watertight STLs, `purchased_worm_reference.stl` and `purchased_worm_wheel_reference.stl`, reproduce the **nominal purchased drive geometry used by the motion checks**. They are also packaged together in `purchased_drive_fit_references.3mf`, separately from the case parts. The worm stands on its plain hub; the wheel stands tooth-band down. Both have 4 mm shaft bores. These are fit-check surrogates, not replacement working gears or manufacturer-certified CAD: the wheel uses a 20° involute approximation with 0.12 mm pitch-circle tooth thinning and the modeled lead across its face, without a measured throat profile. Small module-0.5 tooth details may be lost with a 0.4 mm nozzle. Use them to inspect shaft, hub and housing placement; confirm tooth contact with the actual matched metal pair. `drive_mesh.png` shows their installed relationship to the printed turntable sector. The checks compare both exported references with the meshes swept through a complete worm revolution and the full camera yaw range.

A slicer such as Bambu Studio saves over the project it opened. The next build keeps such a save beside the project as `hockeymon_sports_camera.slicer-<date>-<time>.3mf`, with its printer, filament and support settings, and writes the generated project again. Use **Save Project As** to choose the name yourself; `make clean-hockeymon-sports-camera` deletes a save that is still at the project path.

In Blender, open `hockeymon_sports_camera_blender.py` in the Text Editor of a scratch scene and choose **Run Script**. It replaces the scene objects and writes the same print files, plus a ready-to-open assembled `generated/hockeymon_sports_camera.blend`. Saving this copy does not change your current Blender file's path.

The assembled scene retains a **Purchased Drive Hardware** collection containing the worm, 30-tooth wheel (the pinion in this direct-drive arrangement), **Ø4 × 29 mm idler shaft**, input shaft, set screw, thrust washers and rotary seal in their installed positions. There is no separate coaxial printed pinion in this design. Hide `Lid` and `Access Hatch` in the Outliner to inspect the mechanism, or select the hardware collection's objects and use **Numpad /** for Local View. Exporting restores every reference to its installed pose and leaves it visible. The worm, wheel and idler shaft stay out of the main case print plates; the existing input-shaft print surrogate also serves as the scene's input shaft.

| Plate | Material | Parts | Minimum footprint gap |
| --- | --- | --- | --- |
| 1 | PETG | Lower tray only | — |
| 2 | PETG | Middle sleeve only | — |
| 3 | PETG | Lid only | — |
| 4 | PETG | I/O plate, hatch, both carriers, both lens housings, turntable, bridge, knob, retainer, reference shaft | 13 mm |
| 5 | 95A TPU | Both lens boots | 24 mm |
| Separate reference project | PETG | Nominal purchased worm and wheel | 20 mm |

The Ø4 × 58 mm worm input shaft is also printed upright for reference only; use the specified steel shaft in the working drive. The band prints upright: its side vents, shaft passage and seal pocket end in 45° roofs, and the tongue-to-wall transition is tapered for printing. With supports enabled, a slicer may still add a few layers of interface under the lower corners of the two lens-socket lands.

The yaw retainer prints broad lip down, without supports; use four walls and solid infill for this small part. The tray and band print upright, the lid and I/O plate exterior-down, the carriers lens-side down, the turntable sector-rim up on its flat underside, and the lens housings and boots flange-down. The turntable's rim is a 13.3 mm cantilever that meets its web at a square corner. At the owner's settings the part slices about 79% dense, but give it at least four walls so the tooth flanks come from perimeters rather than infill. Both boots use the same geometry. In PrusaSlicer use Classic perimeters for the tray and a 6 mm brim on the narrow middle band; its dedicated plate leaves space around the full footprint. The exterior rolls grow from their flat print faces at 45° or steeper.

The rendering target generates closed, open, underside intake, rear-panel, exploded worm-drive, installed gear mesh, labeled wheel-and-sector and yaw-retention sections, and exploded bellows views, plus overviews of both packaged projects. The section in `generated/yaw_retention.png` shows what holds the turntable down; `generated/shell_channels.png` shows the actual perimeter mating faces. Inspect the vent roofs in `generated/band_vents.png` and the lower bolt openings in `generated/carrier_access.png` (fixed carrier on the left).

## Lens boots and rain exposure

Each boot has two flexible convolutions. Its outer flange slides into a 2.05 mm groove in the case, where a continuous TPU bead compresses against a rigid land. Its inner cuff stretches from Ø25.9 mm over the **Ø26.4 mm printed lens housing**. The housing moves with the camera on its carrier while the motor and lens move freely inside. A separate **Ø25 × 2 mm flat optical glass window**, one per camera, sits against the housing and snaps under the boot’s front lip. Use clear optical windows with finished edges. The motorized barrel stays behind the glass throughout the modeled focus allowance.

Print the boots with continuous perimeters (0.4 mm nozzle, 0.42 mm extrusion width and 0.2 mm layers). Check for pinholes, especially at the layer seam. Seat each window and check that its retaining lip covers the full circumference. Fit a **40 mm ID × 1.5 mm O-ring** in the top hatch groove. A 4 × 10 × 4 mm rotary lip seal surrounds the polished knob shaft. The bottom inlet, side vents, rear ports, power lead and shell joints still limit rain resistance. Before installing electronics, place dry paper inside and spray the assembled lens openings at center and both yaw stops. Check the glass, cuff and flange interfaces separately. Physical spray, focus and thermal tests are pending.

## Front drive hardware

| Qty | Part |
| --- | --- |
| 1 pair | The original case’s matched module-0.5, single-start Ø10 × 20 mm worm and 30T Ø16 mm wheel, both with 4 mm bores and hub set screws. The worm has a 15 mm threaded band and 5 mm hub. The wheel has a 6 mm tooth face and 6 mm hub. |
| 1 each | Ø4 mm ground rod cut to **58 mm** for the input and **29 mm** for the idler. Leave the input’s seal track round and polished. File one 0.50 mm deep flat from **2.55 mm above the lower end all the way to the upper end** of the 29 mm spindle, for the wheel’s hub set screw. The bottom 2.55 mm stays round in the lower journal. |
| 2 | 4 mm ID × 8 mm OD × 0.5 mm thrust washers, one either side of the brass worm. |
| 1 | Rubber-covered 4 × 10 × 4 mm rotary shaft seal, [DDS 4104VC dimensions](https://www.grainger.com/product/DDS-Rotary-Shaft-Seal-1-Lip-53XA27). |
| 2 | M3 × 12 mm screws, washers and 8 mm M3 heat-set inserts to retain the upper idler bridge. |

## Assemble

1. Install **ten 8 mm M3 inserts**: six lid posts, two idler bridge posts and two hatch pockets. Fit **five 5 mm M3 inserts**: two fixed-camera bosses, the yaw pivot and the two turntable bosses. All M3 pilots are Ø4.1 mm. Fit **four 5 mm M2.5 inserts** in the controller's Ø3.5 mm pilots. Seat the hatch inserts flush with the lid's top face.
2. Fit the rubber feet, then seat the sleeve's lower tongue in the base channel. Remove NVIDIA's plastic stand. Fit both CSI ribbons before lowering the inverted controller, sliding the I/O plate onto its connectors and lowering the board and plate together. Use **M2.5 × 8 screws with 0.5 mm washers**. Route both ribbons clear of the fan baffle.
3. Install the turntable's two 5 mm M3 inserts from underneath until they seat on their shoulders, about 0.10 mm below the running face. Place the turntable over its pivot and stop pin. Fit the **printed yaw retainer**, broad lip down, followed by a normal **3.2 × 7 × 0.5 mm M3 washer** and **M3 × 8 screw**. Tighten against the fixed post; do not leave the screw loose to permit rotation. The cap's lip overlaps the turntable with 0.10 mm running clearance. Check free travel before fitting the camera carrier.
4. Lower the 29 mm steel idler spindle into its floor journal. Fit the purchased brass wheel with its teeth down, hub up and lower face on the boss. Tighten the hub set screw against the spindle flat. Fit the upper bridge, blind journal down, using **two M3 × 12 screws and washers**.
5. Press the rotary seal into the front boss with its sealing lip toward the exterior. The pocket's 45° roof leaves a small notch above the seal; pack it with grease or sealant if spray must be kept out there. Lightly lubricate the lip with a compatible grease. Place the worm and two thrust washers between the base pedestals, with the worm's plain hub **toward the front**. Slide the deburred **58 mm steel shaft** through the seal, journals, washers and worm. Press the knurled knob onto the projecting shaft to about **5.6 mm engagement**, leaving it about **0.85 mm clear of the nose boss**, and tighten the worm's set screw. Check engagement and free rotation from stop to stop before installing the cameras. The nominal 3.90 mm blind knob socket is an interference fit on a measured 4.00 mm shaft; check this fit on the loose parts first.
6. Assemble each camera on the bench with its CSI connector on the side edge nearest the middle band. With the lens facing the carrier, hold the board about 3.4 mm above the posts, slide the lens through the frame, then lower the board into the slot in the foot. Place the printed lens housing on the front. Insert four **M2 × 12 flat-head screws** from the lens side and fit washers and nuts against the back of the board. The foot's side cutaways give a 6 mm OD nut driver straight access to the lower nuts. Push the TPU cuff around the housing, then seat the optical window under the TPU lip.
7. Lower each populated carrier into place with its boot flange in the sleeve groove. On the adjustable carrier, the foot's two counterbores drop over the turntable's insert bosses; the bolts set the final position. Hold the loose ribbon toward the side wall while tightening the foot screws from above. Use **two M3 × 8 button-head screws and Ø7 washers** on the adjustable carrier, and **two M3 × 10 screws and Ø7 washers** on the fixed carrier. The specified washers preserve screw-tip clearance. Curve the ribbons back toward the controller, leaving slack at both yaw stops.
8. Press the **11.11 mm across-flats × 5.56 mm thick 1/4-20 nut** past the six retaining tabs. Its shoulder and snap tabs retain it without adhesive. The mount is centered left/right and sits forward of the inlet; use a pole end or compact tripod head that leaves the inlet exposed.
9. Fit the lid's recessed channel over the upper sleeve tongue and both boot tops. Tighten **six M3 × 40 socket-head screws** from underneath. Every screw engages a full 8 mm insert and leaves 0.70 mm to its pilot floor. Fit the hatch O-ring and **two M3 × 8 flat-head screws**. Connect the external supply to the rear barrel jack.

To service a camera, remove the lid, unplug its ribbon and undo its two carrier screws. Lift the populated carrier, housing, window and boot together. The retainer stays on the tray unless the turntable itself needs removal.
The checks cover exported mesh integrity, gear engagement and stops, optics throughout the sweep, intact camera removal, the sliding I/O plate, bottom inlet and side exhaust openings and screw alignment. The CAD checks model a 22.6 mm square actuator allowance and up to 24.9 mm of forward projection from the PCB. Arducam publishes the lens dimensions but does not give a swept actuator envelope. Confirm those clearances on the actual camera during the bench focus test.

Printed-part fasteners use M3 clearance bores and Ø4.1 mm heat-insert pilots. The Jetson retains M2.5 fasteners through its Ø2.75 mm PCB holes, and the camera modules retain M2 hardware. The external pole/tripod interface remains 1/4-20. Confirm the chosen inserts match the pilot diameter before installation.

The design uses **8 mm M3 inserts wherever space allows**, and 5 mm inserts at the five shallow camera/pivot sites. Every screw is a standard length of at least 8 mm. The side screw stations moved inward so their sockets no longer cut into the sleeve skin; centering the controller allows all six lid posts to use the same full-depth engagement.

| Site | Pilot depth | Insert | Screw | Thread engaged |
| --- | --- | --- | --- | --- |
| Six upper-shell posts | 9.0 mm | 8 mm | M3 × 40 | 8.0 mm (8.3 mm penetration) |
| Two idler bridge posts | 16.0 mm | 8 mm | M3 × 12 + washer | 7.1 mm |
| Two hatch pockets | 8.65 mm straight | 8 mm | M3 × 8 flat head | 5.7 mm |
| Two fixed camera bosses | 5.6 mm | 5 mm | M3 × 10 + washer | 4.7 mm |
| Stage pivot | 5.65 mm | 5 mm | M3 × 8 + retainer + washer | 5.0 mm |
| Two cartridge bolts | 5.10 mm | 5 mm | M3 × 8 + washer | 4.8 mm |
| Four controller standoffs | 7.2 mm | 5 mm M2.5 | M2.5 × 8 + 0.5 mm washer | 5.0 mm (5.93 mm penetration) |

The fixed-carrier screws have 0.9 mm clearance beneath their tips; the pivot screw has 0.65 mm and the controller screws 1.27 mm. The turntable's insert bosses enter matching carrier-foot counterbores, allowing 5 mm inserts without lifting the camera. Their screw tips remain 1.6 mm above the relieved tray throughout yaw travel. The pivot cap raises only the screw seat, preserving camera height and gear mesh.

### Yaw retention and hardware checklist

![Section through the yaw pivot, retaining cap, insert and screw](generated/yaw_retention.png)

The clamp load runs **screw head → M3 washer → printed cap → fixed post and insert → tray**. The turntable sits on the tray's thrust land and rotates beneath the cap's overlapping lip. Its two separate M3 × 8 screws attach the camera carrier to the turntable; they do **not** secure the turntable to the tray.

| Qty | Hardware | Where |
| --- | --- | --- |
| 6 | M3 × 40 socket-head screws | Case stack |
| 2 | M3 × 12 screws + M3 washers | Idler bridge |
| 2 | M3 × 10 screws + M3 washers | Fixed camera carrier |
| 3 | M3 × 8 socket/button-head screws + M3 washers | Adjustable carrier (2), yaw retainer (1) |
| 2 | M3 × 8 flat-head screws | Access hatch; length includes the head |
| 10 | M3 × 8 mm heat-set inserts | Six shell posts, two bridge posts, two hatch pockets |
| 5 | M3 × 5 mm heat-set inserts | Fixed carrier (2), turntable (2), pivot (1) |
| 4 each | M2.5 × 8 screws, 0.5 mm washers, 5 mm M2.5 inserts | Controller |
| 8 each | M2 × 12 flat-head screws, M2 washers and nuts | Camera PCBs and lens housings |
| 1 | 1/4-20 nut, 11.11 mm across flats × 5.56 mm thick | Pole/tripod socket |

The M3 washers are the normal **3.2 × 7 × 0.5 mm** size ([ISO 7089 supplier dimensions](https://www.aspenfasteners.com/content/pdf/Metric_DIN_125_spec.pdf)). There is no M3 × 5 or M3 × 6 screw and no oversized pivot washer in this revision. Socket-head and button-head lengths are measured under the head; flat-head lengths include the head. Purchased worm/wheel set screws and the two shaft thrust washers remain with their original hardware set.

The camera screws pass through the lens housing, carrier posts and PCB into nuts accessible from behind; the specified 12 mm screws reach through the PCB, washers and nuts. The tripod nut is mechanically trapped by the existing six retaining tabs and shoulder. Bridge, carrier and hatch screws clamp their removable parts to inserts; the band is located by channels and sleeves and captured by the six case screws, while the rear I/O plate is captured by its tracks and the lid.

`check_sports_camera.py` checks all fifteen M3 insert pockets, standard M3 screw lengths with 0.30 mm extra tip allowance, the controller inserts and screws, and the cap's actual bearing faces, running clearance and capture of a lifted turntable. The camera sweep includes the stationary cap. A separate full-height wall check verifies that no case-post socket opens the sleeve exterior. Print fit, cap creep under repeated tightening, and retention under field vibration still need a physical assembly check.

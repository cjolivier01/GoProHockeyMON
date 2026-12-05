# HockeyMON sports camera

The 204 × 188 mm enclosure has a continuous elliptical nose, rounded lower tray, removable middle band and rolled upper shell. The body is 54 mm tall, or 56.3 mm including the small access hatch. Six recessed screws run from the bottom through sleeves in the band into inserts in the upper shell. The 1/4-20 socket (3 mm left of center to clear the battery) accepts a tripod or pole stud. The front knob adds about 9.3 mm to the body depth. Four Ø14 × 8 mm rubber feet add 7.65 mm below the tray.

Looking down with the lenses pointing toward the top of the page, **the left camera rides on a geared cartridge**. Turn the knurled knob between the lenses with the enclosure closed. It uses the original HockeyMON case’s matched single-start worm and 30-tooth wheel. The brass wheel and the printed 16-tooth pinion below it share one Ø4 mm steel spindle. The wheel’s hub set screw bears on a flat filed along the spindle. The pinion has a matching D-bore, so it turns with the spindle and drives the toothed sector on the left cartridge. The sector has a 40-tooth pitch circle. The resulting 75:1 drive gives 4.8° of yaw per knob revolution. Five turns cover the nominal 58°–82° separation range. At the 70° center setting, the 75° lenses overlap by about 5° horizontally at long range. A pin and arc slot provide mechanical stops. Each camera and lens lifts out on its own carrier with all four PCB screws in place.

## Hardware fit

| Component | Model and mounting dimensions |
| --- | --- |
| Cameras | Two Arducam **B0273** Jetson IMX477 modules with the 3.9 mm **motorized-focus** M12 lens, 75° horizontal × 56° vertical FOV. The 38 × 38 mm PCB fits the **34 × 34 mm** outer mounting pattern. Arducam specifies a Ø14 × 18.67 mm lens. [B0273 mechanical specifications](https://www.arducam.com/arducam-12mp-imx477-motorized-focus-high-quality-camera-for-jetson.html) · [Jetson motorized-focus camera table](https://docs.arducam.com/Nvidia-Jetson-Camera/Motorized-Focus-Camera/Motorized-Focus-Camera/) |
| Controller | Jetson Orin NX on NVIDIA **P3768-0000** reference carrier with the developer-kit heatsink and fan. The 100 × 79 mm PCB bolts down through the four Ø2.75 mm developer-kit stand holes, an **86 × 58 mm** rectangle. In NVIDIA’s top view with I/O along the bottom, the holes are 4 and 90 mm from the left and 17 and 75 mm from the I/O edge. [NVIDIA mechanical drawing](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf#page=33) · [P3768 A04 fabrication files](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_reference_design_files_a04_20230320.zip) |
| Power | INIU **P62-E1** pack, sized to the larger published envelope of **110 × 71 × 29 mm**, under a padded screw-down bar. The ports point toward the rear. [INIU specifications](https://iniushop.com/en-au/collections/high-capacity-power-bank/products/iniu-p62-e1-power-bank-smallest-20000mah-65w) |

The P3768 mounts **upside down**, with its component side on four 32.43 mm standoffs above the floor. The fan faces a seven-slot **bottom inlet** directly underneath it. The inlet has about 945 mm² of open area. A short baffle ends 0.8 mm below the cooler face. Air enters between the four feet, goes through the stock fan and heatsink, and exits through four rows of 5.2 mm wide teardrop vents on the controller side. Keep the inlet clear of tripod plates, fabric and standing water. The rear I/O plate slides into two vertical tracks. Its six individual apertures follow the connector nose profiles in NVIDIA’s STEP assembly, with 0.40 mm nominal clearance per side. The CAD mating faces sit within 0.16 mm of the panel exterior. [NVIDIA reference assembly STEP](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_3d_step_model.zip/)

Use a fixed **15 V USB-C PD to 5.5 × 2.5 mm center-positive barrel** lead rated for 3 A. Plug it into the pack’s 65 W OUT1 port, route the cable through the 6 mm split notch beside the plate, and plug its right-angle barrel end into the Jetson from outside. The NVIDIA AC adapter can also plug directly into the exposed barrel jack for bench use. Use the standard Orin NX power profile or a lower one and check startup and sustained load with the selected lead. [NVIDIA carrier power and connector details](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) · [NVIDIA Orin NX power mode guidance](https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules/)

Fit two compatible 22-pin, 0.5 mm pitch CSI ribbons with enough slack for the full yaw sweep. Route them between the electronics bays with a shallow loop at each camera and keep the ribbons below the lid and clear of the Jetson fan. CAM0 is a two-lane port. Follow Arducam’s B0273 camera and focus-driver instructions for the installed JetPack release. Verify both streams and independent focus control together. [Arducam Orin Nano/NX camera setup](https://docs.arducam.com/Nvidia-Jetson-Camera/Nvidia-Jetson-Orin-Series/NVIDIA-Jetson-Orin-Nano%26NX/Quick-Start/)

## Build and print

```sh
make -C models3d hockeymon-sports-camera
make -C models3d hockeymon-sports-camera-renderings
```

The build writes `generated/hockeymon_sports_camera.3mf` and 17 individual watertight STLs in the same directory. The 3MF has four 250 × 255 mm plates and separate material slots for PETG and 95A TPU.

A slicer such as Bambu Studio saves over the project it opened. The next build keeps such a save beside the project as `hockeymon_sports_camera.slicer-<date>-<time>.3mf`, with its printer, filament and support settings, and writes the generated project again. Use **Save Project As** to choose the name yourself.

In Blender, open `hockeymon_sports_camera_blender.py` in the Text Editor of a scratch scene and choose **Run Script**. It replaces the scene objects and writes the same print files.

| Plate | Material | Parts | Minimum footprint gap |
| --- | --- | --- | --- |
| 1 | PETG | Lower tray, I/O plate, both camera carriers, upper spindle bridge | 13 mm |
| 2 | PETG | Middle band, battery bar, pinion, front knob, reference shaft | 24 mm |
| 3 | PETG | Lid, access hatch, both lens housings, left turntable | 13 mm |
| 4 | 95A TPU | Both lens boots | 24 mm |

The Ø4 × 58 mm worm input shaft is also printed upright for reference only; use the specified steel shaft in the working drive. The band prints upright without supports: its side vents, shaft passage and seal pocket end in 45° roofs, and the seal boss stands on a 45° keel. With supports enabled, a slicer may still add a few layers of interface under the lower corners of the two lens-socket lands.

The tray and band print upright, the lid and I/O plate exterior-down, the carriers lens-side down, and the lens housings and boots flange-down. Both boots use the same geometry. In PrusaSlicer use Classic perimeters for the tray and a 6 mm brim on the narrow middle band. Plate 2 leaves 12 mm between parts even with a 6 mm brim on each. The exterior rolls grow from their flat print faces at 45° or steeper.

The rendering target generates closed, open, underside intake, rear-panel, exploded worm-drive, labeled spindle section and exploded bellows views, plus an overview of the packaged plates.

## Lens boots and rain exposure

Each boot has two flexible convolutions. Its outer flange slides into a 2.05 mm groove in the case, where a continuous TPU bead compresses against a rigid land. Its inner cuff stretches from Ø25.9 mm over the **Ø26.4 mm printed lens housing**. The housing moves with the camera on its carrier while the motor and lens move freely inside. A separate **Ø25 × 2 mm flat optical glass window**, one per camera, sits against the housing and snaps under the boot’s front lip. Use clear optical windows with finished edges. The motorized barrel stays behind the glass throughout the modeled focus allowance.

Print the boots with continuous perimeters (0.4 mm nozzle, 0.42 mm extrusion width and 0.2 mm layers). Check for pinholes, especially at the layer seam. Seat each window and check that its retaining lip covers the full circumference. Fit a **45 mm ID × 1.5 mm O-ring** in the top hatch groove. A 4 × 10 × 4 mm rotary lip seal surrounds the polished knob shaft. The bottom inlet, side vents, rear ports, power lead and shell joints still limit rain resistance. Before installing electronics, place dry paper inside and spray the assembled lens openings at center and both yaw stops. Check the glass, cuff and flange interfaces separately. Physical spray, focus and thermal tests are pending.

## Front drive hardware

| Qty | Part |
| --- | --- |
| 1 pair | The original case’s matched module-0.5, single-start Ø10 × 20 mm worm and 30T Ø16 mm wheel, both with 4 mm bores and hub set screws. The worm has a 15 mm threaded band and 5 mm hub. The wheel has a 6 mm tooth face and 6 mm hub. |
| 1 each | Ø4 mm ground rod cut to **58 mm** for the input and **29 mm** for the idler. Leave the input’s seal track round and polished. File one 0.50 mm deep flat from **2.55 mm above the lower end all the way to the upper end** of the 29 mm spindle. Deburr the upper end so it passes through the pinion. The bottom 2.55 mm stays round in the lower journal. |
| 2 | 4 mm ID × 8 mm OD × 0.5 mm thrust washers, one either side of the brass worm. |
| 1 | Rubber-covered 4 × 10 × 4 mm rotary shaft seal, [DDS 4104VC dimensions](https://www.grainger.com/product/DDS-Rotary-Shaft-Seal-1-Lip-53XA27). |
| 2 | M3 × 8 mm screws, washers and M3 heat-set inserts to retain the upper idler bridge. |

## Assemble

1. Install M3 heat-set inserts for Ø4.1 mm pilot holes in the six downward upper-shell posts, the two fixed camera bosses, the stage pivot, and the two battery-bar posts. Use inserts up to 4.5 mm long. Fit four M2.5 inserts for Ø3.5 mm pilots in the Jetson standoffs; use M3 inserts for Ø4.1 mm pilots in the two idler bridge posts. Fit two **short** M3 inserts for Ø4.1 mm pilots (3 mm long) to the hatch pockets from above.
2. Fit the four Ø14 × 8 mm rubber feet to their shallow locators below the tray. Seat the band on the tray. Remove NVIDIA’s plastic stand and its four original fasteners. Fit the CSI ribbons to the controller before lowering it. Slide the I/O plate over the connectors and lower plate and board together with the fan facing down. Bolt the board to the standoffs with four M2.5 × 6 mm screws and washers. Route both ribbons outside the fan baffle.
3. Fit two short M3 heat inserts (2.5 mm long, Ø4.1 mm pilots) from the underside of the turntable and seat it on its pivot and stop pin. Retain it with an M3 × 5 mm screw and 12 mm OD washer, leaving enough clearance for the worm to turn it freely. Lower the round end of the 29 mm idler spindle into its floor journal and slide the keyed printed pinion onto its flat. Mesh it with the camera sector. Place the purchased wheel above the pinion with its teeth **down** and its set-screw hub up. Leave about 0.1 mm between pinion hub and wheel, then align the hub set screw with the same spindle flat and tighten it. Hold the pinion and gently try to turn the brass wheel by hand to check the coupling before final assembly. Fit the upper idler bridge with the blind journal down and the two M3 × 8 mm screws.
4. Press the rotary seal into the front boss with its sealing lip toward the exterior. The pocket’s 45° roof leaves a small notch above the seal; pack it with grease or sealant if spray must be kept out there. Lightly lubricate its lip with a compatible grease. Place the worm and two thrust washers between the base pedestals, with its plain hub **toward the front**. Slide the deburred 58 mm shaft through the seal, journals, washers and worm. Press the knurled knob onto the projecting shaft to about 5.6 mm engagement. Set the knob about 0.85 mm clear of the nose boss and tighten the worm’s set screw. Check engagement and free rotation from stop to stop before installing the cameras. The nominal 3.90 mm blind knob socket is an interference fit on a measured 4.00 mm shaft. Check this fit on the loose parts first.
5. Place the printed lens housing on the front of each carrier with the B0273 board behind it, CSI connector at the lower edge. Four M2 × 12 mm flat-head screws with washers and nuts on the PCB side clamp the housing flange, carrier and PCB together on the 34 mm hole pattern. Push the TPU cuff around the front of the housing, then seat the optical window under the TPU lip. Lower each complete assembly into the band, sliding the wide TPU flange into its groove. Attach the ribbon. The forked left carrier uses two M3 × 8 mm button-head screws and washers. The fixed right carrier uses two M3 × 10 mm button-head screws and washers.
6. Press an 11.11 mm across-flats × 5.56 mm thick 1/4-20 nut past the six relieved retaining tabs. The mount reuses the original case’s 10° forward-tilted pole seat, backing, press-fit hex pocket and flexible retaining tongues. The mount center is X=-3, Y=-30 mm to clear the pinion and battery. The Ø31.75 mm pole end seats in the Ø32.25 mm access recess. No adhesive is required. Place the battery on its rails, ports toward the rear. Fasten its padded bar with two M3 × 10 mm screws and washers. The compressed pad space is about 1.3 mm. Route the CSI and power leads clear of the gear teeth and fan.
7. Lower the upper shell over both TPU flange tops and onto the band, lay the battery lead in its split notch, and secure the stack from underneath with six **M3 × 45 mm socket-head screws**. Seat the hatch O-ring and use two M3 × 5 mm flat-head screws on the small hatch. Adjust yaw directly with the external knob. The hatch provides access for inspection. For camera service, remove the upper shell, disconnect the ribbon and undo the two carrier screws. Lift the carrier, populated camera, housing, window and boot out together.

The checks cover exported mesh integrity, gear engagement and stops, optics throughout the sweep, intact camera removal, the sliding I/O plate, bottom inlet and side exhaust openings and screw alignment. The CAD checks model a 22.6 mm square actuator allowance and up to 24.9 mm of forward projection from the PCB. Arducam publishes the lens dimensions but does not give a swept actuator envelope. Confirm those clearances on the actual camera during the bench focus test.

Printed-part fasteners use M3 clearance bores and Ø4.1 mm heat-insert pilots. The Jetson retains M2.5 fasteners through its Ø2.75 mm PCB holes, and the camera modules retain M2 hardware. The external pole/tripod interface remains 1/4-20. Confirm the chosen inserts match the pilot diameter before installation.

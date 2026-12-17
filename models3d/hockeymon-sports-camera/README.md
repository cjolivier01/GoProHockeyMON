# HockeyMON sports camera

The main shell remains **204 × 188 × 54 mm**, or 56.3 mm tall including the access hatch. The elliptical nose, rounded tray and rolled lid enclose two cameras and a **left/right-centered Orin NX**, with its connectors still flush with the rear panel. Power is external; there is no internal battery or battery hold-down. The centered bottom inlet follows the controller. Exhaust vents on both flanks let air leave on either side.

The lid carries the Mission 1 field case’s **HockeyMON lettering, crossed hockey sticks, puck and four blocks**, in a **0.8 mm flush yellow PETG-HF inlay**. The letter tops and stick handles face the cameras (−Y); the artwork clears the front access hatch. The top, hatch and bottom use **purple PETG-HF**, and the middle sleeve uses **black PETG-HF**.

![Lid artwork facing the cameras](docs/lid_branding.png)

Continuous **recessed perimeter channels** in the base and lid replace the three exposed locating ridges. The middle sleeve has tapered 1.5 mm tongues, with 0.30 mm side clearance and 0.20 mm end clearance. The channels sit behind the outer rim and follow the curved nose, sides and rear; camera openings, rear-panel opening and screw bosses have the necessary local reliefs. Six recessed M3 × 40 screws clamp the stack. The tripod/pole socket is exactly on the left/right centerline, at **X=0, Y=−18 mm** with the upright mount, about 11 mm forward of the body midpoint. Its position follows the configured mount footprint, choosing the closest whole-millimeter location ahead of the cooling inlet with at least 1 mm clearance to the intake baffle (1.67 mm with no tilt). Four Ø14 × 8 mm rubber feet add 7.65 mm below the tray; the front knob adds about 9.3 mm to the body depth.

Looking down with the lenses pointing toward the top of the page, **the left camera rides on a geared cartridge**. Turn the knurled knob between the lenses with the enclosure closed. The drive has three gears, the same set and arrangement as `hockeymon-camera-case`: the original HockeyMON case’s matched single-start module-0.5 worm, its purchased 30-tooth brass wheel, and the printed sector on the cartridge. The wheel turns on a **Ø3.70 × 29 mm PETG-HF pinion shaft** and its hub set screw bears on the modeled flat. Its own 6 mm tooth band drives the sector directly — there is no printed gear between them. The sector stands on a rim that reaches up to the brass band and has a 110-tooth pitch circle, so one worm start gives a 110:1 drive and 3.27° of yaw per knob revolution. About 7.3 turns cover the nominal 58°–82° separation range. At the 70° center setting, the **110° horizontal design crop** gives **180° combined coverage and 40° overlap (36.4% of each view)**. Both B0251 boards have their connectors upward, preserving the wide sensor axis horizontally. Actual usable FOV must be calibrated with the intended capture mode after manual focusing; see the coverage limits below. A pin and arc slot provide mechanical stops. Each camera and lens lifts out on its own carrier with all four PCB screws in place.

The cartridge teeth now reach **0.30 mm farther toward the pinion**: their tip radius grows from 27.60 to **27.90 mm**, increasing nominal radial engagement from 0.60 to **0.90 mm**. The tooth roots keep their existing clearance. The longer tips retain about **0.52 mm** of width for a 0.4 mm nozzle and leave **0.225 mm** nominal clearance to the wheel's roots.

The purchased wheel's teeth follow the worm lead across its face. The printed sector now follows that same nominal lead through its 5.8 mm working height; simply extending the old straight teeth would bind near the edges of the brass band. The comparison case, `hockeymon-camera-case`, uses a narrower 3.6 mm sector face and a nominal 4 mm shaft. This sports case uses the smaller 3.70 mm replacement shaft, which leaves more nominal movement in its existing journals. The revised tooth sweep checks both flanks at **97 yaw positions**, including a deliberately opened center spacing of **0.65 mm**—beyond the old pair's approximately 0.58 mm free-running limit. This checks the gear pair's engagement margin, not every combination of bearing play, tilt, elastic deflection or print error.

**For this engagement correction, reprint only `yaw_turntable.stl`**, the geared part beneath the removable camera carrier. Use its plate-4 placement in the regenerated 3MF: black PETG-HF, upright on its flat underside, with **four walls** now embedded in the project. The existing case, camera carrier, shaft and purchased gears remain compatible. Check free movement and engagement under gentle sideways load from stop to stop before fitting the lid.

![Longer cartridge teeth engaging the purchased pinion](docs/drive_mesh.png)

The purchased-wheel reference is nominal geometry. Confirm the tooth form and fit against the actual metal part, especially if its tip diameter varies across the face: a throated wheel may concentrate contact near the band edges. Remove any elephant foot or roughness on the printed flanks before assembly. The printed sector is integral to the replaceable turntable; forcing the knob past a travel stop loads its teeth.

## B0251 conversion and panorama setup

Keep the existing base, middle band, lid, hatch, rear panel and yaw drive. **Reprint both camera carriers, both lens housings and both TPU boots** (plates 4 and 5), plus the smaller pinion shaft if it has not already been replaced. Buy **two B0251 modules, two LN056 lenses and two 30 × 2 mm optical windows**. The outer case shell remains 204 × 188 × 54 mm; the larger window cuffs stay on the existing camera openings. The former 38 mm autofocus boards do not fit these new carriers.

The saved Blender scene now includes a **Purchased Camera Modules** collection with both camera PCBs, electronics, M12 holders, connectors, replacement lenses and ribbon guides. The board geometry comes from [Arducam's UC-698/B0251 STEP, mirrored by Welectron](https://www.welectron.com/mediafiles/productimg/arducam/Mechanical_Drawing/UC-698%28B0251%29.STEP); the original stock lens is omitted. `b0251_reference.json.gz` is an offline tessellation with source URL and SHA-256 recorded inside. `convert_arducam_reference.py` documents how to refresh it using FreeCAD. The LN056 body follows its dimension drawing; the glass curvature and ribbon route are schematic. These reference objects follow their carriers and are excluded from every STL and print project.

![B0251 cartridge assembly order](docs/camera_assembly.png)

![B0251 rear mounting and ribbon orientation](docs/camera_rear.png)

![Panorama angular coverage design](docs/camera_coverage.svg)

| Configuration | Horizontal view per camera | Axis separation | Combined view | Shared angle / overlap per camera |
| --- | ---: | ---: | ---: | ---: |
| Stock B0251 lenses, hypothetical 25% overlap | 75° | 56.25° | 131.25° | 18.75° / 25% — insufficient |
| LN056 design crop, existing neutral position | 110° | 70° | **180°** | **40° / 36.4%** |
| Optional exact-25% calibrated crop | 102.857° | 77.143° | **180°** | **25.714° / 25%** |

The first panorama setup uses the existing centered stage and exceeds the requested 25% overlap. For the exact-25% alternative, increase camera separation by 7.143° from neutral (approximately **2.18 knob turns** at 110:1), then aim the case 3.571° toward the fixed-camera side to center the combined view. Those are initial alignment values; backlash and lens calibration require a live distant-target check. Overlap is angular overlap divided by one camera's horizontal field, not a percentage of the final panorama's width. Nearby subjects also introduce parallax because the lens centers are separated.

**Optical limits:** The LN056 is advertised at 140° horizontally; the case targets a smaller **110° × 60° usable angular crop**, leaving room for distortion correction. Ray checks include both cameras, the entire ±12° stage sweep, shell, housing and deformed boot. They assume a pupil no more than **4 mm behind the nominal lens front**, pupil radius **1.5 mm**, and **±0.5 mm axial focus variation**. Arducam does not specify the entrance pupil, so passing the geometry check is not proof of measured FOV. Capture a calibration target in the intended resolution/driver mode and confirm both the 180° union and at least 25% shared angular coverage after distortion correction and cropping. Check for dark corners, window reflections and focus movement before finalizing settings; the full advertised 140° is not promised through the window.

The source STEP represents one board revision. Check the supplied board's hole pattern, PCB thickness, connector and focused lens position before tightening or fitting the windows. Driver/cable compatibility for the exact B0251 revision and the P3768/Orin NX JetPack installation remains a hardware validation item; a mechanical reference does not verify software support.

## Hardware fit

| Component | Model and mounting dimensions |
| --- | --- |
| Cameras | Two Arducam **B0251** IMX477 modules, with the supplied 75° lens **replaced by LN056 / M23272M14** (advertised 140° horizontal FOV). The vendor CAD board is **25 × 23.862 × 2.382 mm**, with **21 × 12.5 mm** Ø2.2 mounting holes and the optical axis offset 6.98 mm from its short edge. The separate 34 × 34 mm screw pattern now fastens only the printed weather housing. [B0251 datasheet](https://www.welectron.com/mediafiles/productimg/arducam/Amazon/B0251_IMX477_HQ_Camera_for_Jetson_Datasheet.pdf) · [LN056 drawing, page 6](https://www.arducam.com/blog/doc/Arducam_M12_Lens_Kit_for_Pi_HQ_Camera.pdf) |
| Controller | Jetson Orin NX on NVIDIA **P3768-0000** reference carrier with the developer-kit heatsink and fan. The 100 × 79 mm PCB bolts down through the four Ø2.75 mm developer-kit stand holes, an **86 × 58 mm** rectangle. In NVIDIA’s top view with I/O along the bottom, the holes are 4 and 90 mm from the left and 17 and 75 mm from the I/O edge. [NVIDIA mechanical drawing](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf#page=33) · [P3768 A04 fabrication files](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_reference_design_files_a04_20230320.zip) |
| Power | External supply; the case contains no power bank. Use NVIDIA's compatible barrel supply or a USB-C PD bank and fixed 15 V, 3 A trigger lead as described below. |

The P3768 mounts **upside down**, centered at X=0, with its component side on four 32.43 mm standoffs above the floor. The fan faces a seven-slot **bottom inlet** directly underneath it, with about 945 mm² of open area. A short baffle ends 0.8 mm below the cooler. Air enters between the feet and exits through four rows of ten teardrop vents on each flank. Keep the inlet clear of tripod plates, fabric and standing water. The rear I/O plate retains its 2.8 mm tabs, 4.1 mm engagement, 2 mm track walls and 0.30 mm sliding clearance. Its connector apertures keep 0.40 mm nominal clearance per side and their mating faces remain within 0.16 mm of the panel exterior. [NVIDIA reference assembly](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_3d_step_model.zip/)

For a portable supply, use a fixed **15 V USB-C PD to 5.5 × 2.5 mm center-positive barrel** lead rated for 3 A, connected directly to the exposed rear barrel jack. The controller's USB-C data connector is not its power input. Set the NX to the requested **25 W module profile**; carrier, cameras and cooling add to that figure. The external bank needs a USB-C output that maintains 15 V/3 A while a separate USB-C input charges it and USB-A runs the optional fan. Check charger connection/disconnection under load: advertised pass-through charging alone does not guarantee uninterrupted output. The bank's charging connector stays accessible outside the case. A small rear split notch is available for the optional fan lead; use a snug grommet or plug when unused. [NVIDIA carrier power details](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) · [Power modes](https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules/)

The external **AOHI Starship 40,000 mAh / 140 W** is a capacity candidate: [Amazon listing](https://www.amazon.com/dp/B0D7LZLR5Y), [manufacturer](https://iaohi.com/products/starship-140w-40-000mah-power-bank). Its dedicated USB-C input and separate USB-C/USB-A outputs have been tested operating together. About 144 Wh nominal, budgeted at 80% usable, allows roughly **2.6–3.3 hours at a 35–45 W whole-system draw**, excluding the optional fan as requested. This is an estimate, not a measured runtime for this assembly; uninterrupted charger hot-plug still needs a bench test. Amazon price and stock were not verifiable. [Combined-port test](https://www.chargerlab.com/review-of-aohi-starship-40000mah-140w-power-bank-2)

Fit two compatible 22-pin, 0.5 mm pitch CSI ribbons with enough slack for the full yaw sweep. Route them between the electronics bays with a shallow loop at each camera and keep the ribbons below the lid and clear of the Jetson fan. CAM0 is a two-lane port. Use Arducam’s B0251 driver for the installed JetPack/kernel release and supplied board revision. Verify both streams together; focus is manual, with no autofocus control. [Arducam Orin Nano/NX camera setup](https://docs.arducam.com/Nvidia-Jetson-Camera/Nvidia-Jetson-Orin-Series/NVIDIA-Jetson-Orin-Nano%26NX/Quick-Start/)

The worm input shaft now exits through the **purple base**, including its existing 4 × 10 × 4 mm rotary-seal pocket and backing shoulder. The base rises locally around the complete port, with a flat crown and steep rounded shoulders returning to the ordinary lower rim. Its recessed locating groove follows that rise continuously; the black sleeve has a matching notch and tapered tongue. The shaft axis, knob clearance and seal dimensions are unchanged. The sleeve can lift vertically away while the shaft, seal and knob stay in place.

The tongue seating height rises from **8 to 30 mm**, with an 18 mm crown and 16 mm shoulders on each side (50 mm total along X). The concealed outer rim reaches 31.5 mm at the crown. The joint retains 0.30 mm side clearance and 0.20 mm tip clearance. The front case-screw sleeve keeps its original floor bearing and lid-post datum; its web clears the raised rim.

![Raised base and matching sleeve notch](docs/shaft_base_joint.png)

![Continuous groove in the raised base](docs/shaft_base_groove.png)

## Build and print

```sh
make -C models3d hockeymon-sports-camera
make -C models3d hockeymon-sports-camera-renderings
```

For the raised shaft-port revision, **reprint the base and middle sleeve as a matched pair**. An old straight-edge sleeve will not fit over the new bump. The lid, hatch, screw hardware, camera parts and drive parts remain compatible. The assembled envelope and gear centers are unchanged.

The build writes `generated/hockeymon_sports_camera.3mf` and 18 individual watertight case-part STLs in the same directory. The 3MF embeds complete **Bambu Lab P1S 0.4 mm nozzle / 0.20 mm Standard / Bambu PETG HF** settings, with Generic TPU for the boots and a Textured PEI plate. It has five 256 × 256 mm plates, clears the 18 × 28 mm front-left exclusion zone, and keeps the base, middle sleeve and lid on separate plates. The process uses two walls, 15% infill and normal automatic supports; both camera carriers and the geared turntable have four-wall overrides; the yaw retainer and pinion shaft have four-wall, solid-infill overrides. The pinion shaft also has a 6 mm outer brim and supports disabled. Headless slicing can use the generated project directly, without loading replacement profiles.

`bambu_p1s_petg_hf.json` is derived from the owner's validated Bambu Studio project, with three PETG-HF color slots and the existing TPU profile, checked with Studio 2.9.2.62. Both generated 3MFs embed it, including the printer's start/end code, material temperatures, cooling and speed limits. PETG HF uses the standard nozzle's **21 mm³/s** flow limit and **10 s** minimum layer time. The former project only named Generic PETG and omitted the process and resolved settings, so opening it could produce different estimates from an STL imported into an existing configured session. Refresh this snapshot from a saved P1S/PETG-HF project when intentionally updating the profiles; do not replace it with preset names alone.

Slice plate 1 from the generated 3MF with no external settings overrides for the current base estimate; the raised port changes the earlier flat-rim print time.

Two additional watertight STLs, `purchased_worm_reference.stl` and `purchased_worm_wheel_reference.stl`, reproduce the **nominal purchased drive geometry used by the motion checks**. They are also packaged together in `purchased_drive_fit_references.3mf`, separately from the case parts. The worm stands on its plain hub; the wheel stands tooth-band down. The worm retains its nominal 4 mm shaft bore; the wheel uses the owner’s approximately 3.75 mm fit reference. These are fit-check surrogates, not replacement working gears or manufacturer-certified CAD: the wheel uses a 20° involute approximation with 0.12 mm pitch-circle tooth thinning and the modeled lead across its face, without a measured throat profile. Small module-0.5 tooth details may be lost with a 0.4 mm nozzle. Use them to inspect shaft, hub and housing placement; confirm tooth contact with the actual matched metal pair. `drive_mesh.png` shows their installed relationship to the printed turntable sector. The checks compare both exported references with the meshes swept through a complete worm revolution and the full camera yaw range.

Each successful build overwrites `hockeymon_sports_camera.3mf` and `purchased_drive_fit_references.3mf` in place, including any slicer edits saved to those filenames. No dated 3MF backups are created. Use **Save Project As** yourself if you want to keep a customized slicer project.

In Blender, open `hockeymon_sports_camera_blender.py` in the Text Editor of a scratch scene and choose **Run Script**. It replaces the scene objects and writes the same print files, plus a ready-to-open assembled `generated/hockeymon_sports_camera.blend`. Saving this copy does not change your current Blender file's path.

The assembled scene retains a **Purchased Drive Hardware** collection containing the worm, 30-tooth wheel (the pinion in this direct-drive arrangement), **printed Ø3.70 × 29 mm pinion shaft** (`Pinion Shaft`), input shaft, set screw, thrust washers and rotary seal in their installed positions. There is no separate coaxial printed pinion in this design. Hide `Lid`, `Lid Logo Inlay` and `Access Hatch` in the Outliner to inspect the mechanism, or select the hardware collection's objects and use **Numpad /** for Local View. Exporting restores every reference to its installed pose and leaves it visible. The worm and wheel stay in the separate reference print project. The pinion shaft is a working printed part on plate 4; the existing input-shaft print surrogate also serves as the scene's input shaft. Each shaft appears only once in the assembled scene.

| Plate | Material | Parts | Minimum footprint gap |
| --- | --- | --- | --- |
| 1 | Purple PETG-HF | Lower tray only | — |
| 2 | Black PETG-HF | Middle sleeve only | — |
| 3 | Purple + yellow PETG-HF | Lid and flush artwork as one compound object | — |
| 4 | Black + purple PETG-HF | I/O plate, hatch, both carriers, both lens housings, turntable, bridge, knob, retainer, input-shaft reference, pinion shaft | 13 mm |
| 5 | 95A TPU | Both lens boots | 24 mm |
| Separate reference project | Black PETG-HF | Nominal purchased worm and wheel | 20 mm |

The replacement `pinion_shaft.stl` is **Ø3.70 × 29 mm**, reduced from the oversized 4.00 mm version to suit the owner's roughly 3.75 mm rod/gear fit. **For the shaft fit correction, only the shaft needs reprinting**; the separate B0251 conversion also needs the six camera parts listed below. The base, bridge, gear centers and case shell dimensions are unchanged. There is 0.05 mm nominal diametral clearance to the wheel reference, and both ends have a 0.25 mm × 45° lead-in within the existing length. Print it alone from plate 4, horizontally with its full-length D-flat on the bed, using **Bambu PETG HF, four walls, 100% infill and a 6 mm brim**, without supports. These settings and the orientation are embedded in the 3MF. The 0.50 mm deep flat gives a roughly 2.52 mm wide bed-contact face along the main body and a 3.20 mm print height. Remove the brim and any elephant foot, then check that it slides through the actual wheel and turns freely in both journals. Snug the wheel's set screw against the flat without crushing the plastic. Physical fit, stiffness, wear, set-screw grip and engagement under bearing play still need validation. For a metal replacement, match the measured wheel bore; do not assume a nominal 4 mm rod will fit.

The 3MF keeps the purple lid and yellow artwork together as a compound object on plate 3. Both bodies start on the bed, with 3.7 mm of roof behind the 0.8 mm inlay. Import the 3MF to retain alignment; when importing standalone `lid.stl` and `lid_logo_inlay.stl`, load them together as parts of one object and preserve their shared coordinates. The inlay is not a separate glue-in print. Project filament slots are purple PETG-HF, black PETG-HF, yellow PETG-HF, then the existing TPU boot profile. The hatch shares the purple top color; other rigid hardware uses black. The project embeds PETG-HF settings for all three rigid colors, with conservative 650 mm³ inter-color purge values and a prime tower; verify color change quality when slicing and printing.

The Ø4 × 58 mm worm input shaft is printed upright for reference only; use the specified steel shaft in the working drive. The band prints upright. Keep the embedded normal automatic supports enabled beneath the new raised front notch; remove the support and clean the tongue before fitting it to the base. The side vents and the base-owned shaft passage and seal pocket retain their 45° roofs. The tongue-to-wall transition is tapered; a slicer may also add interface beneath the lower lens-socket lands.

The yaw retainer prints broad lip down, without supports; use four walls and solid infill for this small part. The tray and band print upright, the lid and I/O plate exterior-down, the carriers lens-side down, the turntable sector-rim up on its flat underside, and the lens housings and boots flange-down. The turntable's rim is a 13.3 mm cantilever supported by its web; its embedded four-wall override reinforces the tooth roots and rim. Both boots use the same geometry. In PrusaSlicer use Classic perimeters for the tray and a 6 mm brim on the narrow middle band; its dedicated plate leaves space around the full footprint. The exterior rolls grow from their flat print faces at 45° or steeper.

The rendering target generates closed, open, underside intake, rear-panel, exploded worm-drive, installed gear mesh, labeled wheel-and-sector and yaw-retention sections, and exploded bellows views, plus overviews of both packaged projects. The section in `generated/yaw_retention.png` shows what holds the turntable down; `generated/shell_channels.png` shows the actual perimeter mating faces. Inspect the vent roofs in `generated/band_vents.png` and the lower bolt openings in `generated/carrier_access.png` (fixed carrier on the left).

## Lens boots and rain exposure

Each boot has two flexible convolutions. Its outer flange slides into a 2.05 mm groove in the case, where a continuous TPU bead compresses against a rigid land. Its inner cuff stretches from Ø30.9 mm over the **Ø31.4 mm printed lens housing**. The housing moves with the camera on its carrier. A separate **Ø30 × 2 mm flat optical glass window**, one per camera, sits against the housing and snaps under the boot’s front lip. The clear aperture is Ø28.2 mm. Use clear optical windows with finished edges. The LN056 front is nominally 0.8 mm behind the glass, with 0.3 mm remaining at the forward end of the modeled ±0.5 mm focus allowance. The old Ø25 mm windows and their boots are not compatible with the new housings.

Print the boots with continuous perimeters (0.4 mm nozzle, 0.42 mm extrusion width and 0.2 mm layers). Check for pinholes, especially at the layer seam. Seat each window and check that its retaining lip covers the full circumference. Fit a **40 mm ID × 1.5 mm O-ring** in the top hatch groove. A 4 × 10 × 4 mm rotary lip seal surrounds the polished knob shaft. The bottom inlet, side vents, rear ports, power lead and shell joints still limit rain resistance. Before installing electronics, place dry paper inside and spray the assembled lens openings at center and both yaw stops. Check the glass, cuff and flange interfaces separately. Physical spray, focus and thermal tests are pending.

## Front drive hardware

| Qty | Part |
| --- | --- |
| 1 pair | The original case’s matched module-0.5, single-start Ø10 × 20 mm worm and 30T Ø16 mm wheel, with hub set screws. The worm reference has a 4 mm bore; the wheel fit reference is approximately 3.75 mm. The worm has a 15 mm threaded band and 5 mm hub. The wheel has a 6 mm tooth face and 6 mm hub. |
| 1 | Ø4 mm ground rod cut to **58 mm** for the worm input. Leave its seal track round and polished. |
| 1 | **Printed PETG-HF pinion shaft**, Ø3.70 × 29 mm with 0.25 mm end lead-ins, from plate 4. Its 0.50 mm deep D-flat runs the full length, for flat-side-down printing and the wheel set screw. |
| 2 | 4 mm ID × 8 mm OD × 0.5 mm thrust washers, one either side of the brass worm. |
| 1 | Rubber-covered 4 × 10 × 4 mm rotary shaft seal, [DDS 4104VC dimensions](https://www.grainger.com/product/DDS-Rotary-Shaft-Seal-1-Lip-53XA27). |
| 2 | M3 × 12 mm screws, washers and 8 mm M3 heat-set inserts to retain the upper idler bridge. |

## Assemble

1. Install **ten 8 mm M3 inserts**: six lid posts, two idler bridge posts and two hatch pockets. Fit **five 5 mm M3 inserts**: two fixed-camera bosses, the yaw pivot and the two turntable bosses. All M3 pilots are Ø4.1 mm. Fit **four 5 mm M2.5 inserts** in the controller's Ø3.5 mm pilots. Seat the hatch inserts flush with the lid's top face.
2. Fit the rubber feet, then seat the sleeve's lower tongue in the base channel, following the raised shaft-port rim. Remove NVIDIA's plastic stand. Fit both CSI ribbons before lowering the inverted controller, sliding the I/O plate onto its connectors and lowering the board and plate together. Use **M2.5 × 8 screws with 0.5 mm washers**. Route both ribbons clear of the fan baffle.
3. Install the turntable's two 5 mm M3 inserts from underneath until they seat on their shoulders, about 0.10 mm below the running face. Place the turntable over its pivot and stop pin. Fit the **printed yaw retainer**, broad lip down, followed by a normal **3.2 × 7 × 0.5 mm M3 washer** and **M3 × 8 screw**. Tighten against the fixed post; do not leave the screw loose to permit rotation. The cap's lip overlaps the turntable with 0.10 mm running clearance. Check free travel before fitting the camera carrier.
4. Lower the **29 mm printed PETG-HF pinion shaft** into its floor journal; either end can go down. Fit the purchased brass wheel with its teeth down, hub up and lower face on the boss. Snug the hub set screw against the shaft flat without crushing it. Fit the upper bridge, blind journal down, using **two M3 × 12 screws and washers**.
5. Press the rotary seal into the front boss with its sealing lip toward the exterior. The pocket's 45° roof leaves a small notch above the seal; pack it with grease or sealant if spray must be kept out there. Lightly lubricate the lip with a compatible grease. Place the worm and two thrust washers between the base pedestals, with the worm's plain hub **toward the front**. Slide the deburred **58 mm steel shaft** through the seal, journals, washers and worm. Press the knurled knob onto the projecting shaft to about **5.6 mm engagement**, leaving it about **0.85 mm clear of the nose boss**, and tighten the worm's set screw. Check engagement and free rotation from stop to stop before installing the cameras. The nominal 3.90 mm blind knob socket is an interference fit on a measured 4.00 mm shaft; check this fit on the loose parts first.
6. On the bench, replace each B0251's stock lens with **LN056**, thread it gently into the M12 holder, and focus on a distant subject. Secure the focus using a suitable M12 lock ring or a small removable, lens-safe locking compound; do not bond the optics. Orient **both FFC connectors upward** (180° roll from the vendor drawing; correct that image rotation in software). Insert the populated board straight from the lens side of the carrier onto the four rear seats. Use four **M2 × 8 flat-head screws** from the countersunk rear bridge, with M2 washers and nuts against the lens-facing PCB surface. The flush rear heads leave the vertical carrier-bolt tool paths clear. Check the actual PCB thickness against the vendor CAD's 2.382 mm; thinner boards may need insulating shims on the seats to preserve the front-lens datum. Attach the weather housing with four separate **M2 × 12 flat-head screws**, washers and nuts on the old 34 mm pattern. Confirm the focused lens clears the window by at least 0.3 mm before closing. Stretch the TPU cuff over the housing and seat the **30 × 2 mm window** under its front lip. See the exploded and rear assembly views below.
7. Lower each populated carrier into place with its boot flange in the sleeve groove. On the adjustable carrier, the foot's two counterbores drop over the turntable's insert bosses; the bolts set the final position. Leave the camera end of each ribbon unplugged while tightening the foot screws from above; plug it into the upward-facing socket afterward. Use **two M3 × 8 button-head screws and Ø7 washers** on the adjustable carrier, and **two M3 × 10 screws and Ø7 washers** on the fixed carrier. The specified washers preserve screw-tip clearance. Use the shown 3 mm radius upward bend, then guide each free cable around the hatch posts and down toward the controller. A straight rearward run at the top of the bend hits the adjustable-side hatch post. Only the connector and initial bend are modeled; verify the remaining free-cable route below the lid and leave slack at both yaw stops.
8. Press the **11.11 mm across-flats × 5.56 mm thick 1/4-20 nut** past the six retaining tabs. Its shoulder and snap tabs retain it without adhesive. The mount is centered left/right and sits forward of the inlet; use a pole end or compact tripod head that leaves the inlet exposed.
9. Fit the lid's recessed channel over the upper sleeve tongue and both boot tops. Tighten **six M3 × 40 socket-head screws** from underneath. Every screw engages a full 8 mm insert and leaves 0.70 mm to its pilot floor. Fit the hatch O-ring and **two M3 × 8 flat-head screws**. Connect the external supply to the rear barrel jack.

To service a camera, remove the lid, unplug its ribbon and undo its two carrier screws. Lift the populated carrier, housing, window and boot together. The retainer stays on the tray unless the turntable itself needs removal.
The checks cover exported mesh integrity, gear engagement and stops, the vendor camera board/holder/connector geometry, front board insertion, screw and nut-driver access, the initial ribbon bend (not the entire free cable), populated cartridge removal, rear I/O service and ventilation. Lens-focus and field-ray checks use the explicit limits described above; they do not establish actual camera calibration or rain resistance.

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
| 8 each | M2 × 8 flat-head screws, M2 washers and nuts | B0251 PCBs; heads in rear bridge, nuts on lens side |
| 8 each | M2 × 12 flat-head screws, M2 washers and nuts | Separate weather housings to carrier frames |
| 2 | Ø30 × 2 mm clear optical window | New wide-angle boots |
| 1 | 1/4-20 nut, 11.11 mm across flats × 5.56 mm thick | Pole/tripod socket |

The M3 washers are the normal **3.2 × 7 × 0.5 mm** size ([ISO 7089 supplier dimensions](https://www.aspenfasteners.com/content/pdf/Metric_DIN_125_spec.pdf)). There is no M3 × 5 or M3 × 6 screw and no oversized pivot washer in this revision. Socket-head and button-head lengths are measured under the head; flat-head lengths include the head. Purchased worm/wheel set screws and the two shaft thrust washers remain with their original hardware set.

The B0251 screws enter the countersunk rear bridge and pass through its PCB seats and the board into accessible lens-side nuts. Separate 12 mm screws retain each weather housing; those screws no longer pass through the PCB. The tripod nut is mechanically trapped by the existing six retaining tabs and shoulder. Bridge, carrier and hatch screws clamp their removable parts to inserts; the band is located by channels and sleeves and captured by the six case screws, while the rear I/O plate is captured by its tracks and the lid.

`check_sports_camera.py` checks all fifteen M3 insert pockets, standard M3 screw lengths with 0.30 mm extra tip allowance, the controller inserts and screws, and the cap's actual bearing faces, running clearance and capture of a lifted turntable. The camera sweep includes the stationary cap. A separate full-height wall check verifies that no case-post socket opens the sleeve exterior. Print fit, cap creep under repeated tightening, and retention under field vibration still need a physical assembly check.

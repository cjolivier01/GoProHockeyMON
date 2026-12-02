# HockeyMON sports camera

A low-profile derivative of the [HockeyMON camera case](../hockeymon-camera-case/) for two board cameras, an internal Jetson, and a removable battery. The shell is 204 mm wide, 188 mm front to back, and 54 mm tall. The lens barrels project through the angled faces. The previous case body was 81.653 mm tall before its fan assembly, so the sports camera body is about 34% thinner.

The cameras are 70° apart at center. The fixed carrier sets one heading and the other carrier has a screw-clamped arc slot for 58–82° nominal separation. Both cameras face the same side of the case. Lift the lid to aim the adjustable carrier. The centered, flat 1/4-20 mount accepts a tripod or a pole with a male stud.

## Hardware fit

| Component | Model and mounting dimensions |
| --- | --- |
| Cameras | Two Arducam **B0249** IMX477 HQ modules with the stock 6 mm CS lens. The 38 × 38 mm PCB uses the outer **34 × 34 mm** hole pattern. The stock barrel is Ø30 × 31 mm. [Arducam product page](https://www.arducam.com/b0242-arducam-imx477-hq-camera.html) · [Arducam mechanical drawing, §6](https://www.uctronics.com/download/Amazon/B0249_IMX477_HQ_Camera_for_Jetson_Datasheet.pdf#page=5) |
| Controller | Jetson Orin NX on NVIDIA **P3768-0000** reference carrier with the developer-kit heatsink and fan. The 100 × 79 mm PCB bolts down through the four developer-kit stand holes, an **86 × 58 mm** rectangle. In NVIDIA’s top view with I/O along the bottom, the holes are 4 and 90 mm from the left and 17 and 75 mm from the I/O edge. [NVIDIA mechanical drawing](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf#page=33) · [P3768 A04 fabrication files](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_reference_design_files_a04_20230320.zip) |
| Power | INIU **P62-E1** pack, sized to the larger published envelope of **110 × 71 × 29 mm**, under a padded screw-down bar. The ports point toward the rear. [INIU specifications](https://iniushop.com/en-au/collections/high-capacity-power-bank/products/iniu-p62-e1-power-bank-smallest-20000mah-65w) |

Use a fixed **15 V USB-C PD to 5.5 × 2.5 mm center-positive barrel** lead rated for 3 A. Use the pack’s 65 W OUT1 port, which offers 15 V at 3 A, and choose a low-profile right-angle barrel plug with at most 21 mm of rear body protrusion. The short rear vestibule carries the power lead and leaves the other Jetson ports accessible. The NVIDIA AC adapter can also plug directly into the exposed barrel jack for bench use. Use the standard Orin NX power profile or a lower one and check startup and sustained load with the selected lead. [NVIDIA carrier power and connector details](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) · [NVIDIA Orin NX power mode guidance](https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules/)

Fit two compatible 22-pin, 0.5 mm pitch CSI ribbons with enough slack for the full yaw sweep. Route them between the electronics bays with a shallow loop at each camera and keep the ribbons below the lid and clear of the Jetson fan. CAM0 is a two-lane port. Follow Arducam’s IMX477 driver and overlay instructions for the installed JetPack release and verify both streams together. [Arducam Orin Nano/NX camera setup](https://docs.arducam.com/Nvidia-Jetson-Camera/Nvidia-Jetson-Orin-Series/NVIDIA-Jetson-Orin-Nano%26NX/Quick-Start/)

## Build and print

```sh
make -C models3d hockeymon-sports-camera
make -C models3d hockeymon-sports-camera-renderings
```

The build writes five watertight STLs and `hockeymon_sports_camera.3mf` into `generated/`. The 3MF uses one centered part per **250 × 255 mm** plate and matches the STL orientations. Open it in Bambu Studio or OrcaSlicer and select a printer and rigid filament profile. The base sits floor-down, the lid sits exterior-down, and each carrier sits front-face-down. Add removable support in the two lens eyes for their upper bridges. The rendering target produces closed and open assembly views plus the actual 3MF plate overview.

## Assemble

1. Install ten M3 heat-set inserts in the lid and camera bosses and two more in the battery-bar bosses. These have Ø4.1 mm pockets. Fit four M2.5 inserts in the Ø3.5 mm P3768 standoff pockets. Choose insert profiles for those pilot bores and use inserts at most 4.5 mm long in the camera bosses and 5 mm long elsewhere.
2. Remove the stock plastic stand and bolt the P3768 to the four standoffs with M2.5 × 6 mm screws and washers. Leave its active cooler attached. Fit any underside M.2 hardware before bolting down the board. Drop a standard 1/4-20 hex nut into the tripod pocket from inside the case. The first nut thread sits about 5.2 mm above the bottom face. Check stud engagement before mounting.
3. Attach each bare camera PCB to its carrier with four M2 × 10 mm pan-head screws, washers, and nuts through the 34 mm pattern. Seat the PCB front against the four pads. Keep the CSI connector at the lower edge. Fit the ribbons, then lower the assembled carriers in from above with the lenses removed. Bolt each carrier down with two M3 × 10 mm button-head screws and washers. Thread the lenses on through the front openings.
4. Set the battery on its two rails. Fit the hold-down bar using two M3 × 10 mm screws with washers and use a thin compressible pad against the pack. The bar leaves about 1.3 mm for the compressed pad. Tie down cable slack and connect the battery lead. To use the external AC adapter, unplug the battery lead from the barrel jack first.
5. Loosen the adjustable carrier’s rear clamp screw and, if needed, ease its pivot screw. Aim by turning the carrier foot, then retighten both and check ribbon slack. Refit the lid with six M3 × 10 mm flat-head screws. The lid grille feeds the stock fan and the side and rear openings provide exit area.

The build checks mesh and package integrity, the yaw and lens installation paths, optical clearance, and the battery and Jetson envelopes. Physical fit, cooling, power draw, dual-camera capture, and mount strength still need bench verification. The case has open ventilation and lens apertures.

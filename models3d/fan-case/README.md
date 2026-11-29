# GoPro fan case

The rear fan mounts straight back at **0° horizontal and 0° vertical**. The
four screw bores, fan pad and optional fan adapter share that axis. Both
cameras in the Mission 1 transport insert use this configuration.

Build the complete fan case from the repository root:

```sh
make -C models3d fan-case
make -C models3d fan-case-dim-pdf check-fan-case-dim-pdf-sync
```

Install the fan or adapter screws from inside the open case before fitting
the sleeve. The model checks a 5.5 mm diameter, 2.5 mm tall screw-head
envelope. The optional adapter prints flange-down as a separate STL. If you
enable captive nuts, the default nut chamber requires a flange at least
4.5 mm thick. The standard case has an open cavity with the acoustic baffle
disabled.

![Straight fan back and profile](../mission1-field-case/renderings/mission1_straight_fan_back.png)

![Straight fan mount outside](renderings/fan_angle_straight_outside.png)
![Inside screw access](renderings/fan_angle_straight_mount_inside.png)

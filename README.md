# FLSUN Q5 — Klipper (MKS Robin Nano V3.1)

[Italiano](README.it.md)

Prebuilt **Klipper v0.14.0** firmware and the complete, calibrated
configuration for **one specific FLSUN Q5** (delta printer): an
**MKS Robin Nano V3.1** (STM32F407) instead of the stock Robin Nano v1.2,
an HGX Lite V2 direct-drive extruder, and several printed hardware
modifications.

> **This is a single-machine config, not a generic Q5 preset.** Delta
> geometry, `z_offset`, PID, input shaper and bed mesh are measured
> values for this printer (see `config/printer.cfg`). The `serial:` and
> `virtual_sdcard` paths are specific to this host (KlipPocket on
> Android) and must be adapted on any other host. In `printer.cfg` the
> authoritative calibrated values live in the auto-generated
> `SAVE_CONFIG` block at the end of the file — the commented values in
> the body of the file are stale references and must not be uncommented.

## Repository layout

```text
config/    printer.cfg            ← current, calibrated configuration
           printer-calibrato.cfg  ← previous calibrated version
firmware/  klipper.bin            ← prebuilt Klipper v0.14.0 (STM32F407)
models/    *.3mf + *.step         ← HGX Lite V2 effector parts (flat folder)
docs/images/models/               ← top / front / side renders of every model
scripts/   render_models.py      ← regenerates the model views
plugins/   (not tracked — see “Plugins”)
```

## At a glance

| Component | Detail |
|---|---|
| Board | **MKS Robin Nano V3.1** (STM32F407), replacing the stock Robin Nano v1.2 (STM32F103) |
| Drivers | 4× **TMC2209** in UART mode, 32 microsteps. Towers: `run_current` 0.85 A, tuned by `klipper_tmc_autotune` (`tuning_goal: auto`). Extruder: 0.6 A, `stealthchop_threshold: 100` |
| Hotend | **TZ 2.0 v6** (V6 style), sensor `ATC Semitec 104NT-4-R025H42G` |
| Extruder | **HGX Lite V2 direct drive**, `rotation_distance` 5.529 |
| Probe | 3-pin probe on the Z+ socket (`!PC4`), `x_offset` −1.0, `y_offset` −3.0, `z_offset` 18.297 (from `SAVE_CONFIG`) |
| Cooling | 5015 blower on the effector (`[fan]`, PB1), 4015 radial hotend fan (`[heater_fan]`, PC14, starts at 50 °C), 60 mm electronics-bay fan (no Klipper section in `printer.cfg`) |
| Input shaping | **ADXL345** on PE10 (`spi1`), shaper `mzv` 73.6 Hz (X) / `ei` 94.2 Hz (Y) |
| Host used here | KlipPocket on Android |

## Hardware modifications

1. **Main board**: MKS Robin Nano V3.1 (STM32F407) instead of the Robin
   Nano v1.2. The pinout was fully remapped for the V3.1 (see the header
   of `config/printer.cfg`); the USB CDC exposes the fixed serial name
   `FLSUNQ5`.
2. **HGX Lite V2 direct-drive extruder** with a redesigned effector:
   printed cage, 5015 fan mount and external probe/ADXL mount
   (see the models below).
3. **Cooling**: 5015 blower on the effector (printed mount), 4015 radial
   fan for the hotend, 60 mm fan for the electronics bay.
4. **Input shaping**: printed **ADXL345** mount, external probe/ADXL mount
   in `models/` (see the models below).
5. **Arm feet / springs**: printed from the external Printables model
   below (not included in this repo).

## 3D models

The `models/` folder holds the HGX Lite V2 effector parts in a single
flat folder (16 files). Every model has three rendered views — top,
front and side — under `docs/images/models/<slug>/`. The gallery below
shows the front view of each model: click a thumbnail to download the
model file. Regenerate the views with
`python3 scripts/render_models.py`.

<table>
<tr>
<td align="center"><a href="models/5015Fan_Support.3mf"><img src="docs/images/models/5015fan-support-3mf/front.png" width="150" alt="5015Fan_Support.3mf — front view"></a><br><code>5015Fan_Support.3mf</code></td>
<td align="center"><a href="models/ADLX_Pobe_External_MountQ5_a.step"><img src="docs/images/models/adlx-pobe-external-mountq5-a-step/front.png" width="150" alt="ADLX_Pobe_External_MountQ5_a.step — front view"></a><br><code>ADLX_Pobe_External_MountQ5_a.step</code></td>
<td align="center"><a href="models/ADLX_Pobe_External_MountQ5_b.step"><img src="docs/images/models/adlx-pobe-external-mountq5-b-step/front.png" width="150" alt="ADLX_Pobe_External_MountQ5_b.step — front view"></a><br><code>ADLX_Pobe_External_MountQ5_b.step</code></td>
<td align="center"><a href="models/ADLX_Probe_External_Mount.step"><img src="docs/images/models/adlx-probe-external-mount-step/front.png" width="150" alt="ADLX_Probe_External_Mount.step — front view"></a><br><code>ADLX_Probe_External_Mount.step</code></td>
</tr>
<tr>
<td align="center"><a href="models/ADLX_Probe_External_Mount_b.step"><img src="docs/images/models/adlx-probe-external-mount-b-step/front.png" width="150" alt="ADLX_Probe_External_Mount_b.step — front view"></a><br><code>ADLX_Probe_External_Mount_b.step</code></td>
<td align="center"><a href="models/ADLX_Probe_External_MountQ5_a.3mf"><img src="docs/images/models/adlx-probe-external-mountq5-a-3mf/front.png" width="150" alt="ADLX_Probe_External_MountQ5_a.3mf — front view"></a><br><code>ADLX_Probe_External_MountQ5_a.3mf</code></td>
<td align="center"><a href="models/ADLX_Probe_External_MountQ5_b.3mf"><img src="docs/images/models/adlx-probe-external-mountq5-b-3mf/front.png" width="150" alt="ADLX_Probe_External_MountQ5_b.3mf — front view"></a><br><code>ADLX_Probe_External_MountQ5_b.3mf</code></td>
<td align="center"><a href="models/Cage_Adaptor.3mf"><img src="docs/images/models/cage-adaptor-3mf/front.png" width="150" alt="Cage_Adaptor.3mf — front view"></a><br><code>Cage_Adaptor.3mf</code></td>
</tr>
<tr>
<td align="center"><a href="models/Cage_Adaptor.step"><img src="docs/images/models/cage-adaptor-step/front.png" width="150" alt="Cage_Adaptor.step — front view"></a><br><code>Cage_Adaptor.step</code></td>
<td align="center"><a href="models/DualSpaut_Duct.3mf"><img src="docs/images/models/dualspaut-duct-3mf/front.png" width="150" alt="DualSpaut_Duct.3mf — front view"></a><br><code>DualSpaut_Duct.3mf</code></td>
<td align="center"><a href="models/DualSpaut_Duct_V2.3mf"><img src="docs/images/models/dualspaut-duct-v2-3mf/front.png" width="150" alt="DualSpaut_Duct_V2.3mf — front view"></a><br><code>DualSpaut_Duct_V2.3mf</code></td>
<td align="center"><a href="models/DualSpaut_Duct_V3.3mf"><img src="docs/images/models/dualspaut-duct-v3-3mf/front.png" width="150" alt="DualSpaut_Duct_V3.3mf — front view"></a><br><code>DualSpaut_Duct_V3.3mf</code></td>
</tr>
<tr>
<td align="center"><a href="models/Duct_Dualspout.step"><img src="docs/images/models/duct-dualspout-step/front.png" width="150" alt="Duct_Dualspout.step — front view"></a><br><code>Duct_Dualspout.step</code></td>
<td align="center"><a href="models/Duct_Dualspout_v2.step"><img src="docs/images/models/duct-dualspout-v2-step/front.png" width="150" alt="Duct_Dualspout_v2.step — front view"></a><br><code>Duct_Dualspout_v2.step</code></td>
<td align="center"><a href="models/Duct_Dualspout_v3.step"><img src="docs/images/models/duct-dualspout-v3-step/front.png" width="150" alt="Duct_Dualspout_v3.step — front view"></a><br><code>Duct_Dualspout_v3.step</code></td>
<td align="center"><a href="models/Effector_Cage_Adaptor_HGXLITE2_duct_dualspout_CFD_Ver.step"><img src="docs/images/models/effector-cage-adaptor-hgxlite2-duct-dualspout-cfd-ver-step/front.png" width="150" alt="Effector_Cage_Adaptor_HGXLITE2_duct_dualspout_CFD_Ver.step — front view"></a><br><code>Effector_Cage_Adaptor_HGXLITE2_duct_dualspout_CFD_Ver.step</code></td>
</tr>
</table>

### Print-ready `.3mf` files

| File | Description |
|---|---|
| `5015Fan_Support.3mf` | 5015 fan mount for the effector |
| `ADLX_Probe_External_MountQ5_a.3mf` | External probe/ADXL mount — piece A |
| `ADLX_Probe_External_MountQ5_b.3mf` | External probe/ADXL mount — piece B |
| `Cage_Adaptor.3mf` | Effector cage adapter for the HGX Lite V2 extruder |
| `DualSpaut_Duct.3mf` | Dual-outlet duct, original version (filename spelling as in the source) |
| `DualSpaut_Duct_V2.3mf` | Dual-outlet duct, V2 |
| `DualSpaut_Duct_V3.3mf` | Dual-outlet duct, V3 |

### CAD sources (`.step`)

| File | Description |
|---|---|
| `ADLX_Pobe_External_MountQ5_a.step` | External probe/ADXL mount — piece A (filename spelling as in the source) |
| `ADLX_Pobe_External_MountQ5_b.step` | External probe/ADXL mount — piece B |
| `ADLX_Probe_External_Mount.step` | External probe/ADXL mount, piece A |
| `ADLX_Probe_External_Mount_b.step` | External probe/ADXL mount, piece B |
| `Cage_Adaptor.step` | Effector cage adapter |
| `Duct_Dualspout.step` | Dual-outlet duct, original version |
| `Duct_Dualspout_v2.step` | Dual-outlet duct, V2 |
| `Duct_Dualspout_v3.step` | Dual-outlet duct, V3 |
| `Effector_Cage_Adaptor_HGXLITE2_duct_dualspout_CFD_Ver.step` | Effector cage adaptor with dual-outlet duct, CFD version |

External models used for the modifications (not included here):

- [Arm spring — FLSUN Q5 (Printables)](https://www.printables.com/model/318513-arm-spring-flsun-q5) —
  springs / feet for the delta arms
- [Thingiverse 4598108](https://www.thingiverse.com/thing:4598108) —
  model to improve cooling of the electronics bay

## Configuration

### Use `config/printer.cfg`

Copy it to the Klipper host as `printer.cfg`, adapting the `serial:` and
`virtual_sdcard` paths to that host, then restart Klipper.

Active values (the `SAVE_CONFIG` block at the end of the file overrides
the commented values in the body):

- **Delta**: `delta_radius` 106.541246, `arm_length` 215.0, angles
  A 210.074868 / B 330.137404 / C 90.0, `position_endstop`
  A 218.061 / B 219.174 / C 218.018, `print_radius` 100,
  `minimum_z_position` −0.3.
- **Motion**: `max_velocity` 400, `max_accel` 5000,
  `max_z_velocity` 30, `max_z_accel` 400. Towers: 32 microsteps,
  `rotation_distance` 40, homing speed 20.
- **TMC2209 (UART PD5/PD7/PD4/PD9)**: towers 0.85 A with
  `interpolate: True` plus `autotune_tmc` (see “Plugins”); extruder
  0.6 A, `stealthchop_threshold: 100`.
- **Heaters**: hotend PID Kp 19.112 / Ki 7.495 / Kd 12.184, bed PID
  Kp 67.278 / Ki 2.578 / Kd 438.989 (both from `SAVE_CONFIG`).
- **Bed mesh**: 5×5, `mesh_radius` 90, `mesh_pps` 2×2, `lagrange`;
  the embedded `default` profile is loaded on homing by the `G28`
  macro (`BED_MESH_PROFILE LOAD=default`).
- **Input shaping / endstop phase**: `mzv` 73.6 Hz (X) / `ei` 94.2 Hz
  (Y); trigger phases A 61/64, B 17/64, C 13/64.
- **Infrastructure**: `gcode_arcs`, `pause_resume` with `PAUSE` /
  `RESUME` / `CANCEL_PRINT` macros, `idle_timeout` 1800 s,
  `display_status`, `print_recovery`, `delta_calibrate`,
  `resonance_tester` (ADXL345).

### Recalibrating

Start with `G28`, then run these four steps, in this order, after
hardware/mechanical changes:

1. `PROBE_CALIBRATE` — determine the probe `z_offset` / probe position.
2. `DELTA_CALIBRATE` — calibrate the delta geometry (`delta_radius`,
   angles, `position_endstop`).
3. `PROBE_CALIBRATE` — repeat it: delta recalibration changes the
   geometry, so the previous probe offset no longer applies.
4. `BED_MESH_CALIBRATE` — measure the bed mesh with the new probe offset.

Then `SAVE_CONFIG` to persist the results. `SAVE_CONFIG` regenerates
the footer block — never edit it by hand, and do not uncomment the
stale values left in the body of the file.

## Plugins

`klipper_tmc_autotune` is **not vendored in this repo**: `plugins/`
is a local, untracked clone of the upstream project and is not part
of any commit. Install it on the Klipper host that actually runs
Klipper:

- **Linux / Moonraker host**: clone
  [andrewmcgr/klipper_tmc_autotune](https://github.com/andrewmcgr/klipper_tmc_autotune)
  and run its `install.sh` (it symlinks `autotune_tmc.py`,
  `motor_constants.py` and `motor_database.cfg` into
  `klippy/extras/` and restarts Klipper).
- **KlipPocket (Android)**: `install.sh` requires systemd/Moonraker
  and does not apply. Copy (or symlink) those same three files into
  `klippy/extras/` manually instead.

In `printer.cfg` the plugin is enabled on the three towers with a
hand-written motor definition (the FLSUN motor is not in the plugin
database):

```ini
[motor_constants flsun-42SHDC4047Z-23SY]
resistance: 4.25
inductance: 0.00697
holding_torque: 0.40
max_current: 1
steps_per_revolution: 200

[autotune_tmc stepper_a]   ; same for stepper_b and stepper_c
motor: flsun-42SHDC4047Z-23SY
tuning_goal: auto
```

If the host cannot load third-party extensions, comment out the
`[motor_constants]` and `[autotune_tmc]` sections: the plain `[tmc2209]`
sections (pins, currents, `interpolate`) remain and still work.

## Firmware (`firmware/klipper.bin`)

Prebuilt binary only — no build recipe (Klipper source / `menuconfig`
settings) is included in this repo.

| | |
|---|---|
| Version | Klipper v0.14.0 |
| Target | STM32F407 (MKS Robin Nano V3.1), 48 KiB bootloader, native USB CDC on PA11/PA12 |
| Serial | `/dev/serial/by-id/usb-Klipper_stm32f407xx_FLSUNQ5-if00` |
| Size / SHA-256 | 45 956 bytes / `b396079433727ed100183aad6ea2f07f8dc37b022ea3aacaac5b00bad4e87e1f` |

To flash: copy `klipper.bin` to a FAT32 SD card, insert it into the
Robin Nano V3.1 and power on the printer (or use the MKS flashing tool).

## References

- [Klipper](https://www.klipper3d.org/) — firmware and documentation
- [Klipper Config Reference](https://www.klipper3d.org/Config_Reference.html)
  (the starting pin mapping was the `printer-flsun-q5-2020.cfg`
  example from Klipper's config set, not included here)
- [klipper_tmc_autotune](https://github.com/andrewmcgr/klipper_tmc_autotune)
  — upstream TMC autotune plugin

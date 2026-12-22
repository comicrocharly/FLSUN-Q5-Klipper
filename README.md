# FLSUN Q5 — Klipper (MKS Robin Nano V3.1)

[Italiano](README.it.md)

**Klipper v0.14.0** firmware and full configuration for my **FLSUN Q5**
(a delta printer), running an **MKS Robin Nano V3.1** control board instead of
the stock Robin Nano v1.2, plus several hardware modifications.

## Key build components

| Component | Detail |
|---|---|
| Board | **MKS Robin Nano V3.1** (STM32F407) — replaces the stock Robin Nano v1.2 (STM32F103) |
| Drivers | 4× **TMC2209** in UART mode (3 towers + extruder); towers tuned with **klipper_tmc_autotune** (plugin in [`plugins/`](plugins/)) |
| Hotend | **TZ 2.0 v6** (V6 style) |
| Extruder | **HGX Lite V2 direct drive** |
| Fans | 5015 blower (part cooling), 4015 radial (hotend), 60 mm (electronics bay, Sunon MagLev) |
| Input shaping | **ADXL accelerometer** (printed mount, see below) |

## Printer modifications

1. **Main board**: MKS Robin Nano V3.1 (STM32F407) replaces the Robin Nano
   v1.2. The pinout was fully remapped (see `config/printer.cfg`); the V3.1's
   USB CDC exposes the fixed serial name `FLSUNQ5`.
2. **HGX Lite V2 direct-drive extruder**: a new, redesigned/adapted effector
   (printed cage + 5015 fan mount, see the models table below).
3. **Cooling**: 5015 blower fan on the effector (printed mount), 4015 radial
   fan for the hotend, and a 60 mm fan for the electronics bay.
4. **Input shaping**: printed **ADXL** mount (two pieces: `adlxmount_a` and
   `adlxmount_b`) for the accelerometer sensor.
5. **Arm feet/springs**: printed following the Printables model (see
   "External models" below).

## 3D models

### HGX Lite V2 effector — updated version ([`models/HGXLiteV2_Effector/`](models/HGXLiteV2_Effector/))

Printed parts and CAD source files (`.step`) for the complete effector with
the **HGX Lite V2** extruder, external probe/ADXL mount and duct:

| File | Description |
|---|---|
| `Cage_Adaptor.3mf` / `Cage_Adaptor.step` | Effector cage adapter for the HGX Lite V2 extruder (`.3mf` print-ready, `.step` CAD) |
| `5015Fan_Support.3mf` | 5015 fan mount for the effector |
| `ADLX_Probe_External_MountQ5_a.3mf` | External probe/ADXL mount — piece A (print-ready) |
| `ADLX_Probe_External_MountQ5_b.3mf` | ADXL probe mount — piece B (print-ready) |
| `ADLX_Probe_External_Mount.step` | CAD of the probe/ADXL mount |
| `ADLX_Pobe_External_MountQ5_a.step` | CAD of the probe/ADXL mount, variant A |
| `ADLX_Pobe_External_MountQ5_b.step` | CAD of the probe/ADXL mount, variant B |
| `DualSpaut_Duct.3mf` | Dual-outlet duct (print-ready) |
| `Duct_Dualspout.step` | CAD of the dual-spout duct |

### Earlier versions ([`models/`](models/))

| File | Description |
|---|---|
| `adlxmount_a.3mf` | ADXL accelerometer mount (piece A) for input shaping |
| `adlxmount_b.3mf` | ADXL accelerometer mount (piece B) for input shaping |
| `Q5_HGXLiteV2_Effector_5015FanSupport.3mf` | 5015 fan mount for the HGX Lite V2 effector |
| `Q5_HGXLiteV2_Effector_Cage.3mf` | Effector cage for the HGX Lite V2 extruder |

External models used for the modifications:

- [Arm spring — FLSUN Q5 (Printables)](https://www.printables.com/model/318513-arm-spring-flsun-q5) —
  springs/feet for the delta arms
- [Thingiverse 4598108](https://www.thingiverse.com/thing:4598108) — model
  to improve cooling of the electronics bay

## Configuration (`config/`)

Two files are included:

| File | Description |
|---|---|
| `printer.cfg` | Complete, **tuned** configuration: Robin Nano V3.1 pinout, calibrated delta values, `z_offset`, PID, input shaping (mzv 91.4 Hz X / ei 96.4 Hz Y), `endstop_phase`, embedded 5×5 bed mesh loaded at boot |
| `printer-calibrato.cfg` | Historical version with the values saved by Klipper (now merged into `printer.cfg`) |

Common features:

- **Delta** kinematics, 100 mm print radius (`delta_radius` tuned to 106.54)
- 4× TMC2209 UART (towers at 0.8 A with **TMC autotune**, goal `silent`;
  extruder at 0.55 A stealthChop)
- Probe on the Z+ pin (`!PC4`), `z_offset` tuned to 18.237
- Calibrated 5×5 bed mesh (lagrange), embedded in the config and loaded at
  boot (`LOAD_BED_MESH`)
- `PAUSE` / `RESUME` / `CANCEL_PRINT` macros, `gcode_arcs`, `virtual_sdcard`
- Input shaping enabled (ADXL345 on PE10; measured frequencies)
- `endstop_phase` with tuned phases for all three towers

> **Calibration note**: `printer.cfg` already contains the values tuned on
> this machine; recalibration is only needed after hardware/mechanical
> changes: `DELTA_CALIBRATE` → `PROBE_CALIBRATE` → `BED_MESH_CALIBRATE` →
> `SHAPER_CALIBRATE` → `ENDSTOP_PHASE_CALIBRATE` → PID (`M303`) →
> `SAVE_CONFIG`.

## Plugins (`plugins/`)

- [`klipper_tmc_autotune`](plugins/klipper_tmc_autotune) — extension that
  automatically computes TMC driver registers from the motor's physical
  characteristics (clone of [andrewmcgr/klipper_tmc_autotune](https://github.com/andrewmcgr/klipper_tmc_autotune)).
  It is enabled in `printer.cfg` on the three towers with the **FLSUN
  42SHDC4047Z-23SY** motor: a `[motor_constants flsun-42shdc4047z-23sy]`
  section (the motor is not in the plugin database, so it is defined by hand)
  plus `[autotune_tmc stepper_a/b/c]` with goal `silent`.

> **Requirement**: the plugin must also be installed on the Klipper host that
> runs Klipper (KlipperPocket on Android): `autotune_tmc.py`,
> `motor_constants.py` and `motor_database.cfg` must live in `klippy/extras/`
> (use the repo's `install.sh` script). If the host cannot load third-party
> extensions, comment out the `[motor_constants]` and `[autotune_tmc]`
> sections in `printer.cfg`; the note there explains how to fall back to plain
> `[tmc2209]` sections.

## Firmware (`firmware/klipper.bin`)

- **Klipper v0.14.0**, target **STM32F407** (MKS Robin Nano V3.1)
- 48 KiB bootloader, native USB CDC on PA11/PA12
- Port: `/dev/serial/by-id/usb-Klipper_stm32f407xx_FLSUNQ5-if00`

To flash: copy `klipper.bin` to a FAT32 SD card, insert it into the Robin Nano
V3.1 and power on the printer (or use the MKS flashing tool).

## References

- [Klipper](https://www.klipper3d.org/) — firmware
- [FLSUN Q5 reference config](https://www.klipper3d.org/Config_Reference.html)
  (starting pin mapping: `printer-flsun-q5-2020.cfg`)
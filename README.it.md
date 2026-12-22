# FLSUN Q5 — Klipper (MKS Robin Nano V3.1)

[English](README.md)

Firmware **Klipper v0.14.0** e configurazione completa per la mia **FLSUN Q5**
(stampante delta), con scheda di controllo **MKS Robin Nano V3.1** al posto
della originale Robin Nano v1.2 e diverse modifiche hardware.

## Componenti peculiari della build

| Componente | Dettaglio |
|---|---|
| Scheda | **MKS Robin Nano V3.1** (STM32F407) — al posto della stock Robin Nano v1.2 (STM32F103) |
| Driver | 4× **TMC2209** in UART mode (3 torri + estrusore); torri tarate con **klipper_tmc_autotune** (plugin in [`plugins/`](plugins/)) |
| Hotend | **TZ 2.0 v6** (stile V6) |
| Estrusore | **HGX Lite V2 direct drive** |
| Ventole | Parte 5015, hotend 4015, vano elettronica 60 mm (Sunon MagLev) |
| Input shaping | **ADXL accelerometer** (montaggio stampato, vedi sotto) |

## Modifiche alla stampante

1. **Scheda principale**: MKS Robin Nano V3.1 (STM32F407) al posto della
   Robin Nano v1.2. Il pinout è stato interamente rimappato (vedi
   `config/printer.cfg`); la USB CDC della V3.1 espone la seriale fissa
   `FLSUNQ5`.
2. **Estrusore direct drive HGX Lite V2**: nuovo effector progettato/adattato
   (gabbia + supporto ventola 5015 stampati, vedi tabella modelli).
3. **Raffreddamento**: ventola blower 5015 sull'effector (supporto
   stampato), ventola radiale 4015 per l'hotend e ventola 60 mm per il
   vano controlli.
4. **Input shaping**: supporto **ADXL** stampato (due pezzi: `adlxmount_a`
   e `adlxmount_b`) per il sensore accelerometro.
5. **Piedini/molline braccia**: stampati secondo il modello Printables
   (vedi "Modelli esterni" più sotto).

## Modelli 3D

### Effector HGX Lite V2 — versione aggiornata ([`models/HGXLiteV2_Effector/`](models/HGXLiteV2_Effector/))

Pezzi stampati e file CAD sorgente (`.step`) dell'effector completo con
estrusore **HGX Lite V2**, montaggio sonde/ADXL esterno e duct:

| File | Descrizione |
|---|---|
| `Cage_Adaptor.3mf` / `Cage_Adaptor.step` | Adattatore gabbia effector per estrusore HGX Lite V2 (`.3mf` stampato, `.step` CAD) |
| `5015Fan_Support.3mf` | Supporto ventola 5015 per l'effector |
| `ADLX_Probe_External_MountQ5_a.3mf` | Supporto esterno sonde/ADXL — pezzo A (stampato) |
| `ADLX_Probe_External_MountQ5_b.3mf` | Supporto sonde ADXL — pezzo B (stampato) |
| `ADLX_Probe_External_Mount.step` | CAD del supporto sonde/ADXL |
| `ADLX_Pobe_External_MountQ5_a.step` | CAD supporto sonde/ADXL, variante A |
| `ADLX_Pobe_External_MountQ5_b.step` | CAD supporto sonde/ADXL, variante B |
| `DualSpaut_Duct.3mf` | Duct per erogazione doppia (stampato) |
| `Duct_Dualspout.step` | CAD del duct dual spout |

### Versioni precedenti ([`models/`](models/))

| File | Descrizione |
|---|---|
| `adlxmount_a.3mf` | Supporto ADXL accelerometer (pezzo A) per input shaping |
| `adlxmount_b.3mf` | Supporto ADXL accelerometer (pezzo B) per input shaping |
| `Q5_HGXLiteV2_Effector_5015FanSupport.3mf` | Supporto ventola 5015 per l'effector HGX Lite V2 |
| `Q5_HGXLiteV2_Effector_Cage.3mf` | Gabbia effector per estrusore HGX Lite V2 |

Modelli esterni usati per la modifica:

- [Arm spring — FLSUN Q5 (Printables)](https://www.printables.com/model/318513-arm-spring-flsun-q5) —
  molline/piedini per le braccia delta
- [Thingiverse 4598108](https://www.thingiverse.com/thing:4598108) — modello
  per migliorare il raffreddamento del vano elettronica

## Configurazione (`config/`)

Sono presenti due file:

| File | Descrizione |
|---|---|
| `printer.cfg` | Configurazione completa e **tarata**: pinout Robin Nano V3.1, valori delta calibrati, `z_offset`, PID, input shaping (mzv 91.4 Hz X / ei 96.4 Hz Y), `endstop_phase`, bed mesh 5×5 incorporata e caricata al boot |
| `printer-calibrato.cfg` | Versione storica con i valori salvati da Klipper (ora assorbiti in `printer.cfg`) |

Caratteristiche comuni:

- Cinematica **delta**, raggio di stampa 100 mm (`delta_radius` 106.54 tarato)
- 4× TMC2209 UART (torri 0.8 A con **autotune TMC**, goal `silent`; estrusore 0.55 A stealthChop)
- Probe su pin Z+ (`!PC4`), `z_offset` 18.237 tarato
- Bed mesh 5×5 (lagrange) tarata, incorporata nel cfg e caricata al boot
  (`LOAD_BED_MESH`)
- Macro `PAUSE` / `RESUME` / `CANCEL_PRINT`, `gcode_arcs`, `virtual_sdcard`
- Input shaping abilitato (ADXL345 su PE10; frequenze misurate)
- `endstop_phase` con fasi tarate per le tre torri

> **Nota calibrazioni**: `printer.cfg` contiene già i valori tarati sulla
> macchina; la ricalibrazione serve solo dopo modifiche hardware/meccaniche:
> `DELTA_CALIBRATE` → `PROBE_CALIBRATE` → `BED_MESH_CALIBRATE` →
> `SHAPER_CALIBRATE` → `ENDSTOP_PHASE_CALIBRATE` → PID (`M303`) → `SAVE_CONFIG`.

## Plugin (`plugins/`)

- [`klipper_tmc_autotune`](plugins/klipper_tmc_autotune) — estensione che calcola automaticamente i registri dei driver TMC dalle caratteristiche fisiche del motore (clone di [andrewmcgr/klipper_tmc_autotune](https://github.com/andrewmcgr/klipper_tmc_autotune)). In `printer.cfg` è attiva sulle tre torri con motore **FLSUN 42SHDC4047Z-23SY**: sezione `[motor_constants flsun-42shdc4047z-23sy]` (motore non presente nel database del plugin, definito a mano) + `[autotune_tmc stepper_a/b/c]` con goal `silent`.

> **Requisito**: il plugin va installato anche nell'host Klipper in esecuzione (KlipperPocket su Android): `autotune_tmc.py`, `motor_constants.py` e `motor_database.cfg` devono trovarsi in `klippy/extras/` (script `install.sh` del repo). Se l'host non può caricare estensioni di terze parti, commentare le sezioni `[motor_constants]` e `[autotune_tmc]` in `printer.cfg`: la nota lì presente spiega come ripiegare sui soli `[tmc2209]`.

## Firmware (`firmware/klipper.bin`)

- **Klipper v0.14.0**, target **STM32F407** (MKS Robin Nano V3.1)
- Bootloader 48 KiB, USB CDC nativo su PA11/PA12
- Porta: `/dev/serial/by-id/usb-Klipper_stm32f407xx_FLSUNQ5-if00`

Per flashare: copia `klipper.bin` su una scheda SD FAT32, inseriscila nella
Robin Nano V3.1 e accendi la stampante (oppure usa lo strumento di flash MKS).

## Riferimenti

- [Klipper](https://www.klipper3d.org/) — firmware
- [Config di riferimento FLSUN Q5](https://www.klipper3d.org/Config_Reference.html)
  (pin mapping di partenza: `printer-flsun-q5-2020.cfg`)
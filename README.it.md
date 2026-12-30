# FLSUN Q5 — Klipper (MKS Robin Nano V3.1)

[English](README.md)

Firmware **Klipper v0.14.0** precompilato e configurazione completa e
tarata per **una specifica FLSUN Q5** (stampante delta): scheda
**MKS Robin Nano V3.1** (STM32F407) al posto della stock Robin Nano
v1.2, estrusore direct drive HGX Lite V2 e diverse modifiche hardware
stampate.

> **È una configurazione per una singola macchina, non un preset
> generico per Q5.** Geometria delta, `z_offset`, PID, input shaper e
> bed mesh sono valori misurati su questa stampante (vedi
> `config/printer.cfg`). I percorsi `serial:` e `virtual_sdcard` sono
> specifici di questo host (KlipperPocket su Android) e vanno adattati
> su qualsiasi altro host. In `printer.cfg` i valori calibrati
> autorevoli sono nel blocco `SAVE_CONFIG` generato automaticamente in
> fondo al file: i valori commentati nel corpo del file sono riferimenti
> obsoleti e non vanno decommentati.

## Struttura del repository

```text
config/    printer.cfg            ← configurazione attuale, tarata
           printer-calibrato.cfg  ← bozza precedente, da non usare (vedi sotto)
firmware/  klipper.bin            ← Klipper v0.14.0 precompilato (STM32F407)
models/    HGXLiteV2_Effector/   ← pezzi effector attuali (.3mf + CAD .step)
           *.3mf                 ← pezzi ADXL / effector precedenti
plugins/   (non tracciato — vedi “Plugin”)
```

## In breve

| Componente | Dettaglio |
|---|---|
| Scheda | **MKS Robin Nano V3.1** (STM32F407), al posto della stock Robin Nano v1.2 (STM32F103) |
| Driver | 4× **TMC2209** in UART, 32 microstep. Torri: `run_current` 0.85 A, tarate con `klipper_tmc_autotune` (`tuning_goal: auto`). Estrusore: 0.6 A, `stealthchop_threshold: 100` |
| Hotend | **TZ 2.0 v6** (stile V6), sensore `ATC Semitec 104NT-4-R025H42G` |
| Estrusore | **HGX Lite V2 direct drive**, `rotation_distance` 5.529 |
| Sonda | Sonda a 3 pin sul socket Z+ (`!PC4`), `x_offset` −1.0, `y_offset` −3.0, `z_offset` 18.297 (da `SAVE_CONFIG`) |
| Raffreddamento | Blower 5015 sull'effector (`[fan]`, PB1), ventola radiale hotend 4015 (`[heater_fan]`, PC14, parte a 50 °C), ventola 60 mm per il vano elettronica (nessuna sezione Klipper in `printer.cfg`) |
| Input shaping | **ADXL345** su PE10 (`spi1`), shaper `mzv` 73.6 Hz (X) / `ei` 94.2 Hz (Y) |
| Host usato qui | KlipperPocket su Android |

## Modifiche hardware

1. **Scheda principale**: MKS Robin Nano V3.1 (STM32F407) al posto
   della Robin Nano v1.2. Il pinout è stato interamente rimappato per
   la V3.1 (vedi l'header di `config/printer.cfg`); la USB CDC espone
   il nome seriale fisso `FLSUNQ5`.
2. **Estrusore direct drive HGX Lite V2** con effector ridisegnato:
   gabbia, supporto ventola 5015 e montaggio esterno sonde/ADXL
   stampati (vedi i modelli sotto).
3. **Raffreddamento**: blower 5015 sull'effector (supporto stampato),
   ventola radiale 4015 per l'hotend e ventola 60 mm per il vano
   elettronica.
4. **Input shaping**: supporto **ADXL345** stampato. La versione
   attuale è il montaggio esterno in `models/HGXLiteV2_Effector/`; i
   pezzi precedenti `adlxmount_a` / `adlxmount_b` in `models/` sono
   stati sostituiti da quello.
5. **Piedini/molline braccia**: stampati dal modello Printables
   esterno sotto (non incluso in questo repo).

## Modelli 3D

### Effector HGX Lite V2 — versione attuale ([`models/HGXLiteV2_Effector/`](models/HGXLiteV2_Effector/))

Solo file `.3mf` pronti per la stampa. Le sorgenti CAD `.step` di
questi pezzi (6 file, ~227 MB in totale) sono conservate nella stessa
cartella ma non sono elencate qui: stampare dai file `.3mf`.

| File | Descrizione |
|---|---|
| `Cage_Adaptor.3mf` | Adattatore gabbia effector per estrusore HGX Lite V2 |
| `5015Fan_Support.3mf` | Supporto ventola 5015 per l'effector |
| `ADLX_Probe_External_MountQ5_a.3mf` | Montaggio esterno sonde/ADXL — pezzo A |
| `ADLX_Probe_External_MountQ5_b.3mf` | Montaggio esterno sonde/ADXL — pezzo B |
| `DualSpaut_Duct.3mf` | Duct a doppia uscita (ortografia del nome com'era nella sorgente) |

### Versioni precedenti ([`models/`](models/))

| File | Descrizione |
|---|---|
| `adlxmount_a.3mf` | Supporto ADXL (pezzo A), sostituito dal montaggio esterno sopra |
| `adlxmount_b.3mf` | Supporto ADXL (pezzo B), sostituito dal montaggio esterno sopra |
| `Q5_HGXLiteV2_Effector_5015FanSupport.3mf` | Supporto ventola 5015 precedente per l'effector HGX Lite V2 |
| `Q5_HGXLiteV2_Effector_Cage.3mf` | Gabbia effector precedente per estrusore HGX Lite V2 |

Modelli esterni usati per le modifiche (non inclusi qui):

- [Arm spring — FLSUN Q5 (Printables)](https://www.printables.com/model/318513-arm-spring-flsun-q5) —
  molline / piedini per le braccia delta
- [Thingiverse 4598108](https://www.thingiverse.com/thing:4598108) —
  modello per migliorare il raffreddamento del vano elettronica

## Configurazione

### Usare `config/printer.cfg`

Copiarlo sull'host Klipper come `printer.cfg`, adattando i percorsi
`serial:` e `virtual_sdcard` a quell'host, poi riavviare Klipper.

Valori attivi (il blocco `SAVE_CONFIG` in fondo al file prevale sui
valori commentati nel corpo):

- **Delta**: `delta_radius` 106.541246, `arm_length` 215.0, angoli
  A 210.074868 / B 330.137404 / C 90.0, `position_endstop`
  A 218.061 / B 219.174 / C 218.018, `print_radius` 100,
  `minimum_z_position` −0.3.
- **Movimento**: `max_velocity` 400, `max_accel` 5000,
  `max_z_velocity` 30, `max_z_accel` 400. Torri: 32 microstep,
  `rotation_distance` 40, velocità di homing 20.
- **TMC2209 (UART PD5/PD7/PD4/PD9)**: torri a 0.85 A con
  `interpolate: True` più `autotune_tmc` (vedi “Plugin”); estrusore
  a 0.6 A, `stealthchop_threshold: 100`.
- **Riscaldatori**: PID hotend Kp 19.112 / Ki 7.495 / Kd 12.184,
  PID letto Kp 67.278 / Ki 2.578 / Kd 438.989 (entrambi da
  `SAVE_CONFIG`).
- **Bed mesh**: 5×5, `mesh_radius` 90, `mesh_pps` 2×2, `lagrange`;
  il profilo `default` incorporato viene caricato all'homing dalla
  macro `G28` (`BED_MESH_PROFILE LOAD=default`).
- **Input shaping / endstop phase**: `mzv` 73.6 Hz (X) / `ei` 94.2 Hz
  (Y); fasi trigger A 61/64, B 17/64, C 13/64.
- **Infrastruttura**: `gcode_arcs`, `pause_resume` con macro
  `PAUSE` / `RESUME` / `CANCEL_PRINT`, `idle_timeout` 1800 s,
  `display_status`, `print_recovery`, `delta_calibrate`,
  `resonance_tester` (ADXL345).

### Non usare `config/printer-calibrato.cfg`

Bozza precedente conservata solo per cronologia. Differisce dalla
configurazione attuale in quasi tutti i valori calibrati: 16
microstep, torri a 1.1 A / estrusore a 0.55 A, `tuning_goal: silent`
con la vecchia definizione motore `flsun_42shdc4047`,
`rotation_distance` estrusore 5.7, offset sonda 0/0, bed mesh raggio
95 con pps 1×1 e profilo `default_PLA`, shaper 91.4 / 96.4 Hz e
`z_offset` 18.237. Quei numeri obsoleti sono quelli da cui prendevano
valori le versioni precedenti di questo README.

### Ricalibrazione

Solo dopo modifiche hardware/meccaniche. I valori sopra sono già
misurati su questa macchina:

```text
G28 → DELTA_CALIBRATE → PROBE_CALIBRATE → BED_MESH_CALIBRATE →
SHAPER_CALIBRATE → ENDSTOP_PHASE_CALIBRATE STEPPER=stepper_a/b/c →
M303 E0 C8 / M303 C0 → SAVE_CONFIG
```

Una nuova `DELTA_CALIBRATE` invalida la bed mesh. `SAVE_CONFIG`
rigenera il blocco in fondo al file: non modificarlo a mano e non
decommentare i valori obsoleti rimasti nel corpo del file.

## Plugin

`klipper_tmc_autotune` **non è incluso in questo repo**: `plugins/`
è un clone locale e non tracciato del progetto upstream e non fa
parte di nessun commit. Va installato sull'host Klipper che esegue
effettivamente Klipper:

- **Host Linux / Moonraker**: clonare
  [andrewmcgr/klipper_tmc_autotune](https://github.com/andrewmcgr/klipper_tmc_autotune)
  ed eseguire il suo `install.sh` (crea i symlink di `autotune_tmc.py`,
  `motor_constants.py` e `motor_database.cfg` in `klippy/extras/` e
  riavvia Klipper).
- **KlipperPocket (Android)**: `install.sh` richiede systemd/Moonraker
  e non si applica. Copiare (o linkare) manualmente gli stessi tre
  file in `klippy/extras/`.

In `printer.cfg` il plugin è attivo sulle tre torri con una
definizione motore scritta a mano (il motore FLSUN non è nel database
del plugin):

```ini
[motor_constants flsun-42SHDC4047Z-23SY]
resistance: 4.25
inductance: 0.00697
holding_torque: 0.40
max_current: 1
steps_per_revolution: 200

[autotune_tmc stepper_a]   ; uguale per stepper_b e stepper_c
motor: flsun-42SHDC4047Z-23SY
tuning_goal: auto
```

Se l'host non può caricare estensioni di terze parti, commentare le
sezioni `[motor_constants]` e `[autotune_tmc]`: restano le semplici
sezioni `[tmc2209]` (pin, correnti, `interpolate`) che funzionano
comunque.

## Firmware (`firmware/klipper.bin`)

Solo binario precompilato: in questo repo non è inclusa alcuna ricetta
di build (sorgenti Klipper / impostazioni `menuconfig`).

| | |
|---|---|
| Versione | Klipper v0.14.0 |
| Target | STM32F407 (MKS Robin Nano V3.1), bootloader 48 KiB, USB CDC nativo su PA11/PA12 |
| Seriale | `/dev/serial/by-id/usb-Klipper_stm32f407xx_FLSUNQ5-if00` |
| Dimensione / SHA-256 | 45 956 byte / `b396079433727ed100183aad6ea2f07f8dc37b022ea3aacaac5b00bad4e87e1f` |

Per flashare: copiare `klipper.bin` su una scheda SD FAT32,
inserirla nella Robin Nano V3.1 e accendere la stampante (oppure
usare lo strumento di flash MKS).

## Riferimenti

- [Klipper](https://www.klipper3d.org/) — firmware e documentazione
- [Klipper Config Reference](https://www.klipper3d.org/Config_Reference.html)
  (il pin mapping di partenza era l'esempio `printer-flsun-q5-2020.cfg`
  del set di configurazioni di Klipper, non incluso qui)
- [klipper_tmc_autotune](https://github.com/andrewmcgr/klipper_tmc_autotune)
  — plugin TMC autotune upstream

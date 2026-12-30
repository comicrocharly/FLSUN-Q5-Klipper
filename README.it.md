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
> specifici di questo host (KlipPocket su Android) e vanno adattati
> su qualsiasi altro host. In `printer.cfg` i valori calibrati
> autorevoli sono nel blocco `SAVE_CONFIG` generato automaticamente in
> fondo al file: i valori commentati nel corpo del file sono riferimenti
> obsoleti e non vanno decommentati.

## Struttura del repository

```text
config/    printer.cfg            ← configurazione attuale, tarata
           printer-calibrato.cfg  ← versione calibrata precedente
firmware/  klipper.bin            ← Klipper v0.14.0 precompilato (STM32F407)
models/    *.3mf + *.step         ← pezzi effector HGX Lite V2 (cartella piatta)
docs/images/models/               ← viste dall'alto / frontale / laterale dei modelli .3mf e dell'assieme effector
scripts/   render_models.py      ← rigenera le viste dei modelli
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
| Host usato qui | KlipPocket su Android |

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
4. **Input shaping**: supporto **ADXL345** stampato, montaggio esterno
   sonde/ADXL in `models/` (vedi i modelli sotto).
5. **Piedini/molline braccia**: stampati dal modello Printables
   esterno sotto (non incluso in questo repo).

## Modelli 3D

La cartella `models/` contiene i pezzi effector HGX Lite V2 in una
sola cartella piatta: 5 file `.3mf` pronti per la stampa e 6 sorgenti
CAD `.step`. Ogni file `.3mf` ha tre viste renderizzate — dall'alto,
frontale e laterale — ciascuna presa da una angolazione prospettica
leggermente inclinata, in `docs/images/models/<slug>/`. La galleria
qui sotto mostra le viste dall'alto, frontale e laterale dei quattro
modelli `.3mf` in evidenza (supporto ventola, montaggio sonde B,
adattatore gabbia e duct V3) — una riga per modello: facendo clic
su una miniatura si scarica il file del modello. Per rigenerare le
viste: `python3 scripts/render_models.py`.

### L'intero effector modificato

<p align="center"><a href="models/Cage_Adaptor.step"><img src="docs/images/models/cage-adaptor-step/front.png" width="400" alt="Cage_Adaptor.step — l'intero effector modificato come assieme unico"></a></p>

`Cage_Adaptor.step` è l'intero effector modificato come un unico
assieme (gabbia, duct, supporto ventola e montaggio sonde insieme).
Facendo clic sull'immagine si scarica il file STEP.

<table>
<tr><th align="left">Modello</th><th>Vista dall'alto</th><th>Vista frontale</th><th>Vista laterale</th></tr>
<tr>
<td><code>5015Fan_Support.3mf</code></td>
<td align="center"><a href="models/5015Fan_Support.3mf"><img src="docs/images/models/5015fan-support-3mf/top.png" width="150" alt="5015Fan_Support.3mf — vista dall'alto"></a></td>
<td align="center"><a href="models/5015Fan_Support.3mf"><img src="docs/images/models/5015fan-support-3mf/front.png" width="150" alt="5015Fan_Support.3mf — vista frontale"></a></td>
<td align="center"><a href="models/5015Fan_Support.3mf"><img src="docs/images/models/5015fan-support-3mf/side.png" width="150" alt="5015Fan_Support.3mf — vista laterale"></a></td>
</tr>
<tr>
<td><code>ADLX_Probe_External_MountQ5_b.3mf</code></td>
<td align="center"><a href="models/ADLX_Probe_External_MountQ5_b.3mf"><img src="docs/images/models/adlx-probe-external-mountq5-b-3mf/top.png" width="150" alt="ADLX_Probe_External_MountQ5_b.3mf — vista dall'alto"></a></td>
<td align="center"><a href="models/ADLX_Probe_External_MountQ5_b.3mf"><img src="docs/images/models/adlx-probe-external-mountq5-b-3mf/front.png" width="150" alt="ADLX_Probe_External_MountQ5_b.3mf — vista frontale"></a></td>
<td align="center"><a href="models/ADLX_Probe_External_MountQ5_b.3mf"><img src="docs/images/models/adlx-probe-external-mountq5-b-3mf/side.png" width="150" alt="ADLX_Probe_External_MountQ5_b.3mf — vista laterale"></a></td>
</tr>
<tr>
<td><code>Cage_Adaptor.3mf</code></td>
<td align="center"><a href="models/Cage_Adaptor.3mf"><img src="docs/images/models/cage-adaptor-3mf/top.png" width="150" alt="Cage_Adaptor.3mf — vista dall'alto"></a></td>
<td align="center"><a href="models/Cage_Adaptor.3mf"><img src="docs/images/models/cage-adaptor-3mf/front.png" width="150" alt="Cage_Adaptor.3mf — vista frontale"></a></td>
<td align="center"><a href="models/Cage_Adaptor.3mf"><img src="docs/images/models/cage-adaptor-3mf/side.png" width="150" alt="Cage_Adaptor.3mf — vista laterale"></a></td>
</tr>
<tr>
<td><code>DualSpaut_Duct_V3.3mf</code></td>
<td align="center"><a href="models/DualSpaut_Duct_V3.3mf"><img src="docs/images/models/dualspaut-duct-v3-3mf/top.png" width="150" alt="DualSpaut_Duct_V3.3mf — vista dall'alto"></a></td>
<td align="center"><a href="models/DualSpaut_Duct_V3.3mf"><img src="docs/images/models/dualspaut-duct-v3-3mf/front.png" width="150" alt="DualSpaut_Duct_V3.3mf — vista frontale"></a></td>
<td align="center"><a href="models/DualSpaut_Duct_V3.3mf"><img src="docs/images/models/dualspaut-duct-v3-3mf/side.png" width="150" alt="DualSpaut_Duct_V3.3mf — vista laterale"></a></td>
</tr>
</table>

### File `.3mf` pronti per la stampa

| File | Descrizione |
|---|---|
| `5015Fan_Support.3mf` | Supporto ventola 5015 per l'effector |
| `ADLX_Probe_External_MountQ5_a.3mf` | Montaggio esterno sonde/ADXL — pezzo A |
| `ADLX_Probe_External_MountQ5_b.3mf` | Montaggio esterno sonde/ADXL — pezzo B |
| `Cage_Adaptor.3mf` | Adattatore gabbia effector per estrusore HGX Lite V2 |
| `DualSpaut_Duct_V3.3mf` | Duct a doppia uscita, V3 (ortografia del nome com'era nella sorgente) |

### Sorgenti CAD (`.step`)

| File | Descrizione |
|---|---|
| `ADLX_Pobe_External_MountQ5_a.step` | Montaggio esterno sonde/ADXL — pezzo A (ortografia del nome com'era nella sorgente) |
| `ADLX_Pobe_External_MountQ5_b.step` | Montaggio esterno sonde/ADXL — pezzo B |
| `ADLX_Probe_External_Mount.step` | Montaggio esterno sonde/ADXL, pezzo A |
| `ADLX_Probe_External_Mount_b.step` | Montaggio esterno sonde/ADXL, pezzo B |
| `Cage_Adaptor.step` | Adattatore gabbia effector |
| `Duct_Dualspout_v3.step` | Duct a doppia uscita, V3 |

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

### Ricalibrazione

Iniziare con `G28`, poi eseguire questi quattro passaggi, in quest'
ordine, dopo modifiche hardware/meccaniche:

1. `PROBE_CALIBRATE` — determinare `z_offset` / posizione della sonda.
2. `DELTA_CALIBRATE` — calibrare la geometria delta (`delta_radius`,
   angoli, `position_endstop`).
3. `PROBE_CALIBRATE` — ripeterlo: la ricalibrazione delta cambia la
   geometria, quindi il precedente offset della sonda non vale più.
4. `BED_MESH_CALIBRATE` — misurare la bed mesh con il nuovo offset
   della sonda.

Poi `SAVE_CONFIG` per salvare i risultati. `SAVE_CONFIG` rigenera il
blocco in fondo al file: non modificarlo a mano e non decommentare i
valori obsoleti rimasti nel corpo del file.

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
- **KlipPocket (Android)**: `install.sh` richiede systemd/Moonraker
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

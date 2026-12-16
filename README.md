# FLSUN Q5 — Klipper (MKS Robin Nano V3.1)

Firmware **Klipper v0.14.0** e configurazione completa per la mia **FLSUN Q5**
(stampante delta), con scheda di controllo **MKS Robin Nano V3.1** al posto
della originale Robin Nano v1.2 e diverse modifiche hardware.

## Componenti peculiari della build

| Componente | Dettaglio |
|---|---|
| Scheda | **MKS Robin Nano V3.1** (STM32F407) — al posto della stock Robin Nano v1.2 (STM32F103) |
| Driver | 4× **TMC2209** in UART mode (3 torri + estrusore), stealthChop |
| Hotend | **TZ 2.0 v6** (stile V6) |
| Estrusore | **HGX Lite V2 direct drive** |
| Ventolaparte | **5015 Sunon MagLev** |
| Ventola hotend | **4015 Sunon MagLev** |
| Ventola vano elettronica | **60 mm Sunon MagLev** |
| Input shaping | **ADXL accelerometer** (montaggio stampato, vedi sotto) |

Tutte le ventole sono **Sunon MagLev**.

## Modifiche alla stampante

1. **Scheda principale**: MKS Robin Nano V3.1 (STM32F407) al posto della
   Robin Nano v1.2. Il pinout è stato interamente rimappato (vedi
   `config/printer.cfg`); la USB CDC della V3.1 espone la seriale fissa
   `FLSUNQ5`.
2. **Estrusore direct drive HGX Lite V2**: nuovo effector progettato/adattato
   (gabbia + supporto ventola 5015 stampati, vedi tabella modelli).
3. **Raffreddamento parte**: ventola blower **5015** con supporto dedicato
   stampato sull'effector.
4. **Raffreddamento hotend**: ventola radiale **4015 Sunon MagLev**.
5. **Vano elettronica**: ventola **60 mm** per il raffreddamento attivo del
   vano controlli.
6. **Input shaping**: supporto **ADXL** stampato (due pezzi: `adlxmount_a`
   e `adlxmount_b`) per il sensore accelerometro.
7. **Piedini/molline braccia**: stampati secondo il modello Printables
   (link below).

## Modelli 3D

Nella cartella [`models/`](models/) sono inclusi i file `.3mf` dei pezzi
stampati per la build:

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
  usato per la modifica dell'effector

## Configurazione (`config/`)

Sono presenti due file:

| File | Descrizione |
|---|---|
| `printer.cfg` | Configurazione base (pinout Robin Nano V3.1, valori di taratura da ricalibrare) |
| `printer-calibrato.cfg` | Configurazione **calibrata** con i valori salvati da Klipper: bed mesh 5×5, PID hotend/piano, frequenze input shaper (mzv 91.4 Hz X / ei 96.4 Hz Y), dati `delta_calibrate` ed `endstop_phase` |

Caratteristiche comuni:

- Cinematica **delta**, raggio di stampa 100 mm (`delta_radius` 106.5 in
  `printer.cfg`; nel cfg calibrato la calibrazione delta è salvata in
  `SAVE_CONFIG`)
- 4× TMC2209 UART (`run_current` 0.8 A, stealthChop)
- Probe su pin Z+ (`!PC4`), `z_offset` da ricalibrare con `PROBE_CALIBRATE`
- Bed mesh 5×5 bicubica, caricata al boot (`LOAD_BED_MESH`)
- Macro `PAUSE` / `RESUME` / `CANCEL_PRINT`, `gcode_arcs`, `virtual_sdcard`
- Input shaping (ADXL) presente nel cfg ma commentato: da abilitare dopo la
  misura delle frequenze di risonanza

> **Nota calibrazioni** (solo per `printer.cfg`): i valori di taratura
> (`delta_radius`, `angle`, `position_endstop`, `z_offset`, PID) derivano
> dalla vecchia scheda e sono da ricalibrare sulla nuova
> (`printer-calibrato.cfg` contiene già i valori tarati): `DELTA_CALIBRATE` → `PROBE_CALIBRATE` →
> `BED_SCREWS_ADJUST` / `BED_MESH_CALIBRATE` → PID (`M303`) → `SAVE_CONFIG`.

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

# Soft power: Hold switch on/off with a clean shutdown

**Status:** planned (software ready, hardware not built yet).

Right now the Hold switch pulls the LiPo Rider's EN pad to GND, which cuts 5V to the
Pi instantly. A hard power cut can corrupt the SD card; it already emptied a netplan
file once. This design keeps the same feel (slide Hold to switch on/off), but the Pi
shuts down cleanly first and then switches its own power off.

The idea comes from RSF's SpotifyPod build. He keeps an Adafruit PowerBoost enabled
from the Pi's UART TX pin, wired through a diode. Here a dedicated GPIO, driven by the
`gpio-poweroff` overlay, does that job instead. It doesn't depend on the serial console,
and the pin drops low only at the very end of power-off.

## How the LiPo Rider Plus EN works

Source: Seeed's schematic "Lipo Rider Plus_SCH.pdf", in
`files.seeedstudio.com/wiki/Lipo-Rider-Plus/img/202002729_Lipo_Rider_Plus.zip`.

- The 5V output goes through a P-MOSFET high-side switch, **Q1 (AON7403)**. **R32 100k**
  holds Q1's gate off.
- **Q2 (2N7002)** turns Q1 on. Q2's gate is driven from the **EN** net through **R48 1k**.
  **R46 100k** pulls that gate to GND, with **C42 10nF** across it.
- The **EN pad** is the common pin of the slide switch **SW1**:
  - SW1 pos. 1 ties EN through **R47 10k** to the internal boost output, so the output is on.
  - SW1 pos. 3 ties EN to GND, so the output is off. This is why "EN to GND" works today.
- **With SW1 removed, EN idles low (output off) through R46, and any voltage of about
  2.5V or more on EN turns the output on.** 3.3V from a GPIO or the battery voltage both work.
- The 3V3 pad comes from regulator U3, fed straight from BAT, so it's **always on**.
- The charger/boost chip is **U1 ETA9740**. It keeps running when the output is switched
  off, so expect a small standby drain from the battery.

## Circuit

```
 Rider BAT+ ──────────── Hold switch COMMON
                         Hold switch ON-leg ── node S
                                                │
                 S ──►|── D1 (Schottky) ────────┤
                                                ├──── Rider EN  (SW1 removed: R46 100k pulls it low)
 Pi GPIO17 (pin 11) ──►|── D2 (Schottky) ───────┘
   (gpio-poweroff: high while running, low at power-off)

                 S ── R1 100k ── GND            (S = 0V when the switch is off)

 Pi GPIO27 (pin 13) ──►|── D3 (Schottky) ── S   (anode at the GPIO; internal pull-up)
   reads 1 when S = battery voltage (diode blocks it), reads ~0.3V = 0 when S = 0V
```

The Hold switch's OFF-leg stays unconnected. The common pin is currently wired to GND
and has to move to BAT+.

### Parts

| Ref | Part | Note |
|---|---|---|
| D1, D2, D3 | Schottky diode, e.g. BAT43 / BAT42 / BAT54 (SOD-123 or glass) | Low Vf matters for D3: the GPIO must read below ~0.8V |
| R1 | 100k resistor | pull-down on node S |
| SW1 | remove from the Rider | also saves height |

### Behaviour

| Action | What happens |
|---|---|
| Hold → ON | S = BAT → D1 → EN high → 5V on → Pi boots. Once the kernel loads gpio-poweroff, GPIO17 also holds EN (D2). |
| Hold → OFF | D1 stops conducting, but GPIO17 still holds EN. `click` sees GPIO27 = 0 for 1 s and runs `systemctl poweroff`. At the very end, gpio-poweroff drives GPIO17 low, EN drops, and the power is off. |
| Menu → Shut down (Hold still ON) | The Pi halts, but the switch still holds EN, so the board stays powered (idle) until you slide Hold to OFF. That cuts it at once, because GPIO17 is already low. |
| Menu → Reboot | The switch holds EN, so the board stays powered. |
| Hold OFF while booting | Power stays on until gpio-poweroff loads and `click` starts, then a clean shutdown follows. |

## Software (already in the repo)

- `setup/install.sh` adds `dtoverlay=gpio-poweroff,gpiopin=17,active_low=1` to `config.txt`.
- `clickwheel_c/click.c` sets GPIO27 as an input with a pull-up. When the pin reads 0
  for 1 s (`HOLD_OFF_MS`), it runs `systemctl poweroff --no-block`. Unconnected, the pin
  reads 1, so nothing happens.

## Build steps

1. Remove the Hold-switch wire that goes to Rider EN. Today the common pin is on GND
   and the off-leg is on EN.
2. Desolder **SW1** from the LiPo Rider Plus. Check with a multimeter: the 5V pad should
   now read 0V with the battery connected.
3. Rewire the Hold switch: **common → Rider BAT+**, **on-leg → node S**. Which leg is
   "on" depends on how the switch sits in the case; check it with a multimeter.
4. Solder D1 (S → EN), D2 (GPIO17 → EN), R1 (S → GND) and D3 (GPIO27 → S). Mind the
   diode direction: the stripe (cathode) goes towards EN, and towards S for D3.
5. Kapton over everything; node S carries battery voltage.

## Test plan

1. Battery connected, Hold OFF: 5V pad = 0V. Hold ON: the Pi boots.
2. `pinctrl get 17` should show the pin driven high (`op dh`). `pinctrl get 27` should
   read `hi` with Hold ON.
3. Slide Hold OFF: after ~1 s the boot-log console shows the shutdown, the screen goes
   dark, and the 5V pad drops to 0V a few seconds later.
4. Check the boot afterwards with `journalctl --list-boots`: the previous boot should
   end with a normal shutdown, not stop abruptly.

## Later: on the custom PCB

The same circuit, plus a fuel gauge (MAX17048, I2C on GPIO2/3), so that the Pi also
shuts down cleanly when the battery runs low. Today the Rider has no low-battery
signal, unlike the PowerBoost's LBO pin.

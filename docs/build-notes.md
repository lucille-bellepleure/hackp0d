# Build notes

Running notes on the hardware: what we learned, what to change, and ideas for later.

## Wiring lessons (from RSF's SpotifyPod build)

RSF's build uses the same 4th-gen iPod, the same Waveshare 2" ST7789V module, the same
FPC-8P clickwheel breakout and `DATA_PIN 5`. Our software descends from it via sPot.

- **Remove the LCD module's pin header** and solder wires straight to the pads
  (VCC GND DIN CLK CS DC RST BL). Trim the module's sides if it doesn't fit.
- **Use thin, flexible wire**: 30 AWG Kynar wire-wrap wire instead of Dupont jumpers,
  which kept breaking here.
- **Lay the wires side by side as a flat ribbon** and tape it with Kapton. Cross the
  hinge in one flat band, which bends evenly. A loose bundle pulls on single wires.
- **Make the wires long enough to open the case like a book** while everything is
  connected.
- **Kapton the whole metal back** before mounting anything. The iPod back is steel and
  conducts. Also Kapton over every solder joint.
- **Power the clickwheel from the LCD's VCC/GND pads** so fewer wires cross the hinge.
  - ⚠️ **In this build the LCD VCC is on 5V (pin 4). The clickwheel is 3.3V only.**
  - Either move LCD VCC to 3.3V (pin 1 or 17; the Waveshare module runs fine on 3.3V)
    and then chain the clickwheel off it, or chain only GND.
- **Haptic motor**: MMBT3904 + 1k base resistor + flyback diode. Glue the motor to the
  **metal case**; on the 3D-printed base the vibration was damped.

Sources:
- RSF (RSF Lightronics blog), "SpotifyPod": a step-by-step hardware write-up of sPot with an SPI display, the PowerBoost EN latch, LBO and haptics
- sPot by Guy Dupont: https://github.com/dupontgu/retro-ipod-spotify-client

## Power

- **Measured battery life: about 1.5 h on the 1200 mAh (4.44 Wh) 603450 cell.**

  | Run | Use | On battery | Power gone | Runtime |
  |---|---|---|---|---|
  | 2026-12-15 | menus, put.io sync over Wi-Fi (1.4 GB), screen on a lot | 19:44 | 21:17 | 1 h 33 min |
  | 2026-12-15/16 | music over Bluetooth (WF-C510), screen asleep, Wi-Fi idle | 23:42 | 01:13:36 | 1 h 31 min |

  - The Rider LEDs showed half after about 45-50 min. The LEDs follow voltage, not capacity.
  - `vcgencmd get_throttled` stayed `0x0` until the last entry: there was no under-voltage
    warning. The Rider cuts 5V abruptly when the cell is empty, so the Pi gets no warning
    and can't shut down cleanly. A fuel gauge (MAX17048) is needed for a low-battery
    shutdown.
  - The 21:17 "mystery" power loss matches the second run almost to the minute, so it
    was the empty battery, not a short.
  - Rough draw: about 4.4 Wh in 1.5 h is ≈ 3 W from the cell (Pi, Wi-Fi/BT, boost
    losses). Rule of thumb: about 1.25 h per 1000 mAh, so 2400 mAh ≈ 3 h, 3200 mAh ≈ 4 h,
    4000 mAh ≈ 5 h.
- Logging: `hackpod-powerlog.service` writes `vcgencmd get_throttled` every 10 s to
  `/var/log/hackpod-power.log`, and the journal is persistent.
  - The Pi has no RTC. Lines written right after boot carry the last saved time until
    NTP syncs, so the `boot` lines can look out of order.
- USB-C unplug brownout: the 5V dips during the charger switchover. Fix: 470µF/10V
  electrolytic across 5V/GND. A charger with a proper power path fixes it for good
  (see the custom PCB section).
- Clean on/off with the Hold switch: see [power-switch.md](power-switch.md).

## Bigger battery: a MacBook Air cell

- A MacBook Air pack holds several flat cells (2 in series at 7.6V). **One cell** is a 3.8V
  LiPo of roughly 2500 mAh (11") to 3500 mAh (13"). Read the pack label: pack mAh ÷ cells
  in parallel.
  - That's 2-3x the 603450, so roughly 3-4.5 h of music instead of ~1.5 h.
  - ⚠️ Our battery space is about **55 × 80 mm**. A 13" Air pack (A1496) is ~292 × 138 mm
    for 4 cells, so its cells are probably too large. One reference build did fit a
    MacBook cell; measure the cell before buying a laptop for it.
- Before buying: if the MacBook boots, look at System Information → Power. Cycle count
  should be under about 500 and condition "Normal". **Never use a swollen pack.**
- Taking a cell out safely:
  - Unplug the pack first and use plastic tools only.
  - Loosen the glue with isopropyl alcohol and pry slowly. Never bend or puncture a cell.
  - Cut the tabs **one at a time** and Kapton each bare tab immediately.
  - Only use cells between 3.0 and 4.2V.
  - Work outdoors or on stone, with a metal bin or sand nearby.
- **A single cell has no protection.** The Seeed wiki asks for a battery with its own
  protector. Add a DW01-based protection board (over-discharge and short circuit)
  between the cell and the Rider.

## Battery options (checked 2026-12-16)

Space for the battery: about **55 × 80 mm** (depth still to measure).

- **Next step, free:** two identical LP603450 1200 mAh cells (the one in the case plus a
  spare) **in parallel**, side by side (2 × 34 = 68 mm × 50 mm), giving 2400 mAh, about 3 h.
  Both have a protection board. Charge both to 4.2 V and connect them only within 0.1 V
  of each other. Never wire them in series.
- **Best:** one new protected cell of about 50 × 75 mm, as thick as fits: 605075 is about
  2400 mAh, 805075 about 3200 mAh.
- Checked and rejected:
  - Phone cells, too large: Redmi Note 4/4X (79 × 65 mm), Mi 5 BM22 (69 × 58 mm),
    iPhone SE (90 × 32 mm)
  - Laptop and iPad cells: much too large
  - Original iPod 616-0183 (old, ~700 mAh)
  - Bare 642046 cell (no protection)
  - A TomTom GO 720 pack is possible stacked, but measure it first.

## Fitting it in the case

- The case is the **thick 4th gen (40 GB)**: ~18.8 mm outside, with an 8 mm hard drive bay.
- Layout that works (from the reference builds):
  - front shell: LCD behind the window, clickwheel below it
  - back shell: Pi, battery and charger, with the original top board (Hold, jack, piezo)
    at the top
  - USB through the old dock opening
- Still to measure:
  - inside of the back shell (L × W × depth)
  - the trimmed LCD (W × H × thickness)
  - the front shell (clickwheel depth, screen window position)
  - Rider thickness including USB-C
- Thinning options:
  - desolder the Pi's mini-HDMI and micro-USB ports (unused; power comes in on pin 2)
  - remove the Rider's SW1, which the soft-power design needs anyway

## Custom PCB (later)

Plan: one carrier board in the shape of the case, with the **Pi Zero 2 W soldered flat
on top** (the RP3A0 chip isn't sold to individuals). On the board:

- USB-C and a charger with power path (e.g. BQ24074), plus a 5V boost (e.g. TPS61023).
  This replaces the Rider and fixes the unplug brownout.
- MAX17048 fuel gauge for battery % and a low-battery shutdown
- FPC connector for the clickwheel, and a connector or pads for the LCD
- the soft-power circuit from power-switch.md
- later: a PCM5102A DAC for the headphone jack, and a haptic driver

Alternative: Raspberry Pi Compute Module 4 (wireless, 55 × 40 mm) on the carrier.
- Much faster, with eMMC instead of an SD card.
- Draws roughly 2-4x the power, so it needs the bigger battery. Stock is patchy.

Existing projects to look at: ePiPod (Del Hatch, PCBWay), PiPod (PCBWay),
ipodrpi (github.com/syproduction/ipodrpi).

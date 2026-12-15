# hackp0d
mplur.eth technologies 2023

## DIY
### Hardware List: 
- Raspberry Pi Zero 2 W
- iPod front, clickwheel, back
- Waveshare 2inch LCD Module (ST7789V, SPI)
- 8 pins pinout for clickwheel to rpi connection
- Battery
- Seeed LiPo Rider Plus (charger + 5V boost)
- SD Card
- Raspberry Pi Cam (or any cam)
### Wiring
Pi header pin numbers are **physical** pins. Pin 1 is the square pad at the SD-card end, on the inner row; even pins are on the board edge.

**Clickwheel (FPC-8P breakout -> Pi)**

| Breakout pad | Signal | Pi pin | GPIO |
|---|---|---|---|
| 8 | 3.3V | 1 (or 17) | - |
| 1 | GND | 9 (any GND) | - |
| 7 | Clock | 16 | GPIO23 |
| 3 | Data | 29 | GPIO5 |
| 2, 4, 5, 6 | unused | - | - |

**Waveshare 2inch LCD -> Pi** (verified pins; driver line in `setup/install.sh`)

| LCD pin | Pi pin | GPIO |
|---|---|---|
| VCC | 4 | 5V |
| GND | 14 | - |
| DIN | 19 | GPIO10 (MOSI) |
| CLK | 23 | GPIO11 (SCLK) |
| CS | 24 | GPIO8 (CE0) |
| DC | 18 | GPIO24 |
| RST | 22 | GPIO25 |
| BL | 12 | GPIO18 |

**Power (Seeed LiPo Rider Plus)**

| From | To |
|---|---|
| Battery red (+) | Rider BAT |
| Battery black (-) | Rider GND (next to BAT) |
| Rider 5V | Pi pin 2 |
| Rider GND | Pi pin 6 |

Never put 5V on the clickwheel. Never wire the Pi to BAT (raw ~3.7V).

**On/off (original iPod Hold switch)**

| Now | Planned (soft power, see [docs/power-switch.md](docs/power-switch.md)) |
|---|---|
| Switch common → GND, off-leg → Rider EN (hard power cut) | Rider SW1 removed. Switch common → BAT+, on-leg → node S. S → diode → EN. GPIO17 (pin 11) → diode → EN. GPIO27 (pin 13) → diode → S. S → 100k → GND |

Other pins in use: GPIO18 = LCD backlight (hardware PWM, dimmed by `click`),
GPIO26 = haptic motor (planned). GPIO2/3 are kept free for the I2C fuel gauge.

More hardware notes (wiring tips, battery, case fit, custom PCB): [docs/build-notes.md](docs/build-notes.md).

### Software setup
Flash Raspberry Pi OS Lite (64-bit), copy this repo to the Pi, then run `./setup/install.sh`.

## Apps
### Home
### Settings
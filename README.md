

https://github.com/user-attachments/assets/60908684-791f-48e0-900e-3034ce7c79b7

# Real-Time Spotify LCD Lyric Display

A low-latency desktop companion ("desk buddy") that automatically detects songs playing on Windows/Spotify, fetches timestamped `.lrc` lyrics, and streams them over high-speed USB Serial to an I2C 20x4 character LCD.

![Hardware Setup]
<img width="2048" height="1536" alt="I2C_Module" src="https://github.com/user-attachments/assets/289f7ed4-ff36-468f-be1a-cbb2db55766d" />
<img width="2048" height="1536" alt="GND VCC" src="https://github.com/user-attachments/assets/999a5729-999a-400f-8bcd-411dd5a7fa79" />
<img width="2048" height="1536" alt="SDA SCL" src="https://github.com/user-attachments/assets/f8e40bf3-080d-49a4-a7bc-3e1726175149" />


## Features
* **Automatic Windows/Spotify Sync:** Uses the Windows Runtime Media API (`winrt`) to read live track metadata and playback timestamps without needing third-party Spotify developer API keys.
* **Sub-15ms Serial Protocol:** Engineered a pipe-delimited (`|`) packet structure over `115200` baud USB Serial with custom buffer timeouts (`10ms`) to eliminate display lag.
* **Live Beat Calibration:** Built-in hotkey interrupts (`+` / `-`) allow real-time `±0.2s` offset adjustments while audio is playing.
* **Custom Instrumental Glyphs:** Detects intros and instrumental gaps (`>6.5s`) and renders custom 5×8 pixel CGRAM eighth-note icons (`♪`) on the LCD.
* **Dual-Mode Operation:** Switch seamlessly between live Spotify auto-sync and manual `.lrc` search mode.

## Parts List

| Qty | Component | Notes / Specs |
| :--- | :--- | :--- |
| **1x** | **Arduino Mega 2560** | Any 5V Arduino (Uno/Nano) or ESP32 works by updating `COM_PORT` and I2C pins |
| **1x** | **20x4 Character LCD with I2C Backpack** | Uses a **PCF8574** I2C expander chip (default address `0x27` or `0x3F`) so the screen only needs 4 wires instead of 16 |
| **4x** | **Jumper Wires** | Connects `GND`, `VCC`, `SDA`, and `SCL` between the LCD backpack and Arduino |
| **1x** | **USB Type-B Data Cable** | Connects the Arduino Mega to the PC for both 5V power and serial data |
| **1x** | **Windows 10/11 PC** | Runs Python 3 and Spotify (or any Windows media player) |

## Hardware & Tech Stack
* **Microcontroller:** Arduino Mega 2560 *(migrating to LOLIN ESP32-C3 Mini for V2)*
* **Display:** 20x4 Character LCD with PCF8574 I2C Backpack (`0x27`)
* **Firmware:** C++ (`Wire.h`, `LiquidCrystal_I2C.h`)
* **Host Software:** Python 3 (`asyncio`, `pyserial`, `syncedlyrics`, `winrt`)

## Wiring Pinout

| 20x4 I2C LCD | Arduino Mega 2560 |
| :--- | :--- |
| **GND** | GND |
| **VCC** | 5V |
| **SDA** | Pin 20 (SDA) |
| **SCL** | Pin 21 (SCL) |

## How to Use (Quick Start)

### 1. Flash the Firmware
1. Open `lcd_lyric_receiver.ino` in the **Arduino IDE**.
2. Install the **`LiquidCrystal I2C`** library (by Frank de Brabander) via the Library Manager.
3. Update `LCD_COLS` and `LCD_ROWS` at the top of the sketch if using a `16x2` screen instead of `20x4` (and change `0x27` to `0x3F` if your I2C backpack uses `0x3F`).
4. Select your board and COM port, click **Upload**, and **close the Arduino IDE** afterward so the COM port is free.

### 2. Install Python Dependencies
1. Make sure **Python 3** is installed on your Windows PC.
2. Open a terminal in the project folder and run:
   ```bash
   pip install -r requirements.txt
   ```

### 3. Configure & Run
1. Open `lyrics.py` and set `COM_PORT` at the top to match your Arduino's port (e.g., `'COM9'`).
2. Run the controller script:
   ```bash
   python lyrics.py
   ```
3. Choose your mode from the terminal menu:
   * **Mode `1` — Spotify / Windows Auto-Sync:** Automatically detects any song playing on Spotify or Windows Media, fetches synced `.lrc` lyrics, and locks to playback.
     * Press **`+`** or **`-`** anytime in the terminal to nudge lyric timing earlier or later by `±0.2s`.
     * Press **`Ctrl + C`** to return to the main menu.
   * **Mode `2` — Manual Song Search:** Type any song title and artist, and press **Enter** right when you hit Play.

## Engineering Challenges & Solutions
1. **Eliminating 1-Second Display Lag:** Arduino's default `Serial.readStringUntil()` waits `1000ms` for trailing bytes. Configuring `Serial.setTimeout(10)` alongside `115200` baud reduced display latency to near-instantaneous updates.
2. **Fixing Asynchronous Clock Drift:** Windows' media session timeline updates intermittently rather than every millisecond. I solved this by interpolating live position (`time.time() - last_updated_time`) whenever `playback_status == 4` (Playing).
3. **Microcontroller Memory Constraints:** Offloaded regex `.lrc` parsing and space-aware word wrapping (`textwrap`) to the Python host, keeping the embedded C++ firmware lightweight and deterministic.

## V2 Roadmap
* [ ] Migrate firmware to **ESP32-C3 Mini** for a smaller footprint and optional Wi-Fi streaming.
* [ ] Design and 3D-print an angled desktop enclosure with physical tactile buttons for live offset adjustment.

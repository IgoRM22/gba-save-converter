# GBA Save Converter

Convert GBA saves between **gpSP** (`.sav`) and **VBAnext** (`.eps`) formats — with a simple GUI.

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Why does this exist?

gpSP and VBAnext use incompatible save formats:

| Core | Format |
|------|--------|
| **gpSP** | Raw binary — just the actual save data |
| **VBAnext** | 139264-byte container with padding (`0xFF`), where each save type occupies a specific region |

This tool converts between both directions.

---

## Supported save types

| Size | Type | Games |
|------|------|-------|
| 512 B | EEPROM 4Kbit | — |
| 8 KB | EEPROM 64Kbit | Zelda: Minish Cap, Pokémon |
| 32 KB | SRAM | Most RPGs |
| 64 KB | Flash 512Kbit | — |
| 128 KB | Flash 1Mbit | — |

---

## Usage

### Option A — GUI (Windows .exe)
Download `GBA Save Converter.exe` from [Releases](../../releases), double-click and go.

### Option B — Run from source
Requires Python 3.8+

```bash
# GUI
python "GBA Save Converter.pyw"

# Command line
python sav_to_eps.py "YourGame.sav"
python sav_to_eps.py "YourGame.sav" "output.eps"
```

### Option C — Build .exe yourself
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "GBA Save Converter" "GBA Save Converter.pyw"
# Output: dist/GBA Save Converter.exe
```

---

## How the format works

Based on [`gbaconv.c`](https://github.com/libretro/vba-next/tree/master/libretro/gbaconv) from libretro/vba-next.

The VBAnext container layout (139264 bytes total):

```
Offset 0x00000 → 0x1FFFF  : SRAM / Flash data (or 0xFF if EEPROM)
Offset 0x20000 → 0x21FFF  : EEPROM data (or 0xFF if SRAM/Flash)
```

---

## License
MIT

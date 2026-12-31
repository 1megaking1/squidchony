// Board wiring and fixed constants. See docs/hardware.md for the schematic notes.
#pragma once
#include <stdint.h>

#define FIRMWARE_VERSION "0.1.0"

// ---- Pins (Raspberry Pi Pico 2 W) -------------------------------------------------------
// These follow the wiring map (docs/wiring.md); tools/wiring_map.py --check compares the two.
// Avoid GP23/24/25/29: the Pico 2 W uses them for the wireless chip.
constexpr int PIN_RADAR_ADC = 27;  // ADC1: amplifier output through the 10k/15k divider
constexpr int PIN_BATT_ADC = 26;   // ADC0: battery through 470k/100k + 100 nF
constexpr int ADC_CH_RADAR = PIN_RADAR_ADC - 26;
constexpr int ADC_CH_BATT = PIN_BATT_ADC - 26;

constexpr int PIN_SPI_MISO = 0;    // SPI0 (only the display's microSD would use MISO)
constexpr int PIN_TFT_CS = 1;
constexpr int PIN_SPI_SCK = 2;
constexpr int PIN_SPI_MOSI = 3;
constexpr int PIN_TFT_DC = 4;
constexpr int PIN_TFT_RST = 5;
constexpr int PIN_TFT_BL = 6;      // backlight: on/off only, never PWM (PWM is radar noise)
constexpr int PIN_SD_CS = 7;       // display board microSD, unused for now (held high)

constexpr int PIN_BTN_READ = 22;   // to GND when pressed, internal pull-up
constexpr int PIN_BTN_MODE = 28;
// The lights in the buttons, straight to the pins: each color has its own wire, and the three
// share one that goes to 5 V or to ground, whichever way the button is made (controls.cpp
// finds out). On 5 V they need pins that can take it, so not GP26-GP28.
constexpr int PIN_READ_BLUE = 21;
constexpr int PIN_READ_GREEN = 20;
constexpr int PIN_READ_RED = 19;
constexpr int PIN_MODE_BLUE = 18;
constexpr int PIN_MODE_GREEN = 17;
constexpr int PIN_MODE_RED = 16;
// Soft power switch: high holds the chrono on (2N3904 pulling the P-MOSFET's gate low).
// MODE turns it on by itself through a diode; the firmware takes over within a moment.
constexpr int PIN_POWER_HOLD = 15;
// Radar and amplifier power (second P-MOSFET switch): high = powered.
constexpr int PIN_RADAR_EN = 9;

// The Pico 2 W's 3.3 V buck-boost (RT6154) skips pulses at light load ("PFM"), which puts
// bursts of noise in the audio band where the Doppler tones live. Its MODE pin is wired to
// the wireless chip's GPIO1; high forces steady PWM. arduino-pico numbers those GPIOs 64+.
constexpr int PIN_SMPS_MODE = 64 + 1;

// ---- Analog front end -------------------------------------------------------------------
constexpr float ADC_VREF = 3.3f;
constexpr float BATT_DIVIDER = 5.7f;      // (470k + 100k) / 100k
// The divider sits after the reverse-polarity Schottky (1N5817), which drops about this
// much at the chrono's current. Set to 0 if the divider is wired straight to the battery.
constexpr float BATT_DIODE_V = 0.25f;
constexpr float BATT_LOW_CELL_V = 3.3f;   // warn below this per cell (2S pack)
constexpr uint16_t CLIP_LO = 40;          // op-amp output rails seen through the divider
constexpr uint16_t CLIP_HI = 3680;

// ---- Radar ------------------------------------------------------------------------------
constexpr float RADAR_F0_HZ = 24.125e9f;  // CDM324 nominal; per-unit error goes in "cal"

// ---- Wi-Fi ------------------------------------------------------------------------------
constexpr const char* AP_PREFIX = "CHRONO-";  // + 4 hex digits from the board ID
constexpr uint8_t AP_IP[4] = {192, 168, 4, 1};
constexpr const char* MDNS_NAME = "chrono";   // http://chrono.local

// Ullibox – pins and settings. See doc/prototype-1.md for the wiring.
#pragma once

// ---- Pins (LOLIN S3 Pro) ---------------------------------------------------
// Shared SPI bus: onboard microSD slot + RC522
constexpr int PIN_SPI_SCK = 12;
constexpr int PIN_SPI_MOSI = 11;
constexpr int PIN_SPI_MISO = 13;
constexpr int PIN_SD_CS = 46;  // fixed by the board
constexpr int PIN_RC522_CS = 10;
constexpr int PIN_RC522_RST = 9;

// MAX98357A
constexpr int PIN_I2S_BCLK = 15;
constexpr int PIN_I2S_LRC = 16;
constexpr int PIN_I2S_DOUT = 17;
constexpr int PIN_AMP_SD = 18;  // LOW = amp off

// Controls (switch to GND, internal pull-ups; all RTC pins for wake-up)
constexpr int PIN_BTN_PLAY = 4;
constexpr int PIN_BTN_PAUSE = 5;
// Volume control: 1 = B10K potentiometer (3 pins), 0 = EC11 rotary encoder.
// Must match VOLUME_CONTROL in hardware-design.py (knob bore).
#define VOLUME_POT 1
// Potentiometer: middle pin -> GPIO 6, outer pins -> GPIO 7 and GND.
// GPIO 7 powers the pot only while the box is awake (no drain in sleep).
constexpr int PIN_POT_WIPER = 6;
constexpr int PIN_POT_POWER = 7;
constexpr bool POT_REVERSE = false;  // true if turning right makes it quieter
// Encoder: A / B / push switch -> GND
constexpr int PIN_ENC_A = 6;
constexpr int PIN_ENC_B = 7;
constexpr int PIN_ENC_SW = 8;

// Status LED, common cathode RGB
constexpr int PIN_LED_R = 14;
constexpr int PIN_LED_G = 21;
constexpr int PIN_LED_B = 47;

// Analog inputs
constexpr int PIN_VBAT_SENSE = 1;  // 100k / 100k divider from the battery
constexpr float VBAT_DIVIDER = 2.0f;
constexpr int PIN_VBUS_SENSE = 2;  // divider from the board's VIN (USB 5 V): top 2 x 100k in parallel, bottom 100k
constexpr int VBUS_PRESENT_MV = 2200;

// ---- Volume (hearing protection) -------------------------------------------
constexpr uint8_t VOLUME_STEPS = 21;  // library scale 0..21
constexpr uint8_t VOLUME_MAX = 13;    // hard cap for small ears – raise carefully
constexpr uint8_t VOLUME_START = 7;   // used after the first boot
constexpr int ENC_STEPS_PER_DETENT = 4;  // EC11: 4 transitions per click

// ---- Power ------------------------------------------------------------------
constexpr uint32_t IDLE_SLEEP_MS = 5UL * 60UL * 1000UL;  // nothing playing → deep sleep
constexpr int BATT_WARN_MV = 3600;    // red blinking
constexpr int BATT_CUTOFF_MV = 3450;  // stop and sleep (ME6211 LDO needs headroom)
constexpr int BATT_FULL_MV = 4150;    // "charged" while on USB

// ---- Wi-Fi upload mode -----------------------------------------------------
constexpr const char* WIFI_AP_PASSWORD = "ullibox123";  // min. 8 characters
constexpr uint32_t WIFI_TIMEOUT_MS = 15UL * 60UL * 1000UL;

// ---- Buttons ----------------------------------------------------------------
constexpr uint32_t BTN_LONG_MS = 1000;   // next / previous track
constexpr uint32_t BTN_HOLD_MS = 3000;   // pause: power off
constexpr uint32_t BTN_WIFI_MS = 5000;   // encoder push: Wi-Fi mode

// ---- LED --------------------------------------------------------------------
constexpr uint8_t LED_MAX = 60;  // of 255 – bright enough, saves battery
// All three LED resistors are 68 ohm: red gets more current than green/blue,
// so the channels are balanced in software (percent of the requested value).
constexpr uint8_t LED_GAIN_R = 50, LED_GAIN_G = 200, LED_GAIN_B = 200;

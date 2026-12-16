// Ullibox firmware – NFC cartridge music player for kids.
//
// Cards:   every NFC tag plays the audio files in /cards/<UID>/ on the SD card
//          (or a folder named in /cards.txt). Unknown tags get a new folder.
// Buttons: play (long: next track), pause (long: previous, hold 3 s: off),
//          knob = volume (capped); encoder: push = play/pause, hold 5 s = Wi-Fi;
//          potentiometer: hold play 5 s = Wi-Fi.
// USB:     connected to a computer or phone the box becomes a USB drive.
// Wi-Fi:   access point "Ullibox-XXXX" with an upload page at 192.168.4.1.
// Power:   deep sleep after 5 idle minutes or at low battery; wake with a button.

#include <Arduino.h>
#include <FS.h>
#include <MFRC522.h>
#include <Preferences.h>
#include <SD.h>
#include <SPI.h>
#include <USB.h>
#include <USBMSC.h>
#include <WebServer.h>
#include <WiFi.h>
#include <driver/rtc_io.h>
#include <esp_sleep.h>
#include <soc/gpio_reg.h>

#include <algorithm>
#include <vector>

#include "Audio.h"
#include "config.h"
#include "web_page.h"

#if ARDUINO_USB_MODE
#error "Build with -DARDUINO_USB_MODE=0 (TinyUSB) – see platformio.ini"
#endif

// ---------------------------------------------------------------------------
// Globals
// ---------------------------------------------------------------------------

USBCDC USBSerial;
USBMSC MSC;
#define LOG(...) USBSerial.printf(__VA_ARGS__)

Audio audio;
MFRC522 rfid(PIN_RC522_CS, PIN_RC522_RST);
Preferences prefs;
WebServer server(80);

enum class Mode { Normal, UsbDrive, Wifi };
Mode mode = Mode::Normal;

bool sdOk = false;
volatile bool usbConnectRequest = false;
volatile bool usbDisconnectRequest = false;

// player
String cardUid;    // currently inserted card ("" = none)
String cardDir;    // its folder
std::vector<String> playlist;
int track = 0;
bool playing = false;
bool paused = false;
volatile bool eofFlag = false;
uint8_t volume = VOLUME_START;
uint32_t volumeChangedAt = 0;
bool volumeDirty = false;
uint32_t lastResumeSave = 0;

// power / timing
uint32_t lastActivity = 0;
int batteryMv = 4000;
uint32_t lowSince = 0;
uint32_t wifiLastRequest = 0;

// LED flash override
uint8_t flashR = 0, flashG = 0, flashB = 0;
uint32_t flashUntil = 0;

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------

void flash(uint8_t r, uint8_t g, uint8_t b, uint32_t ms) {
	flashR = r;
	flashG = g;
	flashB = b;
	flashUntil = millis() + ms;
}

void touch() { lastActivity = millis(); }

void ampEnable(bool on) { digitalWrite(PIN_AMP_SD, on ? HIGH : LOW); }

bool isAudioFile(const String& name) {
	String n = name;
	n.toLowerCase();
	for (const char* ext : {".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus"}) {
		if (n.endsWith(ext)) return true;
	}
	return false;
}

bool safePath(const String& p) { return p.startsWith("/") && p.indexOf("..") < 0; }

String baseName(const String& p) {
	int i = max(p.lastIndexOf('/'), p.lastIndexOf('\\'));
	return i >= 0 ? p.substring(i + 1) : p;
}

int readBatteryMv() { return (int)(analogReadMilliVolts(PIN_VBAT_SENSE) * VBAT_DIVIDER); }

bool usbPowered() { return analogReadMilliVolts(PIN_VBUS_SENSE) > VBUS_PRESENT_MV; }

// ---------------------------------------------------------------------------
// Rotary encoder (interrupt, IRAM-safe register read)
// ---------------------------------------------------------------------------

volatile int32_t encTicks = 0;
volatile uint8_t encState = 0;

void IRAM_ATTR encoderIsr() {
	static const int8_t table[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};
	uint32_t in = REG_READ(GPIO_IN_REG);
	uint8_t s = (((in >> PIN_ENC_A) & 1) << 1) | ((in >> PIN_ENC_B) & 1);
	encTicks += table[(encState << 2) | s];
	encState = s;
}

int takeEncoderSteps() {
#if VOLUME_POT
	return 0;
#else
	static int32_t consumed = 0;
	noInterrupts();
	int32_t t = encTicks;
	interrupts();
	int steps = (t - consumed) / ENC_STEPS_PER_DETENT;
	consumed += steps * ENC_STEPS_PER_DETENT;
	return steps;
#endif
}

// ---------------------------------------------------------------------------
// Potentiometer (ADC, smoothed, with hysteresis so the volume doesn't flicker)
// ---------------------------------------------------------------------------

float potFiltered = -1;

float readPotPosition() {  // 0 .. VOLUME_MAX
	int r = analogRead(PIN_POT_WIPER);
	if (POT_REVERSE) r = 4095 - r;
	potFiltered = potFiltered < 0 ? r : potFiltered * 0.85f + r * 0.15f;
	return potFiltered * VOLUME_MAX / 4095.0f;
}

// steps needed to follow the knob, 0 while it stays within the dead band
int takePotSteps(uint8_t current) {
#if VOLUME_POT
	static uint32_t last = 0;
	if (millis() - last < 20) return 0;
	last = millis();
	float pos = readPotPosition();
	if (fabsf(pos - current) < 0.7f) return 0;
	return constrain((int)lroundf(pos), 0, (int)VOLUME_MAX) - current;
#else
	return 0;
#endif
}

// ---------------------------------------------------------------------------
// Buttons (polled, debounced)
// ---------------------------------------------------------------------------

enum class Press { None, Short, Long, Hold, VeryLong };

struct Button {
	int pin;
	bool down = false;
	bool raw = false;
	uint32_t rawSince = 0;
	uint32_t downSince = 0;
	bool holdFired = false;
	bool veryLongFired = false;

	explicit Button(int p) : pin(p) {}

	Press poll(uint32_t holdMs, uint32_t veryLongMs) {
		uint32_t now = millis();
		bool r = digitalRead(pin) == LOW;
		if (r != raw) {
			raw = r;
			rawSince = now;
		}
		if (now - rawSince < 30 || raw == down) {
			if (down && !holdFired && holdMs && now - downSince >= holdMs) {
				holdFired = true;
				return Press::Hold;
			}
			if (down && !veryLongFired && veryLongMs && now - downSince >= veryLongMs) {
				veryLongFired = true;
				return Press::VeryLong;
			}
			return Press::None;
		}
		down = raw;
		if (down) {
			downSince = now;
			holdFired = veryLongFired = false;
			return Press::None;
		}
		if (holdFired || veryLongFired) return Press::None;
		return now - downSince >= BTN_LONG_MS ? Press::Long : Press::Short;
	}
};

Button btnPlay(PIN_BTN_PLAY);
Button btnPause(PIN_BTN_PAUSE);
Button btnKnob(PIN_ENC_SW);

// ---------------------------------------------------------------------------
// Status LED
// ---------------------------------------------------------------------------

uint8_t ledGain(uint8_t v, uint8_t gainPct) { return (uint8_t)min(255, v * gainPct / 100); }

void ledSet(uint8_t r, uint8_t g, uint8_t b) {
	ledcWrite(PIN_LED_R, ledGain(r, LED_GAIN_R));
	ledcWrite(PIN_LED_G, ledGain(g, LED_GAIN_G));
	ledcWrite(PIN_LED_B, ledGain(b, LED_GAIN_B));
}

uint8_t breathe(uint32_t periodMs, uint8_t maxV) {
	float x = (millis() % periodMs) / (float)periodMs;
	float v = 0.5f - 0.5f * cosf(2 * PI * x);
	return (uint8_t)(maxV * (0.08f + 0.92f * v));
}

void updateLed() {
	uint32_t now = millis();
	if (now < flashUntil) return ledSet(flashR, flashG, flashB);
	if (!sdOk) return ledSet((now % 400) < 200 ? LED_MAX : 0, 0, 0);
	if (mode == Mode::UsbDrive) return ledSet(0, 0, LED_MAX);
	if (mode == Mode::Wifi) {
		uint8_t v = breathe(2000, LED_MAX);
		return ledSet(v, 0, v);
	}
	bool usb = usbPowered();
	if (!usb && batteryMv < BATT_WARN_MV) return ledSet((now % 2000) < 150 ? LED_MAX : 0, 0, 0);
	if (usb && batteryMv < BATT_FULL_MV) {
		uint8_t v = breathe(3000, LED_MAX);
		return ledSet(v, v / 3, 0);  // orange: charging
	}
	if (playing && !paused) return ledSet(0, breathe(4000, LED_MAX / 2), 0);
	if (cardUid.length()) return ledSet(0, LED_MAX / 4, 0);
	if (usb) return ledSet(0, LED_MAX / 3, 0);  // charged
	ledSet(0, (now % 3000) < 60 ? LED_MAX / 2 : 0, 0);  // idle heartbeat
}

// ---------------------------------------------------------------------------
// Resume positions (NVS)
// ---------------------------------------------------------------------------

struct Resume {
	uint16_t track;
	uint32_t seconds;
};

String resumeKey(const String& uid) { return uid.length() > 15 ? uid.substring(uid.length() - 15) : uid; }

void saveResume() {
	if (!cardUid.length() || playlist.empty()) return;
	Resume r{(uint16_t)track, audio.getAudioCurrentTime()};
	prefs.begin("resume", false);
	prefs.putBytes(resumeKey(cardUid).c_str(), &r, sizeof(r));
	prefs.end();
	lastResumeSave = millis();
}

bool loadResume(const String& uid, Resume& r) {
	prefs.begin("resume", true);
	bool ok = prefs.getBytes(resumeKey(uid).c_str(), &r, sizeof(r)) == sizeof(r);
	prefs.end();
	return ok;
}

void clearResume(const String& uid) {
	prefs.begin("resume", false);
	prefs.remove(resumeKey(uid).c_str());
	prefs.end();
}

void saveVolume() {
	prefs.begin("ullibox", false);
	prefs.putUChar("vol", volume);
	prefs.end();
	volumeDirty = false;
}

// ---------------------------------------------------------------------------
// Cards and playback
// ---------------------------------------------------------------------------

String uidHex(const MFRC522::Uid& uid) {
	String s;
	char b[3];
	for (byte i = 0; i < uid.size; i++) {
		snprintf(b, sizeof(b), "%02X", uid.uidByte[i]);
		s += b;
	}
	return s;
}

// /cards.txt: lines "04A1B2C3D4E5F6 = /Stories/Benjamin" (optional aliases)
String folderForCard(const String& uid) {
	File f = SD.open("/cards.txt");
	if (f) {
		while (f.available()) {
			String line = f.readStringUntil('\n');
			line.trim();
			if (!line.length() || line[0] == '#') continue;
			int eq = line.indexOf('=');
			if (eq < 0) continue;
			String key = line.substring(0, eq);
			String val = line.substring(eq + 1);
			key.trim();
			val.trim();
			key.toUpperCase();
			if (key == uid && safePath(val)) {
				f.close();
				return val;
			}
		}
		f.close();
	}
	return "/cards/" + uid;
}

void buildPlaylist(const String& dir) {
	playlist.clear();
	File d = SD.open(dir);
	if (!d || !d.isDirectory()) return;
	for (File f = d.openNextFile(); f; f = d.openNextFile()) {
		String n = f.name();
		if (!f.isDirectory() && !n.startsWith(".") && isAudioFile(n)) playlist.push_back(dir + "/" + n);
	}
	std::sort(playlist.begin(), playlist.end(), [](const String& a, const String& b) { return strcasecmp(a.c_str(), b.c_str()) < 0; });
}

void stopPlayback() {
	if (playing) audio.stopSong();
	playing = paused = false;
	ampEnable(false);
}

bool playTrack(int idx, int32_t seconds) {
	if (idx < 0 || idx >= (int)playlist.size()) return false;
	track = idx;
	ampEnable(true);
	audio.setVolume(volume);
	if (!audio.connecttoFS(SD, playlist[idx].c_str(), seconds > 0 ? seconds : -1)) {
		LOG("cannot play %s\n", playlist[idx].c_str());
		ampEnable(false);
		return false;
	}
	LOG("playing %s @%ds\n", playlist[idx].c_str(), (int)seconds);
	playing = true;
	paused = false;
	touch();
	return true;
}

void newCardFolder(const String& uid) {
	String dir = "/cards/" + uid;
	SD.mkdir("/cards");
	SD.mkdir(dir);
	File f = SD.open(dir + "/_put_audio_files_here.txt", FILE_WRITE);
	if (f) {
		f.println("Copy the audio files for this card into this folder.");
		f.println("They play in alphabetical order (01 ..., 02 ...).");
		f.close();
	}
}

void onCardInserted(const String& uid) {
	touch();
	cardUid = uid;
	File last = SD.open("/last_card.txt", FILE_WRITE);
	if (last) {
		last.println(uid);
		last.close();
	}
	cardDir = folderForCard(uid);
	LOG("card %s -> %s\n", uid.c_str(), cardDir.c_str());
	if (!SD.exists(cardDir)) {
		newCardFolder(uid);
		cardDir = "/cards/" + uid;
	}
	buildPlaylist(cardDir);
	if (playlist.empty()) {
		flash(LED_MAX, LED_MAX, LED_MAX, 1500);  // white: new / empty card
		return;
	}
	Resume r{0, 0};
	if (loadResume(uid, r) && r.track < playlist.size()) {
		playTrack(r.track, r.seconds > 3 ? r.seconds - 3 : 0);  // repeat the last seconds
	} else {
		playTrack(0, 0);
	}
}

void onCardRemoved() {
	if (playing) saveResume();
	stopPlayback();
	cardUid = "";
	cardDir = "";
	playlist.clear();
	touch();
}

void onTrackEnd() {
	if (track + 1 < (int)playlist.size()) {
		playTrack(track + 1, 0);
	} else {
		LOG("story finished\n");
		stopPlayback();
		clearResume(cardUid);  // start from the beginning next time
	}
}

void pollCard() {
	static uint32_t last = 0;
	static uint8_t misses = 0;
	if (millis() - last < 250) return;
	last = millis();

	byte atqa[2];
	byte size = sizeof(atqa);
	rfid.PCD_StopCrypto1();
	bool present = rfid.PICC_WakeupA(atqa, &size) == MFRC522::STATUS_OK && rfid.PICC_ReadCardSerial();
	if (present) {
		misses = 0;
		String uid = uidHex(rfid.uid);
		rfid.PICC_HaltA();
		if (uid != cardUid) {
			if (cardUid.length()) onCardRemoved();
			onCardInserted(uid);
		}
	} else if (cardUid.length() && ++misses >= 2) {
		LOG("card removed\n");
		onCardRemoved();
	}
}

void togglePause() {
	if (!cardUid.length()) return;
	if (playing) {
		audio.pauseResume();
		paused = !paused;
		ampEnable(!paused);
		if (paused) saveResume();
	} else if (!playlist.empty()) {
		Resume r{0, 0};
		if (loadResume(cardUid, r) && r.track < playlist.size()) playTrack(r.track, r.seconds);
		else playTrack(0, 0);
	}
	touch();
}

void changeVolume(int steps) {
	int v = constrain((int)volume + steps, 0, (int)VOLUME_MAX);
	if (v == volume) {
		if (steps > 0) flash(LED_MAX, LED_MAX / 3, 0, 150);  // at the cap
		return;
	}
	volume = v;
	audio.setVolume(volume);
	volumeDirty = true;
	volumeChangedAt = millis();
	touch();
}

// ---------------------------------------------------------------------------
// SD card
// ---------------------------------------------------------------------------

bool mountSd() {
	digitalWrite(PIN_RC522_CS, HIGH);  // keep the reader off the bus while the card starts
	digitalWrite(PIN_SD_CS, HIGH);
	sdOk = SD.begin(PIN_SD_CS, SPI, 20000000, "/sd", 5);
	if (!sdOk) LOG("SD card missing or unreadable\n");
	return sdOk;
}

// ---------------------------------------------------------------------------
// USB drive mode
// ---------------------------------------------------------------------------

static int32_t mscRead(uint32_t lba, uint32_t offset, void* buffer, uint32_t bufsize) {
	if (mode != Mode::UsbDrive) return -1;
	uint8_t* p = (uint8_t*)buffer;
	for (uint32_t i = 0; i < bufsize / 512; i++) {
		if (!SD.readRAW(p + i * 512, lba + i)) return -1;
	}
	return bufsize;
}

static int32_t mscWrite(uint32_t lba, uint32_t offset, uint8_t* buffer, uint32_t bufsize) {
	if (mode != Mode::UsbDrive) return -1;
	for (uint32_t i = 0; i < bufsize / 512; i++) {
		if (!SD.writeRAW(buffer + i * 512, lba + i)) return -1;
	}
	return bufsize;
}

static bool mscStartStop(uint8_t power_condition, bool start, bool load_eject) {
	if (load_eject && !start) usbDisconnectRequest = true;  // "eject" on the computer
	return true;
}

static void usbEvent(void* arg, esp_event_base_t base, int32_t id, void* data) {
	if (base != ARDUINO_USB_EVENTS) return;
	if (id == ARDUINO_USB_STARTED_EVENT) usbConnectRequest = true;
	if (id == ARDUINO_USB_STOPPED_EVENT || id == ARDUINO_USB_SUSPEND_EVENT) usbDisconnectRequest = true;
}

void enterUsbMode() {
	if (!sdOk || mode == Mode::UsbDrive) return;
	if (playing) saveResume();
	stopPlayback();
	mode = Mode::UsbDrive;
	MSC.mediaPresent(true);
	LOG("USB drive mode\n");
}

void leaveUsbMode() {
	if (mode != Mode::UsbDrive) return;
	MSC.mediaPresent(false);
	delay(50);
	SD.end();  // drop cached FAT data, the computer may have changed everything
	mountSd();
	mode = Mode::Normal;
	cardUid = "";  // re-read the card
	touch();
	LOG("USB drive mode ended\n");
}

// ---------------------------------------------------------------------------
// Wi-Fi upload mode
// ---------------------------------------------------------------------------

File uploadFile;

String jsonEscape(const String& s) {
	String o;
	for (char c : s) {
		if (c == '"' || c == '\\') o += '\\';
		if ((uint8_t)c >= 0x20) o += c;
	}
	return o;
}

String readName(const String& dir) {
	File f = SD.open(dir + "/name.txt");
	if (!f) return "";
	String n = f.readStringUntil('\n');
	f.close();
	n.trim();
	return n;
}

void apiStatus() {
	wifiLastRequest = millis();
	String last;
	File f = SD.open("/last_card.txt");
	if (f) {
		last = f.readStringUntil('\n');
		last.trim();
		f.close();
	}
	char buf[200];
	snprintf(buf, sizeof(buf), "{\"battery_mv\":%d,\"total\":%llu,\"free\":%llu,\"last_card\":\"%s\"}", readBatteryMv(), SD.totalBytes(),
	         SD.totalBytes() - SD.usedBytes(), jsonEscape(last).c_str());
	server.send(200, "application/json", buf);
}

void apiList() {
	wifiLastRequest = millis();
	String out = "[";
	File root = SD.open("/cards");
	bool firstCard = true;
	if (root && root.isDirectory()) {
		for (File d = root.openNextFile(); d; d = root.openNextFile()) {
			if (!d.isDirectory()) continue;
			String dir = String("/cards/") + d.name();
			if (!firstCard) out += ",";
			firstCard = false;
			out += "{\"dir\":\"" + jsonEscape(dir) + "\",\"name\":\"" + jsonEscape(readName(dir)) + "\",\"files\":[";
			bool firstFile = true;
			for (File f = d.openNextFile(); f; f = d.openNextFile()) {
				String n = f.name();
				if (f.isDirectory() || !isAudioFile(n)) continue;
				if (!firstFile) out += ",";
				firstFile = false;
				out += "{\"n\":\"" + jsonEscape(n) + "\",\"s\":" + String((uint32_t)f.size()) + "}";
			}
			out += "]}";
		}
	}
	out += "]";
	server.send(200, "application/json", out);
}

void apiDelete() {
	wifiLastRequest = millis();
	String p = server.arg("path");
	if (!safePath(p) || !p.startsWith("/cards/")) return server.send(400, "text/plain", "bad path");
	server.send(SD.remove(p) ? 200 : 404, "text/plain", "ok");
}

void apiName() {
	wifiLastRequest = millis();
	String dir = server.arg("dir");
	if (!safePath(dir) || !SD.exists(dir)) return server.send(400, "text/plain", "bad dir");
	File f = SD.open(dir + "/name.txt", FILE_WRITE);
	if (!f) return server.send(500, "text/plain", "write failed");
	f.println(server.arg("name"));
	f.close();
	server.send(200, "text/plain", "ok");
}

void apiUploadData() {
	wifiLastRequest = millis();
	HTTPUpload& up = server.upload();
	if (up.status == UPLOAD_FILE_START) {
		String dir = server.arg("dir");
		String name = baseName(up.filename);
		if (!safePath(dir) || !isAudioFile(name)) return;
		SD.mkdir(dir);
		uploadFile = SD.open(dir + "/" + name, FILE_WRITE);
		LOG("upload %s/%s\n", dir.c_str(), name.c_str());
	} else if (up.status == UPLOAD_FILE_WRITE && uploadFile) {
		uploadFile.write(up.buf, up.currentSize);
	} else if (up.status == UPLOAD_FILE_END && uploadFile) {
		uploadFile.close();
	} else if (up.status == UPLOAD_FILE_ABORTED && uploadFile) {
		String path = uploadFile.path();
		uploadFile.close();
		SD.remove(path);
	}
}

void enterWifiMode() {
	if (!sdOk || mode != Mode::Normal) return;
	if (playing) saveResume();
	stopPlayback();
	String ssid = "Ullibox-" + String((uint32_t)(ESP.getEfuseMac() >> 24) & 0xFFFF, HEX);
	WiFi.mode(WIFI_AP);
	WiFi.softAP(ssid.c_str(), WIFI_AP_PASSWORD);
	static bool routes = false;
	if (!routes) {
		routes = true;
		server.on("/", []() {
			wifiLastRequest = millis();
			server.send(200, "text/html", WEB_PAGE);
		});
		server.on("/api/status", HTTP_GET, apiStatus);
		server.on("/api/list", HTTP_GET, apiList);
		server.on("/api/delete", HTTP_POST, apiDelete);
		server.on("/api/name", HTTP_POST, apiName);
		server.on("/api/upload", HTTP_POST, []() { server.send(200, "application/json", "{\"ok\":true}"); }, apiUploadData);
	}
	server.begin();
	mode = Mode::Wifi;
	wifiLastRequest = millis();
	LOG("Wi-Fi: %s / %s at http://%s\n", ssid.c_str(), WIFI_AP_PASSWORD, WiFi.softAPIP().toString().c_str());
}

void leaveWifiMode() {
	if (mode != Mode::Wifi) return;
	server.stop();
	WiFi.softAPdisconnect(true);
	WiFi.mode(WIFI_OFF);
	mode = Mode::Normal;
	cardUid = "";  // re-read the card, its folder may have changed
	touch();
}

// ---------------------------------------------------------------------------
// Deep sleep
// ---------------------------------------------------------------------------

const gpio_num_t WAKE_PINS[] = {(gpio_num_t)PIN_BTN_PLAY, (gpio_num_t)PIN_BTN_PAUSE, (gpio_num_t)PIN_ENC_SW};
const gpio_num_t HOLD_LOW_PINS[] = {(gpio_num_t)PIN_AMP_SD, (gpio_num_t)PIN_RC522_RST, (gpio_num_t)PIN_LED_R, (gpio_num_t)PIN_LED_G, (gpio_num_t)PIN_LED_B,
#if VOLUME_POT
                                     (gpio_num_t)PIN_POT_POWER,  // pot off: no current through it in sleep
#endif
};

void goToSleep() {
	LOG("going to sleep\n");
	if (playing) saveResume();
	if (volumeDirty) saveVolume();
	stopPlayback();
	leaveWifiMode();
	for (int i = 0; i < 3; i++) {  // three red blinks
		ledSet(LED_MAX, 0, 0);
		delay(150);
		ledSet(0, 0, 0);
		delay(150);
	}
	// wait until all buttons are released, otherwise we wake up immediately
	uint32_t t = millis();
	while ((digitalRead(PIN_BTN_PLAY) == LOW || digitalRead(PIN_BTN_PAUSE) == LOW || digitalRead(PIN_ENC_SW) == LOW) && millis() - t < 10000) delay(10);

	SD.end();
	for (int p : {PIN_LED_R, PIN_LED_G, PIN_LED_B}) ledcDetach(p);
	for (gpio_num_t p : HOLD_LOW_PINS) {
		pinMode(p, OUTPUT);
		digitalWrite(p, LOW);  // amp off, RC522 hard power-down, LED off
		gpio_hold_en(p);
	}
	gpio_deep_sleep_hold_en();

	uint64_t mask = 0;
	for (gpio_num_t p : WAKE_PINS) {
		mask |= 1ULL << p;
		rtc_gpio_pullup_en(p);
		rtc_gpio_pulldown_dis(p);
	}
	esp_sleep_pd_config(ESP_PD_DOMAIN_RTC_PERIPH, ESP_PD_OPTION_ON);
	esp_sleep_enable_ext1_wakeup_io(mask, ESP_EXT1_WAKEUP_ANY_LOW);
	if (!usbPowered()) esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_VBUS_SENSE, 1);  // plugging in wakes up (charge LED)
	esp_deep_sleep_start();
}

void checkPower() {
	static uint32_t last = 0;
	if (millis() - last < 1000) return;
	last = millis();
	batteryMv = (batteryMv * 3 + readBatteryMv()) / 4;
	bool usb = usbPowered();

	if (!usb && batteryMv < BATT_CUTOFF_MV) {
		if (!lowSince) lowSince = millis();
		if (millis() - lowSince > 10000) goToSleep();
	} else {
		lowSince = 0;
	}

	bool busy = (playing && !paused) || mode != Mode::Normal || usb;
	if (busy) touch();
	if (millis() - lastActivity > IDLE_SLEEP_MS) goToSleep();
}

// ---------------------------------------------------------------------------
// Audio library callback
// ---------------------------------------------------------------------------

void audioInfo(Audio::msg_t m) {
	if (m.e == Audio::evt_eof) eofFlag = true;
}

// ---------------------------------------------------------------------------
// Setup / loop
// ---------------------------------------------------------------------------

void setup() {
	// release everything that was held during deep sleep
	gpio_deep_sleep_hold_dis();
	for (gpio_num_t p : HOLD_LOW_PINS) gpio_hold_dis(p);
	for (gpio_num_t p : WAKE_PINS) rtc_gpio_deinit(p);

	pinMode(PIN_AMP_SD, OUTPUT);
	ampEnable(false);
	pinMode(PIN_RC522_CS, OUTPUT);
	digitalWrite(PIN_RC522_CS, HIGH);
	pinMode(PIN_SD_CS, OUTPUT);
	digitalWrite(PIN_SD_CS, HIGH);
#if VOLUME_POT
	for (int p : {PIN_BTN_PLAY, PIN_BTN_PAUSE, PIN_ENC_SW}) pinMode(p, INPUT_PULLUP);  // ENC_SW: unused, kept high
	pinMode(PIN_POT_POWER, OUTPUT);
	digitalWrite(PIN_POT_POWER, HIGH);
#else
	for (int p : {PIN_BTN_PLAY, PIN_BTN_PAUSE, PIN_ENC_SW, PIN_ENC_A, PIN_ENC_B}) pinMode(p, INPUT_PULLUP);
#endif
	for (int p : {PIN_LED_R, PIN_LED_G, PIN_LED_B}) ledcAttach(p, 5000, 8);
	ledSet(0, LED_MAX / 2, 0);
	analogSetAttenuation(ADC_11db);
	batteryMv = readBatteryMv();

#if VOLUME_POT
	delay(2);
	for (int i = 0; i < 30; i++) readPotPosition();  // settle the filter
	volume = constrain((int)lroundf(readPotPosition()), 0, (int)VOLUME_MAX);  // the knob position is the volume
#else
	attachInterrupt(PIN_ENC_A, encoderIsr, CHANGE);
	attachInterrupt(PIN_ENC_B, encoderIsr, CHANGE);

	prefs.begin("ullibox", true);
	volume = min(prefs.getUChar("vol", VOLUME_START), VOLUME_MAX);
	prefs.end();
#endif

	SPI.begin(PIN_SPI_SCK, PIN_SPI_MISO, PIN_SPI_MOSI);
	mountSd();  // SD first, then the reader (shared bus)
	rfid.PCD_Init();

	// USB: serial log + mass storage of the SD card (media appears on connect)
	USBSerial.setTxTimeoutMs(0);
	USBSerial.begin();
	MSC.vendorID("Ullibox");
	MSC.productID("Ullibox SD");
	MSC.productRevision("1.0");
	MSC.onRead(mscRead);
	MSC.onWrite(mscWrite);
	MSC.onStartStop(mscStartStop);
	MSC.mediaPresent(false);
	MSC.isWritable(true);
	if (sdOk) MSC.begin(SD.numSectors(), SD.sectorSize());
	USB.onEvent(usbEvent);
	USB.productName("Ullibox");
	USB.begin();

	Audio::audio_info_callback = audioInfo;
	audio.setPinout(PIN_I2S_BCLK, PIN_I2S_LRC, PIN_I2S_DOUT);
	audio.setVolumeSteps(VOLUME_STEPS);
	audio.setVolume(volume);
	audio.forceMono(true);  // one speaker: mix left and right

	LOG("Ullibox ready, battery %d mV, volume %d\n", batteryMv, volume);
	touch();
}

void loop() {
	if (usbConnectRequest) {
		usbConnectRequest = false;
		enterUsbMode();
	}
	if (usbDisconnectRequest) {
		usbDisconnectRequest = false;
		leaveUsbMode();
	}

	switch (mode) {
		case Mode::Normal: {
			if (sdOk) pollCard();
			if (eofFlag) {
				eofFlag = false;
				onTrackEnd();
			}

			Press p = btnPlay.poll(0, VOLUME_POT ? BTN_WIFI_MS : 0);
			if (VOLUME_POT && p == Press::VeryLong) enterWifiMode();
			else if (p == Press::Short) {
				if (paused) togglePause();
				else if (!playing) togglePause();
			} else if (p == Press::Long && playing) {
				playTrack(min(track + 1, (int)playlist.size() - 1), 0);
			}

			p = btnPause.poll(BTN_HOLD_MS, 0);
			if (p == Press::Short && playing && !paused) togglePause();
			else if (p == Press::Long && playing) {
				int prev = audio.getAudioCurrentTime() > 5 ? track : max(track - 1, 0);
				playTrack(prev, 0);
			} else if (p == Press::Hold) {
				goToSleep();
			}

			p = btnKnob.poll(0, BTN_WIFI_MS);
			if (p == Press::Short) togglePause();
			else if (p == Press::VeryLong) enterWifiMode();

			int steps = takeEncoderSteps() + takePotSteps(volume);
			if (steps) changeVolume(steps);

			if (playing && !paused && millis() - lastResumeSave > 60000) saveResume();
			break;
		}
		case Mode::Wifi: {
			server.handleClient();
			bool exitWifi = btnKnob.poll(0, BTN_WIFI_MS) == Press::VeryLong;
			if (btnPlay.poll(0, VOLUME_POT ? BTN_WIFI_MS : 0) == Press::VeryLong && VOLUME_POT) exitWifi = true;
			if (exitWifi || millis() - wifiLastRequest > WIFI_TIMEOUT_MS) leaveWifiMode();
			btnPause.poll(0, 0);
			takeEncoderSteps();
			break;
		}
		case Mode::UsbDrive:
			takeEncoderSteps();
			break;
	}

	if (volumeDirty && millis() - volumeChangedAt > 3000) saveVolume();
	checkPower();
	updateLed();
	audio.loop();
	vTaskDelay(1);
}

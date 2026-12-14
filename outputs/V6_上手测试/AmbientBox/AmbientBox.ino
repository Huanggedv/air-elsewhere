#include <Arduino.h>
#include <esp32-hal-rmt.h>
#include <math.h>
#include "BerkeleyApi.h"
#include "ShowRecording.h"

constexpr uint8_t LED_PIN = 27;
constexpr uint8_t SERVO_PIN = 33;
constexpr uint8_t MATRIX_SIDE = 8;
constexpr uint8_t MATRIX_PIXELS = MATRIX_SIDE * MATRIX_SIDE;
constexpr uint8_t SERVO_PWM_BITS = 16;
constexpr uint16_t SERVO_PERIOD_US = 20000;
constexpr uint16_t SERVO_CENTER_US = 1500;
constexpr uint16_t SERVO_DEFAULT_SWEEP_US = 100;
// 1300–1700 us was tested with the horn clear of the mirror shaft.
constexpr uint16_t SERVO_MAX_SWEEP_US = 200;
// Keep the conventional 1000–2000 us range for unloaded, one-cycle tests.
constexpr uint16_t SERVO_MAX_BENCH_SWEEP_US = 500;
constexpr uint32_t SERVO_DEFAULT_SWEEP_MS = 6000;
constexpr uint32_t LIGHT_UPDATE_MS = 40;
constexpr uint32_t WAVE_PERIOD_MS = 5000;
constexpr uint32_t WAVE_TEST_MS = 20000;
constexpr float LIVE_BLUE_PM25 = 12.0f;
constexpr float LIVE_ORANGE_PM25 = 20.0f;
constexpr float TAU = 6.283185307f;

enum class LightMode { Off, FirstPixel, Breath, Clouds, WaveColumns, WaveBands, Berkeley };
enum class BerkeleyMode { Off, Live, Demo, Show };
LightMode lightMode = LightMode::Off;
uint8_t activePixels = MATRIX_PIXELS;
bool ledReady = false;
bool servoReady = false;
bool servoMoving = false;
bool servoSingleCycle = false;
uint16_t servoSweepUs = SERVO_DEFAULT_SWEEP_US;
uint32_t servoSweepMs = SERVO_DEFAULT_SWEEP_MS;
uint32_t lightStart = 0;
uint32_t lastLightUpdate = 0;
uint32_t servoStart = 0;
uint32_t lastServoUpdate = 0;
float cloudLevel = 50.0f;
float cloudTarget = 50.0f;
rmt_data_t pixels[MATRIX_PIXELS * 24];
char input[112];
size_t inputLength = 0;
bool inputOverflow = false;
BerkeleyMode berkeleyMode = BerkeleyMode::Off;
BerkeleyData refreshedData{};
BerkeleyData demoData{};
bool hasLiveData = false;
bool apiMotion = false;
uint32_t demoStart = 0;
uint32_t demoDuration = 60000;
uint32_t lastApiMotion = 0;
uint8_t demoLastHour = 255;
float apiPhase = 0;
float apiPm25 = 10;
float apiWind = 5;
float demoPmLow = 10;
float demoPmHigh = 25;
constexpr uint8_t SHOW_MAX_HOURS = 169;  // Seven days can include a 25-hour local day.
constexpr uint32_t SHOW_HOUR = 3600;
constexpr uint32_t SHOW_BOOT_DELAY_MS = 3000;
constexpr uint32_t SHOW_PRESET_SECONDS = 240;
constexpr float SHOW_MOTION_SPEED_SCALE = 1.50f;
// Limit the speed at the wider travel to the one-cycle sweep used on the assembled exhibit.
constexpr float SHOW_MIN_SWEEP_MS =
    SERVO_DEFAULT_SWEEP_MS * SERVO_MAX_SWEEP_US / SERVO_DEFAULT_SWEEP_US;
bool bootShowPending = true;
uint32_t bootShowAt = 0;
BerkeleySample showSamples[SHOW_MAX_HOURS];
BerkeleySample pendingShow[SHOW_MAX_HOURS];
uint32_t pendingStart = 0;
uint8_t pendingCount = 0;
uint8_t pendingWritten = 0;
uint8_t showCount = 0;
uint8_t showPace = 0;
uint32_t showRound = 0;
float showWindLow = 0;
float showWindSpan = 5;

void stopBerkeley();

void encodeByte(uint8_t byte, size_t &symbol) {
  for (int bit = 7; bit >= 0; --bit) {
    const bool one = byte & (1 << bit);
    // 10 MHz RMT clock. Each symbol is 1.3 us.
    pixels[symbol++] = {uint16_t(one ? 8 : 4), 1, uint16_t(one ? 5 : 9), 0};
  }
}

bool sendFrame(size_t symbol) {
  const bool sent = rmtWrite(LED_PIN, pixels, symbol, 30);
  delayMicroseconds(350);
  return sent;
}

bool sendLight(uint8_t red, uint8_t green, uint8_t blue, uint8_t count) {
  size_t symbol = 0;
  // Send a full black tail so switching from 64 to 8 clears the remaining LEDs.
  for (uint8_t pixel = 0; pixel < MATRIX_PIXELS; ++pixel) {
    const bool lit = pixel < count;
    encodeByte(lit ? green : 0, symbol);
    encodeByte(lit ? red : 0, symbol);
    encodeByte(lit ? blue : 0, symbol);
  }
  return sendFrame(symbol);
}

bool sendWave(uint32_t elapsed, bool followBands, uint8_t redPercent, uint8_t greenPercent, uint8_t bluePercent) {
  uint8_t brightness[MATRIX_SIDE];
  const float time = float(elapsed % WAVE_PERIOD_MS) / WAVE_PERIOD_MS;
  for (uint8_t band = 0; band < MATRIX_SIDE; ++band) {
    const float position = float(band) / (MATRIX_SIDE - 1);
    const float wave = 0.5f + 0.5f * cosf(TAU * (1.12f * position + time - 0.06f));
    brightness[band] = lroundf(8.0f + 32.0f * wave);
  }

  size_t symbol = 0;
  for (uint8_t pixel = 0; pixel < MATRIX_PIXELS; ++pixel) {
    const uint8_t row = pixel / MATRIX_SIDE;
    const uint8_t offset = pixel % MATRIX_SIDE;
    // Common 8×8 panels reverse the wiring direction on every second row.
    const uint8_t column = row % 2 ? MATRIX_SIDE - 1 - offset : offset;
    const uint8_t level = brightness[followBands ? row : column];
    // Scale a single color across the board. The panel expects GRB wire order.
    encodeByte((level * greenPercent + 50) / 100, symbol);
    encodeByte((level * redPercent + 50) / 100, symbol);
    encodeByte((level * bluePercent + 50) / 100, symbol);
  }
  return sendFrame(symbol);
}

bool setLightMode(LightMode mode) {
  if (!ledReady) {
    ledReady = rmtInit(LED_PIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 10000000);
    if (!ledReady) {
      Serial.println("ERR LED RMT initialization");
      return false;
    }
  }
  lightMode = mode;
  lightStart = millis();
  lastLightUpdate = lightStart - LIGHT_UPDATE_MS;
  return true;
}

void updateLights(uint32_t now) {
  if (lightMode == LightMode::Off || now - lastLightUpdate < LIGHT_UPDATE_MS) {
    return;
  }
  lastLightUpdate = now;
  const uint32_t elapsed = now - lightStart;
  bool sent = false;
  if (lightMode == LightMode::FirstPixel) {
    const uint32_t color = (elapsed / 1000) % 3;
    sent = sendLight(color == 0 ? 24 : 0, color == 1 ? 24 : 0, color == 2 ? 24 : 0, 1);
  } else if (lightMode == LightMode::Breath) {
    const float wave = 0.5f - 0.5f * cosf(TAU * (elapsed % 5000) / 5000.0f);
    const uint8_t white = lroundf(3.0f + 25.0f * wave);
    sent = sendLight(white, white, white, activePixels);
  } else if (lightMode == LightMode::WaveColumns || lightMode == LightMode::WaveBands) {
    if (elapsed < WAVE_TEST_MS) {
      sent = sendWave(elapsed, lightMode == LightMode::WaveBands, 100, 30, 9);
    } else {
      lightMode = LightMode::Off;
      sent = sendLight(0, 0, 0, 0);
      if (sent) {
        Serial.println("OK wave complete | LED off");
      }
    }
  } else if (lightMode == LightMode::Berkeley) {
    const bool replay = berkeleyMode == BerkeleyMode::Demo || berkeleyMode == BerkeleyMode::Show;
    const float blue = replay ? demoPmLow : LIVE_BLUE_PM25;
    const float orange = replay ? demoPmHigh : LIVE_ORANGE_PM25;
    float tint = constrain((apiPm25 - blue) / (orange - blue), 0.0f, 1.0f);
    tint = tint * tint * (3.0f - 2.0f * tint);
    // Steel blue at the lower value and red-orange at the higher value.
    sent = sendWave(elapsed, false, lroundf(25 + 75 * tint), lroundf(48 - 24 * tint), lroundf(96 - 87 * tint));
  } else {
    // 100% cloud cover produces dim light. A new reading fades in gently.
    cloudLevel += (cloudTarget - cloudLevel) * 0.01f;
    const uint8_t white = lroundf(28.0f - 24.0f * cloudLevel / 100.0f);
    sent = sendLight(white, white, white, activePixels);
  }
  if (!sent) {
    stopBerkeley();
    lightMode = LightMode::Off;
    Serial.println("ERR LED transfer. Power down the LED branch and check wiring.");
  }
}

bool writeServo(uint16_t pulseUs) {
  if (!servoReady) {
    servoReady = ledcAttach(SERVO_PIN, 50, SERVO_PWM_BITS);
    if (!servoReady) {
      Serial.println("ERR servo PWM initialization");
      return false;
    }
  }
  const uint32_t duty = (uint32_t(pulseUs) * (1u << SERVO_PWM_BITS) + SERVO_PERIOD_US / 2)
                       / SERVO_PERIOD_US;
  return ledcWrite(SERVO_PIN, duty);
}

void stopServo() {
  servoMoving = false;
  servoSingleCycle = false;
  if (servoReady) {
    ledcDetach(SERVO_PIN);
    servoReady = false;
  }
  pinMode(SERVO_PIN, OUTPUT);
  digitalWrite(SERVO_PIN, LOW);
}

void updateServo(uint32_t now) {
  if (!servoMoving || now - lastServoUpdate < 20) {
    return;
  }
  lastServoUpdate = now;
  const uint32_t travelTime = now - servoStart;
  if (servoSingleCycle && travelTime >= servoSweepMs) {
    stopServo();
    Serial.println("OK servo bench complete | servo off");
    return;
  }
  const uint32_t elapsed = travelTime % servoSweepMs;
  const int pulse = SERVO_CENTER_US + lroundf(servoSweepUs * sinf(TAU * elapsed / servoSweepMs));
  if (!writeServo(pulse)) {
    stopServo();
    Serial.println("ERR servo PWM");
  }
}

void stopBerkeley() {
  if (berkeleyMode != BerkeleyMode::Off) {
    stopServo();
    apiMotion = false;
    berkeleyMode = BerkeleyMode::Off;
  }
}

void showBerkeleySample(const char *label, const BerkeleySample &sample) {
  Serial.printf("%s | ", label);
  printBerkeleyTime(sample.time);
  Serial.printf(" | PM2.5 %.1f ug/m3 | wind %.1f km/h\n", sample.pm25, sample.windKmh);
}

void setReplayPalette(const BerkeleySample *samples, uint8_t count) {
  demoPmLow = samples[0].pm25;
  demoPmHigh = demoPmLow;
  for (uint8_t index = 1; index < count; ++index) {
    demoPmLow = min(demoPmLow, samples[index].pm25);
    demoPmHigh = max(demoPmHigh, samples[index].pm25);
  }
  if (demoPmHigh - demoPmLow < 8.0f) {
    demoPmLow = max(0.0f, (demoPmLow + demoPmHigh) * 0.5f - 4.0f);
    demoPmHigh = demoPmLow + 8.0f;
  }
}

float berkeleyServoPeriod() {
  if (berkeleyMode != BerkeleyMode::Show) {
    return 16000.0f - 8000.0f * constrain((apiWind - 5.0f) / 20.0f, 0.0f, 1.0f);
  }
  const float speed = constrain((apiWind - showWindLow) / showWindSpan, 0.0f, 1.0f);
  const float slow[] = {28000, 22000, 34000};
  const float fast[] = {14000, 8000, 6500};
  const float period = slow[showPace] + (fast[showPace] - slow[showPace]) * speed;
  return max(period / SHOW_MOTION_SPEED_SCALE, SHOW_MIN_SWEEP_MS);
}

void printShowState() {
  if (berkeleyMode != BerkeleyMode::Show) {
    Serial.println("SHOW STATE OFF");
    return;
  }
  const uint32_t elapsed = millis() - demoStart;
  Serial.printf("SHOW STATE RUN %lu %u %u %u %lu %lu\n", (unsigned long)(demoDuration / 1000),
                apiMotion ? 1 : 0, showPace, showCount, (unsigned long)(elapsed % demoDuration),
                (unsigned long)(showRound + elapsed / demoDuration));
}

void updateBerkeley(uint32_t now) {
  const bool fresh = readBerkeleyApi(refreshedData);
  hasLiveData = hasLiveData || fresh;
  if (berkeleyMode == BerkeleyMode::Off) return;

  if (berkeleyMode == BerkeleyMode::Live) {
    if (!hasLiveData) return;
    const auto &sample = refreshedData.current;
    if (lightMode != LightMode::Berkeley) {
      apiPm25 = sample.pm25;
      apiWind = sample.windKmh;
      if (!setLightMode(LightMode::Berkeley)) {
        stopBerkeley();
        return;
      }
      showBerkeleySample("LIVE", sample);
    } else if (fresh) {
      showBerkeleySample("LIVE", sample);
    }
    apiPm25 += (sample.pm25 - apiPm25) * 0.003f;
    apiWind += (sample.windKmh - apiWind) * 0.003f;
  } else {
    const bool repeating = berkeleyMode == BerkeleyMode::Show;
    uint32_t elapsed = now - demoStart;
    if (elapsed >= demoDuration) {
      if (!repeating) {
        stopBerkeley();
        lightMode = LightMode::Off;
        Serial.println(sendLight(0, 0, 0, 0) ? "OK Berkeley demo complete | LED and servo off" :
                       "ERR Berkeley demo complete | LED clear failed; switch off LED power");
        return;
      }
      showRound += elapsed / demoDuration;
      demoStart += (elapsed / demoDuration) * demoDuration;
      elapsed %= demoDuration;
      demoLastHour = 255;
    }
    const uint8_t count = repeating ? showCount : BERKELEY_HOURS;
    const BerkeleySample *samples = repeating ? showSamples : demoData.hours;
    const uint32_t scaled = elapsed * count;
    const uint8_t hour = scaled / demoDuration;
    const auto &before = samples[hour];
    const auto &after = samples[repeating ? (hour + 1) % count : min(int(hour) + 1, count - 1)];
    const float part = float(scaled % demoDuration) / demoDuration;
    apiPm25 = before.pm25 + (after.pm25 - before.pm25) * part;
    apiWind = before.windKmh + (after.windKmh - before.windKmh) * part;
    if (hour != demoLastHour) {
      demoLastHour = hour;
      if (repeating) {
        Serial.printf("SHOW STEP %lu %u %u %lu %.1f %.1f\n", (unsigned long)showRound, hour + 1, count,
                      (unsigned long)before.time, before.pm25, before.windKmh);
      } else {
        showBerkeleySample("REPLAY", before);
      }
    }
  }

  if (apiMotion && now - lastApiMotion >= 20) {
    const float period = berkeleyServoPeriod();
    apiPhase = fmodf(apiPhase + TAU * min(now - lastApiMotion, uint32_t(60)) / period, TAU);
    lastApiMotion = now;
    const uint16_t sweep = berkeleyMode == BerkeleyMode::Show ? SERVO_MAX_SWEEP_US : SERVO_DEFAULT_SWEEP_US;
    if (!writeServo(SERVO_CENTER_US + lroundf(sweep * sinf(apiPhase)))) {
      apiMotion = false;
      stopServo();
      Serial.println("ERR Berkeley servo output");
    }
  }
}

void handleBerkeleyCommand(const char *command) {
  if (!strcmp(command, "api status")) {
    Serial.printf("API mode %s | motion %s | ", berkeleyMode == BerkeleyMode::Show ? "show" :
                  berkeleyMode == BerkeleyMode::Demo ? "demo" : berkeleyMode == BerkeleyMode::Live ? "live" : "off",
                  apiMotion ? "on" : "off");
    if (hasLiveData) showBerkeleySample("last API data", refreshedData.current);
    else Serial.println("waiting for first HTTPS update");
  } else if (!strcmp(command, "api live")) {
    stopBerkeley();
    stopServo();
    if (setLightMode(LightMode::Off)) sendLight(0, 0, 0, 0);
    berkeleyMode = BerkeleyMode::Live;
    Serial.println("OK Berkeley live | motion off");
    Serial.printf("PM2.5 palette | blue at or below %.0f | red-orange at or above %.0f ug/m3\n",
                  LIVE_BLUE_PM25, LIVE_ORANGE_PM25);
  } else if (!strcmp(command, "api motion on")) {
    if (berkeleyMode == BerkeleyMode::Off) {
      Serial.println("ERR select api demo or api live first");
      return;
    }
    stopServo();
    apiPhase = 0;
    lastApiMotion = millis();
    apiMotion = true;
    Serial.println("OK Berkeley motion on | sweep 1400-1600 us");
  } else if (!strcmp(command, "api demo") || !strncmp(command, "api demo ", 9)) {
    int seconds = 60;
    char extra;
    if (command[8] == ' ' && (sscanf(command + 9, "%3d%c", &seconds, &extra) != 1 || seconds < 30 || seconds > 180)) {
      Serial.println("ERR demo duration must be 30-180 seconds");
      return;
    }
    stopBerkeley();
    stopServo();
    demoData = hasLiveData ? refreshedData : berkeleyDemoRecording();
    setReplayPalette(demoData.hours, BERKELEY_HOURS);
    if (!setLightMode(LightMode::Berkeley)) return;
    demoLastHour = 255;
    demoStart = millis();
    demoDuration = 1000 * seconds;
    berkeleyMode = BerkeleyMode::Demo;
    Serial.printf("OK Berkeley replay | %s | %d seconds | motion off\n",
                  hasLiveData ? "recent API data" : "saved Nov 27-28 recording", seconds);
    Serial.printf("Replay palette | blue at %.1f | red-orange at %.1f ug/m3\n", demoPmLow, demoPmHigh);
  } else {
    Serial.println("ERR unknown API command. Type help.");
  }
}

bool startShow(unsigned seconds, bool motion, uint8_t pace, const BerkeleySample *samples, uint8_t count) {
  const bool keepMotion = berkeleyMode == BerkeleyMode::Show && apiMotion && motion;
  if (!keepMotion) stopServo();
  if (!setLightMode(LightMode::Berkeley)) return false;
  memcpy(showSamples, samples, count * sizeof(BerkeleySample));
  showCount = count;
  setReplayPalette(showSamples, showCount);
  showWindLow = showSamples[0].windKmh;
  float windHigh = showWindLow;
  for (uint8_t i = 1; i < showCount; ++i) {
    showWindLow = min(showWindLow, showSamples[i].windKmh);
    windHigh = max(windHigh, showSamples[i].windKmh);
  }
  showWindSpan = max(5.0f, windHigh - showWindLow);
  demoStart = millis();
  demoDuration = uint32_t(seconds) * 1000;
  demoLastHour = 255;
  showRound = 1;
  showPace = pace;
  apiMotion = motion;
  if (!keepMotion) apiPhase = 0;
  lastApiMotion = demoStart;
  berkeleyMode = BerkeleyMode::Show;
  return true;
}

void handleShowCommand(const char *command) {
  char extra;
  if (!strcmp(command, "show hello")) {
    Serial.println("OK show v1");
  } else if (!strcmp(command, "show state")) {
    printShowState();
  } else if (!strncmp(command, "show begin ", 11)) {
    unsigned long start;
    unsigned count;
    if (sscanf(command + 11, "%lu %u%c", &start, &count, &extra) != 2 ||
        start < 1704067200UL || start > 4101836400UL || start % SHOW_HOUR ||
        count < 2 || count > SHOW_MAX_HOURS) {
      pendingCount = 0;
      Serial.println("ERR show begin");
      return;
    }
    pendingStart = start;
    pendingCount = count;
    pendingWritten = 0;
    Serial.println("OK show begin");
  } else if (!strncmp(command, "show row ", 9)) {
    float pm25, wind;
    if (sscanf(command + 9, "%f %f%c", &pm25, &wind, &extra) != 2 ||
        !isfinite(pm25) || !isfinite(wind) || pm25 < 0 || pm25 > 2000 || wind < 0 || wind > 2000 ||
        pendingWritten >= pendingCount) {
      pendingCount = 0;
      Serial.println("ERR show row");
      return;
    }
    pendingShow[pendingWritten] = {pendingStart + pendingWritten * SHOW_HOUR, pm25, wind};
    ++pendingWritten;
    Serial.println("OK show row");
  } else if (!strncmp(command, "show start ", 11)) {
    unsigned seconds, motion, pace;
    char source[8];
    if (sscanf(command + 11, "%u %u %u %7s%c", &seconds, &motion, &pace, source, &extra) != 4 ||
        seconds < 30 || seconds > 3600 || motion > 1 || pace > 2) {
      Serial.println("ERR show start settings");
      return;
    }
    const bool saved = !strcmp(source, "saved");
    if (!saved && (strcmp(source, "loaded") || !pendingCount || pendingWritten != pendingCount)) {
      Serial.println("ERR incomplete show data");
      return;
    }
    if (!startShow(seconds, motion, pace, saved ? berkeleyDemoRecording().hours : pendingShow,
                   saved ? BERKELEY_HOURS : pendingCount)) return;
    if (!saved) pendingCount = 0;
    Serial.println("OK show start");
    printShowState();
  } else if (!strncmp(command, "show tempo ", 11)) {
    unsigned seconds, motion, pace;
    if (sscanf(command + 11, "%u %u %u%c", &seconds, &motion, &pace, &extra) != 3 ||
        seconds < 30 || seconds > 3600 || motion > 1 || pace > 2 || berkeleyMode != BerkeleyMode::Show) {
      Serial.println("ERR show tempo settings");
      return;
    }
    const uint32_t now = millis();
    const uint32_t elapsed = now - demoStart;
    const uint32_t newDuration = uint32_t(seconds) * 1000;
    showRound += elapsed / demoDuration;
    demoStart = now - uint64_t(elapsed % demoDuration) * newDuration / demoDuration;
    demoDuration = newDuration;
    showPace = pace;
    if (apiMotion && !motion) stopServo();
    if (!apiMotion && motion) {
      apiPhase = 0;
      lastApiMotion = now;
    }
    apiMotion = motion;
    Serial.println("OK show tempo");
    printShowState();
  } else {
    Serial.println("ERR show command");
  }
}

void printHelp() {
  Serial.println("status | pixel | pixels 8 | pixels 64 | light | dark");
  Serial.println("wave | wave bands | 64 copper-colored pixels | stops after 20 s");
  Serial.println("servo center | servo sweep [100..200 us] | servo off | cloud 0..100 | stop");
  Serial.println("servo bench 100..500 | unloaded only | stops after one cycle");
  Serial.println("wifi <name>|<password> | api status | api live | api demo [30-180] | api motion on");
  Serial.println("show hello | show state | exhibit controller v1");
}

void handleCommand(const char *command) {
  constexpr char sweepPrefix[] = "servo sweep ";
  constexpr char benchPrefix[] = "servo bench ";
  const bool sizedSweep = !strncmp(command, sweepPrefix, sizeof(sweepPrefix) - 1);
  const bool benchSweep = !strncmp(command, benchPrefix, sizeof(benchPrefix) - 1);
  if (strcmp(command, "help") && strcmp(command, "status") && strcmp(command, "api status") &&
      strcmp(command, "show hello") && strcmp(command, "show state")) {
    bootShowPending = false;
  }
  if (!strcmp(command, "help")) {
    printHelp();
  } else if (!strncmp(command, "wifi ", 5)) {
    Serial.println(saveBerkeleyWifi(command + 5) ? "OK Wi-Fi saved" : "ERR expected wifi <name>|<password>");
  } else if (!strncmp(command, "api ", 4)) {
    handleBerkeleyCommand(command);
  } else if (!strncmp(command, "show ", 5)) {
    handleShowCommand(command);
  } else if (!strcmp(command, "status")) {
    Serial.printf("READY V6 | pixels=%u | LED=%s | servo=%s\n", activePixels,
                  lightMode == LightMode::Off ? "off" : "active",
                  servoMoving ? "sweep" : servoReady ? "center" : "off");
  } else if (!strcmp(command, "pixels 8") || !strcmp(command, "pixels 64")) {
    activePixels = command[7] == '8' ? 8 : MATRIX_PIXELS;
    Serial.printf("OK pixels %u\n", activePixels);
  } else if (!strcmp(command, "pixel") || !strcmp(command, "light")) {
    stopBerkeley();
    if (setLightMode(command[0] == 'p' ? LightMode::FirstPixel : LightMode::Breath)) {
      Serial.printf("OK %s\n", command);
    }
  } else if (!strcmp(command, "wave") || !strcmp(command, "wave bands")) {
    stopBerkeley();
    stopServo();
    const LightMode mode = !strcmp(command, "wave") ? LightMode::WaveColumns : LightMode::WaveBands;
    if (setLightMode(mode)) {
      Serial.printf("OK %s | 64 pixels | auto off in 20 s\n", command);
    }
  } else if (!strcmp(command, "dark") || !strcmp(command, "stop")) {
    stopBerkeley();
    if (!strcmp(command, "stop")) {
      stopServo();
    }
    if (setLightMode(LightMode::Off)) {
      if (sendLight(0, 0, 0, 0)) {
        Serial.printf("OK %s\n", command);
      } else {
        Serial.println("ERR LED transfer. Power down the LED branch.");
      }
    }
  } else if (!strcmp(command, "servo off")) {
    apiMotion = false;
    stopServo();
    Serial.println("OK servo off");
  } else if (sizedSweep || benchSweep ||
             !strcmp(command, "servo center") || !strcmp(command, "servo sweep")) {
    int amplitude = SERVO_DEFAULT_SWEEP_US;
    if (sizedSweep || benchSweep) {
      char extra;
      const char *value = command + (benchSweep ? sizeof(benchPrefix) : sizeof(sweepPrefix)) - 1;
      const int maximum = benchSweep ? SERVO_MAX_BENCH_SWEEP_US : SERVO_MAX_SWEEP_US;
      if (sscanf(value, "%3d%c", &amplitude, &extra) != 1 ||
          amplitude < SERVO_DEFAULT_SWEEP_US || amplitude > maximum) {
        Serial.printf("ERR servo amplitude must be %u..%d us\n", SERVO_DEFAULT_SWEEP_US, maximum);
        return;
      }
    }
    apiMotion = false;
    servoMoving = false;
    if (writeServo(SERVO_CENTER_US)) {
      servoSweepUs = amplitude;
      // Scale the cycle with travel so wider sweeps have the same peak speed.
      servoSweepMs = SERVO_DEFAULT_SWEEP_MS * servoSweepUs / SERVO_DEFAULT_SWEEP_US;
      servoSingleCycle = benchSweep;
      servoMoving = strcmp(command, "servo center") != 0;
      servoStart = millis();
      lastServoUpdate = servoStart;
      Serial.printf("OK %s\n", command);
    } else {
      stopServo();
      Serial.println("ERR servo command");
    }
  } else {
    int value;
    char unexpected;
    if (!strncmp(command, "cloud ", 6) &&
        sscanf(command + 6, "%3d%c", &value, &unexpected) == 1 &&
        value >= 0 && value <= 100) {
      stopBerkeley();
      cloudTarget = value;
      if (setLightMode(LightMode::Clouds)) {
        Serial.printf("OK cloud %d\n", value);
      }
    } else {
      Serial.println("ERR unknown command. Type help.");
    }
  }
}

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  stopServo();
  Serial.begin(115200);
  beginBerkeleyApi();
  bootShowAt = millis() + SHOW_BOOT_DELAY_MS;
  Serial.println("READY V6 | standalone playback starts in 3 seconds");
  printHelp();
}

void loop() {
  while (Serial.available()) {
    const char next = Serial.read();
    if (next == '\r' || next == '\n') {
      if (inputOverflow) {
        Serial.println("ERR command too long");
      } else if (inputLength) {
        input[inputLength] = '\0';
        handleCommand(input);
      }
      inputLength = 0;
      inputOverflow = false;
    } else if (inputLength < sizeof(input) - 1) {
      input[inputLength++] = next;
    } else {
      inputOverflow = true;
    }
  }
  if (bootShowPending && int32_t(millis() - bootShowAt) >= 0) {
    bootShowPending = false;
    if (startShow(SHOW_PRESET_SECONDS, true, 1, SHOW_RECORDING, SHOW_RECORDING_HOURS)) {
      Serial.println("OK standalone show");
      printShowState();
    }
  }
  updateBerkeley(millis());
  const uint32_t now = millis();
  updateServo(now);
  updateLights(now);
  delay(1);
}

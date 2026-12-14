#include "BerkeleyApi.h"

#include <HTTPClient.h>
#include <NetworkClientSecure.h>
#include <Preferences.h>
#include <WiFi.h>
#include <cJSON.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <math.h>
#include <memory>
#include <time.h>

namespace {
constexpr char AIR_URL[] = "https://air-quality-api.open-meteo.com/v1/air-quality?latitude=37.8716&longitude=-122.2727&current=pm2_5&hourly=pm2_5&timeformat=unixtime&past_hours=25&forecast_hours=1";
constexpr char WIND_URL[] = "https://api.open-meteo.com/v1/forecast?latitude=37.8716&longitude=-122.2727&current=wind_speed_10m&hourly=wind_speed_10m&wind_speed_unit=kmh&timeformat=unixtime&past_hours=25&forecast_hours=1";
constexpr uint32_t HOUR_SECONDS = 3600;
constexpr uint32_t MIN_EPOCH = 1704067200;
constexpr char BERKELEY_TZ[] = "PST8PDT,M3.2.0,M11.1.0";

struct WifiCredentials {
  char name[33];
  char password[65];
};

QueueHandle_t wifiQueue = nullptr;
QueueHandle_t dataQueue = nullptr;
using Json = std::unique_ptr<cJSON, decltype(&cJSON_Delete)>;

Json request(const char *url) {
  NetworkClientSecure tls;
  tls.useBuiltinCACertBundle();
  tls.setHandshakeTimeout(6);
  HTTPClient http;
  http.setConnectTimeout(5000);
  http.setTimeout(5000);
  Serial.printf("GET %s\n", url);
  if (!http.begin(tls, url)) {
    Serial.println("ERR Open-Meteo connection setup");
    return Json(nullptr, cJSON_Delete);
  }
  const int status = http.GET();
  Serial.printf("Open-Meteo HTTP %d\n", status);
  const int size = http.getSize();
  if (status != HTTP_CODE_OK || size > 8192) {
    return Json(nullptr, cJSON_Delete);
  }
  const String body = http.getString();
  return Json(body.length() <= 8192 ? cJSON_Parse(body.c_str()) : nullptr, cJSON_Delete);
}

uint32_t readTime(const cJSON *item) {
  if (!cJSON_IsNumber(item) || item->valuedouble < MIN_EPOCH || item->valuedouble >= 4102444800.0) {
    return 0;
  }
  return uint32_t(item->valuedouble);
}

bool readValue(const cJSON *item, float &value) {
  if (!cJSON_IsNumber(item) || !isfinite(item->valuedouble) || item->valuedouble < 0 || item->valuedouble > 2000) {
    return false;
  }
  value = float(item->valuedouble);
  return true;
}

const cJSON *field(const cJSON *object, const char *key) {
  return cJSON_GetObjectItemCaseSensitive(object, key);
}

bool readHourly(const cJSON *root, const char *key, uint32_t firstTime, BerkeleyData &data, bool air) {
  const cJSON *hourly = field(root, "hourly");
  const cJSON *times = field(hourly, "time");
  const cJSON *values = field(hourly, key);
  if (!cJSON_IsArray(times) || !cJSON_IsArray(values) || cJSON_GetArraySize(times) != cJSON_GetArraySize(values)) {
    return false;
  }

  uint8_t count = 0;
  const cJSON *value = values->child;
  for (const cJSON *stamp = times->child; stamp && count < BERKELEY_HOURS; stamp = stamp->next, value = value->next) {
    const uint32_t timestamp = readTime(stamp);
    if (timestamp < firstTime) {
      continue;
    }
    if (timestamp != firstTime + count * HOUR_SECONDS) {
      return false;
    }
    auto &sample = data.hours[count++];
    sample.time = timestamp;
    if (!readValue(value, air ? sample.pm25 : sample.windKmh)) {
      return false;
    }
  }
  return count == BERKELEY_HOURS;
}

bool fetchBerkeley(BerkeleyData &data) {
  const Json air = request(AIR_URL);
  if (!air) return false;
  const Json wind = request(WIND_URL);
  if (!wind) return false;

  const cJSON *airCurrent = field(air.get(), "current");
  const cJSON *windCurrent = field(wind.get(), "current");
  const uint32_t airTime = readTime(field(airCurrent, "time"));
  const uint32_t windTime = readTime(field(windCurrent, "time"));
  if (!airTime || !windTime || !readValue(field(airCurrent, "pm2_5"), data.current.pm25) ||
      !readValue(field(windCurrent, "wind_speed_10m"), data.current.windKmh)) {
    return false;
  }
  data.current.time = min(airTime, windTime);
  const uint32_t latest = data.current.time - data.current.time % HOUR_SECONDS;
  const uint32_t oldest = latest - (BERKELEY_HOURS - 1) * HOUR_SECONDS;
  return readHourly(air.get(), "pm2_5", oldest, data, true) &&
         readHourly(wind.get(), "wind_speed_10m", oldest, data, false);
}

void apiWorker(void *) {
  WifiCredentials credentials{};
  bool synced = false;
  uint32_t nextFetchAt = 0;
  uint32_t nextConnectAt = 0;
  while (true) {
    if (xQueueReceive(wifiQueue, &credentials, 0) == pdTRUE) {
      WiFi.disconnect();
      WiFi.mode(WIFI_STA);
      WiFi.persistent(false);
      WiFi.setAutoReconnect(true);
      Serial.println("Wi-Fi connecting");
      WiFi.begin(credentials.name, credentials.password);
      nextConnectAt = millis() + 30000;
      nextFetchAt = 0;
    }
    if (credentials.name[0] && WiFi.status() != WL_CONNECTED &&
        int32_t(millis() - nextConnectAt) >= 0) {
      WiFi.reconnect();
      nextConnectAt = millis() + 30000;
    }
    if (WiFi.status() == WL_CONNECTED) {
      if (!synced) {
        configTzTime(BERKELEY_TZ, "time.google.com", "pool.ntp.org");
        synced = true;
        Serial.println("Wi-Fi connected | waiting for clock and HTTPS");
      }
      if (time(nullptr) >= MIN_EPOCH && (!nextFetchAt || int32_t(millis() - nextFetchAt) >= 0)) {
        BerkeleyData update{};
        if (fetchBerkeley(update)) {
          xQueueOverwrite(dataQueue, &update);
          Serial.printf("OK Berkeley | %u matched hours | PM2.5 %.1f ug/m3 | wind %.1f km/h\n",
                        BERKELEY_HOURS, update.current.pm25, update.current.windKmh);
          nextFetchAt = millis() + 600000;
        } else {
          Serial.println("ERR Open-Meteo update | keeping the last verified values");
          nextFetchAt = millis() + 30000;
        }
      }
    }
    vTaskDelay(pdMS_TO_TICKS(250));
  }
}
}  // namespace

void beginBerkeleyApi() {
  setenv("TZ", BERKELEY_TZ, 1);
  tzset();
  wifiQueue = xQueueCreate(1, sizeof(WifiCredentials));
  dataQueue = xQueueCreate(1, sizeof(BerkeleyData));
  if (!wifiQueue || !dataQueue || xTaskCreate(apiWorker, "BerkeleyApi", 10240, nullptr, 1, nullptr) != pdPASS) {
    if (wifiQueue) vQueueDelete(wifiQueue);
    if (dataQueue) vQueueDelete(dataQueue);
    wifiQueue = nullptr;
    dataQueue = nullptr;
    Serial.println("ERR API worker initialization");
    return;
  }

  Preferences storage;
  WifiCredentials saved{};
  if (storage.begin("berkeley-api", true)) {
    if (storage.getBytesLength("wifi") == sizeof(saved) &&
        storage.getBytes("wifi", &saved, sizeof(saved)) == sizeof(saved)) {
      saved.name[sizeof(saved.name) - 1] = '\0';
      saved.password[sizeof(saved.password) - 1] = '\0';
      if (saved.name[0]) xQueueOverwrite(wifiQueue, &saved);
    }
  }
}

bool saveBerkeleyWifi(const char *text) {
  if (!wifiQueue) return false;
  const char *separator = strchr(text, '|');
  if (!separator) return false;
  const size_t nameLength = separator - text;
  const size_t passwordLength = strlen(separator + 1);
  WifiCredentials credentials{};
  if (nameLength == 0 || nameLength >= sizeof(credentials.name) || passwordLength < 8 ||
      passwordLength >= sizeof(credentials.password)) {
    return false;
  }
  memcpy(credentials.name, text, nameLength);
  memcpy(credentials.password, separator + 1, passwordLength);
  Preferences storage;
  if (!storage.begin("berkeley-api", false) ||
      storage.putBytes("wifi", &credentials, sizeof(credentials)) != sizeof(credentials)) {
    return false;
  }
  return xQueueOverwrite(wifiQueue, &credentials) == pdPASS;
}

bool readBerkeleyApi(BerkeleyData &data) {
  return dataQueue && xQueueReceive(dataQueue, &data, 0) == pdTRUE;
}

void printBerkeleyTime(uint32_t timestamp) {
  // POSIX timezone rules also keep the printed label correct across DST changes.
  const time_t instant = timestamp;
  tm cityTime{};
  localtime_r(&instant, &cityTime);
  char label[36];
  if (strftime(label, sizeof(label), "%Y-%m-%d %H:%M %Z", &cityTime)) {
    Serial.print(label);
  }
}

const BerkeleyData &berkeleyDemoRecording() {
  // Open-Meteo hourly responses retrieved November 28, 2026, Berkeley local time.
  // Air quality is modelled by Copernicus CAMS. This is labelled as a recording.
  static constexpr uint32_t start = 1795813200;  // Nov 27 13:00 PST
  static const BerkeleyData recording = {
      {
          {start + 0 * HOUR_SECONDS, 10.9f, 5.1f}, {start + 1 * HOUR_SECONDS, 10.6f, 9.9f},
          {start + 2 * HOUR_SECONDS, 10.7f, 8.4f}, {start + 3 * HOUR_SECONDS, 14.8f, 17.9f},
          {start + 4 * HOUR_SECONDS, 17.7f, 22.7f}, {start + 5 * HOUR_SECONDS, 20.8f, 18.9f},
          {start + 6 * HOUR_SECONDS, 22.5f, 16.0f}, {start + 7 * HOUR_SECONDS, 23.1f, 6.3f},
          {start + 8 * HOUR_SECONDS, 23.9f, 14.5f}, {start + 9 * HOUR_SECONDS, 24.2f, 13.4f},
          {start + 10 * HOUR_SECONDS, 23.1f, 11.5f}, {start + 11 * HOUR_SECONDS, 21.3f, 11.2f},
          {start + 12 * HOUR_SECONDS, 20.3f, 14.9f}, {start + 13 * HOUR_SECONDS, 18.7f, 14.4f},
          {start + 14 * HOUR_SECONDS, 17.3f, 9.4f}, {start + 15 * HOUR_SECONDS, 16.8f, 17.4f},
          {start + 16 * HOUR_SECONDS, 17.0f, 23.3f}, {start + 17 * HOUR_SECONDS, 17.5f, 21.6f},
          {start + 18 * HOUR_SECONDS, 18.7f, 14.9f}, {start + 19 * HOUR_SECONDS, 19.7f, 14.0f},
          {start + 20 * HOUR_SECONDS, 18.9f, 19.8f}, {start + 21 * HOUR_SECONDS, 17.8f, 9.9f},
          {start + 22 * HOUR_SECONDS, 16.9f, 13.3f}, {start + 23 * HOUR_SECONDS, 16.6f, 22.0f},
      },
      {start + 23 * HOUR_SECONDS, 16.6f, 22.0f},
  };
  return recording;
}

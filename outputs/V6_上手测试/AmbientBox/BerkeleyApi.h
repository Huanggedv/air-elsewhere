#pragma once

#include <Arduino.h>

constexpr uint8_t BERKELEY_HOURS = 24;

struct BerkeleySample {
  uint32_t time;
  float pm25;
  float windKmh;
};

struct BerkeleyData {
  BerkeleySample hours[BERKELEY_HOURS];
  BerkeleySample current;
};

void beginBerkeleyApi();
bool saveBerkeleyWifi(const char *credentials);
bool readBerkeleyApi(BerkeleyData &data);
const BerkeleyData &berkeleyDemoRecording();
void printBerkeleyTime(uint32_t timestamp);

// ESP32 heating-audit node. Reads all DS18B20 probes on one OneWire bus every 30 s
// and (on node B) a reed switch on the window. Publishes JSON over MQTT:
//   heat/temps  {"ts":"2026-12-08T01:02:03Z","node":"A","sensor_id":"28FF...","T_C":55.25}
//   heat/window {"ts":"...","node":"B","window_open":1}          (on every change)
// The laptop logger (firmware/logger.py) writes these into data/raw/ as CSV.
#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <time.h>
#include "secrets.h"

#ifndef NODE_ID
#define NODE_ID "A"
#endif
const int ONEWIRE_PIN = 4;     // DS18B20 data line, 4.7 kOhm pull-up to 3.3 V
const int REED_PIN = 27;       // reed switch to GND, internal pull-up (HIGH = magnet away = open)
const uint32_t PERIOD_MS = 30000;

OneWire ow(ONEWIRE_PIN);
DallasTemperature probes(&ow);
WiFiClient net;
PubSubClient mqtt(net);
int lastWindow = -1;
uint32_t lastRead = 0;

String isoNow() {
  time_t now; time(&now);
  struct tm t; gmtime_r(&now, &t);
  char b[25]; strftime(b, sizeof(b), "%Y-%m-%dT%H:%M:%SZ", &t);
  return String(b);
}

String addrToStr(const DeviceAddress a) {
  char b[17];
  for (int i = 0; i < 8; i++) sprintf(b + 2 * i, "%02X", a[i]);
  return String(b);
}

void ensureConnected() {
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(250);
  }
  if (WiFi.status() == WL_CONNECTED && !mqtt.connected()) {
    mqtt.connect((String("node-") + NODE_ID).c_str());
  }
}

void publish(const char* topic, const String& json) {
  Serial.println(json);                      // always visible on the serial monitor
  if (mqtt.connected()) mqtt.publish(topic, json.c_str());
}

void setup() {
  Serial.begin(115200);
  pinMode(REED_PIN, INPUT_PULLUP);
  probes.begin();
  probes.setResolution(12);                  // 0.0625 K
  WiFi.mode(WIFI_STA);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  ensureConnected();
  configTime(0, 0, "ntp.aliyun.com", "pool.ntp.org");   // UTC; aliyun NTP works in China
  for (int i = 0; i < 40 && time(nullptr) < 1700000000; i++) delay(250);
  Serial.printf("node %s, %d probes found\n", NODE_ID, probes.getDeviceCount());
}

void loop() {
  ensureConnected();
  mqtt.loop();

  int w = digitalRead(REED_PIN) == HIGH ? 1 : 0;
  if (String(NODE_ID) == "B" && w != lastWindow) {
    lastWindow = w;
    publish("heat/window", "{\"ts\":\"" + isoNow() + "\",\"node\":\"" NODE_ID "\",\"window_open\":" + String(w) + "}");
  }

  if (millis() - lastRead >= PERIOD_MS) {
    lastRead = millis();
    probes.requestTemperatures();
    int n = probes.getDeviceCount();
    for (int i = 0; i < n; i++) {
      DeviceAddress a;
      if (!probes.getAddress(a, i)) continue;
      float t = probes.getTempC(a);
      if (t == DEVICE_DISCONNECTED_C) continue;
      publish("heat/temps", "{\"ts\":\"" + isoNow() + "\",\"node\":\"" NODE_ID "\",\"sensor_id\":\"" +
              addrToStr(a) + "\",\"T_C\":" + String(t, 4) + "}");
    }
  }
  delay(200);
}

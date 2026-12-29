// Care room sensor node (Wokwi, ESP32): DHT22 + light sensor + PIR -> MQTT
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHTesp.h>
#include <math.h>

const int PIN_DHT = 15, PIN_LIGHT = 34, PIN_PIR = 27;
const unsigned long PERIOD_MS = 5000;
const char* BROKER = "broker.hivemq.com";   // public test broker, no password
const char* TOPIC = "aitu-i40/care-room/room-102/telemetry";

DHTesp dht;
WiFiClient net;
PubSubClient mqtt(net);
unsigned long lastSend = 0, lastTry = 0;
bool moved = false;

// Wokwi photoresistor module (gamma 0.7, 50 kOhm at 10 lux), 3.3 V supply
float readLux() {
  float v = analogRead(PIN_LIGHT) / 4095.0 * 3.3;
  if (v < 0.001) v = 0.001;
  if (v > 3.299) v = 3.299;
  float r = 10000.0 * v / (3.3 - v);
  return pow(50e3 * pow(10, 0.7) / r, 1 / 0.7);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PIR, INPUT);
  dht.setup(PIN_DHT, DHTesp::DHT22);
  WiFi.begin("Wokwi-GUEST", "", 6);
  mqtt.setServer(BROKER, 1883);
  Serial.println("Care room node started");
}

void loop() {
  if (WiFi.status() == WL_CONNECTED && !mqtt.connected() && millis() - lastTry > 2000) {
    lastTry = millis();
    String id = "care-room-" + String((uint32_t)esp_random(), HEX);
    if (mqtt.connect(id.c_str())) Serial.println("MQTT connected");
  }
  mqtt.loop();
  if (digitalRead(PIN_PIR)) moved = true;    // remember motion between messages
  if (millis() - lastSend >= PERIOD_MS) {
    lastSend = millis();
    TempAndHumidity d = dht.getTempAndHumidity();
    if (dht.getStatus() != DHTesp::ERROR_NONE) {
      Serial.println("DHT22 error");
      return;
    }
    char msg[128];
    snprintf(msg, sizeof(msg), "{\"temp_c\":%.1f,\"humidity\":%.1f,\"lux\":%.0f,\"motion\":%d}",
             d.temperature, d.humidity, readLux(), moved ? 1 : 0);
    bool ok = mqtt.connected() && mqtt.publish(TOPIC, msg);
    Serial.printf("%s %s\n", ok ? "sent" : "offline", msg);
    moved = false;
  }
  delay(10);
}

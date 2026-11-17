/*
 * UNO R4 Minima / WiFi + TMP36 on A0. CSV output at 115200 baud.
 * Demo firmware only: not compiled against an Arduino core or measured on a board here.
 * Confirm TMP36 package pinout, Vref and wiring before physical use.
 */
#include <Arduino.h>
#include <stdint.h>
const int SENSOR_PIN = A0;
const int ADC_BITS = 14;
const int ADC_MAX_CODE = (1 << ADC_BITS) - 1;
const float ADC_VREF_V = 5.0f; // Replace with calibrated reference/supply value.
const uint32_t SAMPLE_INTERVAL_MS = 1000;
uint32_t previous_ms = 0;
uint32_t last_sample_ms = 0;
double elapsed_s = 0.0;

void setup() {
  analogReadResolution(ADC_BITS);
  Serial.begin(115200);
  const uint32_t start = millis();
  while (!Serial && (uint32_t)(millis() - start) < 3000) { }
  previous_ms = millis();
  last_sample_ms = previous_ms;
  Serial.println("time_s,raw_adc,temp_c,status");
}

void loop() {
  const uint32_t now = millis();
  // Unsigned subtraction handles a millis() wrap while loop continues running.
  elapsed_s += (uint32_t)(now - previous_ms) / 1000.0;
  previous_ms = now;
  if ((uint32_t)(now - last_sample_ms) < SAMPLE_INTERVAL_MS) return;
  last_sample_ms = now;
  uint32_t sum = 0;
  for (int i = 0; i < 8; ++i) sum += analogRead(SENSOR_PIN);
  const int raw = (int)((sum + 4) / 8);
  const float volts = raw * ADC_VREF_V / ADC_MAX_CODE;
  const float temp_c = (volts - 0.500f) / 0.010f;
  const bool plausible = temp_c >= -40.0f && temp_c <= 125.0f;
  Serial.print(elapsed_s, 3);
  Serial.print(','); Serial.print(raw);
  Serial.print(','); Serial.print(temp_c, 3);
  Serial.print(','); Serial.println(plausible ? "OK" : "SENSOR_RANGE_ERROR");
}

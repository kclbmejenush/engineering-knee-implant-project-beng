#include <Wire.h>
#include <Adafruit_ADS1X15.h>

// ===== ADC OBJECT =====
Adafruit_ADS1115 ads;

// ===== GLOBAL CONSTANTS =====
const float VDD = 3.3;               // Supply voltage
const float ADC_GAIN = 0.256;        // ADS1115 full-scale for GAIN_SIXTEEN
const int ADC_RESOLUTION = 32768;    // 16-bit signed

// Sensor sensitivity from datasheet: 2 mV/V/N
const float SENSITIVITY = 0.002;     // V/V/N

// This becomes 0.0066 V/N at 3.3V supply
const float VOLTS_PER_NEWTON = VDD * SENSITIVITY;

// ===== OFFSET =====
float zeroVoltage = 0.0;

// ===== SETUP =====
void setup() {
  Serial.begin(115200);
  Wire.begin();

  if (!ads.begin()) {
    Serial.println("ADC not found!");
    while (1);
  }

  ads.setGain(GAIN_SIXTEEN);   // ±0.256V
  delay(1000);

  calibrateZero();

  // Header for Serial Plotter / CSV export
  Serial.println("Raw_mV,Delta_mV,Force_N");
}

// ===== READ DIFFERENTIAL VOLTAGE =====
float readDifferentialVoltage() {
  int16_t raw = ads.readADC_Differential_0_1();
  float voltage = (raw * ADC_GAIN) / ADC_RESOLUTION;
  return voltage;
}

// ===== ZERO CALIBRATION =====
void calibrateZero() {
  float sum = 0.0;
  int samples = 200;

  for (int i = 0; i < samples; i++) {
    sum += readDifferentialVoltage();
    delay(5);
  }

  zeroVoltage = sum / samples;
}

// ===== GET FORCE =====
float getForce(float &rawVoltage, float &deltaVoltage) {
  const int N = 10;
  float sum = 0.0;

  for (int i = 0; i < N; i++) {
    sum += readDifferentialVoltage();
    delay(2);
  }

  rawVoltage = sum / N;
  deltaVoltage = rawVoltage - zeroVoltage;

  float force = deltaVoltage / VOLTS_PER_NEWTON;

  // If pressing gives negative numbers, swap this line:
  // force = -deltaVoltage / VOLTS_PER_NEWTON;

  if (force < 0) {
    force = 0;
  }

  return force;
}

// ===== MAIN LOOP =====
void loop() {
  float rawVoltage, deltaVoltage;
  float force = getForce(rawVoltage, deltaVoltage);

  // Serial Plotter output
  Serial.print(rawVoltage * 1000.0, 3);   // Raw_mV
  Serial.print(",");
  Serial.print(deltaVoltage * 1000.0, 3); // Delta_mV
  Serial.print(",");
  Serial.println(force, 3);               // Force_N

  delay(100);
}

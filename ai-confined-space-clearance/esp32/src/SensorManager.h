/**
 * SensorManager.h
 * 
 * Manages all environmental sensors for the confined space monitoring system.
 * Handles 7 different sensor types with proper calibration and validation.
 * 
 * Sensors:
 * - MQ-4: Methane (CH4) detection
 * - MQ-136: Hydrogen Sulfide (H2S) detection  
 * - MQ-7: Carbon Monoxide (CO) detection
 * - Electrochemical O2: Oxygen percentage
 * - BME280: Temperature, Humidity, Pressure
 * - Ultrasonic: Water level detection
 * - ESP32-CAM: Visual monitoring
 */

#ifndef SENSOR_MANAGER_H
#define SENSOR_MANAGER_H

#include <Arduino.h>
#include <Adafruit_BME280.h>
#include <Adafruit_Sensor.h>
#include <esp_camera.h>
#include "config.h"

/**
 * Structure to hold all sensor readings with timestamp
 * Matches the SensorReading model from the design document
 */
struct SensorReading {
    unsigned long timestamp;
    String location_id;
    
    // Gas sensors (ppm)
    float methane_ppm;
    float hydrogen_sulfide_ppm;
    float carbon_monoxide_ppm;
    
    // Oxygen sensor (percentage with 0.1% precision)
    float oxygen_percent;
    
    // Environmental sensors
    float temperature_celsius;
    float humidity_percent;
    float pressure_hpa;
    
    // Water level sensor
    float water_level_cm;
    
    // Camera data
    bool camera_available;
    size_t image_size;
    
    // Data validation
    bool valid;
    String error_message;
    
    // Constructor
    SensorReading() {
        timestamp = 0;
        location_id = LOCATION_ID;
        methane_ppm = 0.0;
        hydrogen_sulfide_ppm = 0.0;
        carbon_monoxide_ppm = 0.0;
        oxygen_percent = 0.0;
        temperature_celsius = 0.0;
        humidity_percent = 0.0;
        pressure_hpa = 0.0;
        water_level_cm = 0.0;
        camera_available = false;
        image_size = 0;
        valid = false;
        error_message = "";
    }
    
    // Validation method
    bool isValid() const {
        return valid && 
               methane_ppm >= 0 && methane_ppm <= 50000 &&
               hydrogen_sulfide_ppm >= 0 && hydrogen_sulfide_ppm <= 1000 &&
               carbon_monoxide_ppm >= 0 && carbon_monoxide_ppm <= 10000 &&
               oxygen_percent >= 0 && oxygen_percent <= 100 &&
               temperature_celsius >= -40 && temperature_celsius <= 85 &&
               humidity_percent >= 0 && humidity_percent <= 100 &&
               pressure_hpa >= 300 && pressure_hpa <= 1100;
    }
    
    // Convert to JSON string for transmission
    String toJson() const;
};

/**
 * Sensor health status enumeration
 */
enum SensorStatus {
    SENSOR_OK,
    SENSOR_WARNING,
    SENSOR_ERROR,
    SENSOR_OFFLINE
};

/**
 * Individual sensor health information
 */
struct SensorHealth {
    SensorStatus status;
    float last_reading;
    unsigned long last_update;
    String error_message;
    
    SensorHealth() {
        status = SENSOR_OFFLINE;
        last_reading = 0.0;
        last_update = 0;
        error_message = "";
    }
};

/**
 * SensorManager class - handles all sensor operations
 */
class SensorManager {
private:
    // BME280 environmental sensor
    Adafruit_BME280 bme280;
    bool bme280_initialized;
    
    // Sensor health tracking
    SensorHealth mq4_health;      // Methane
    SensorHealth mq136_health;    // H2S
    SensorHealth mq7_health;      // CO
    SensorHealth o2_health;       // Oxygen
    SensorHealth bme280_health;   // Environmental
    SensorHealth ultrasonic_health; // Water level
    SensorHealth camera_health;   // Camera
    
    // Calibration data
    float mq4_calibration_factor;
    float mq136_calibration_factor;
    float mq7_calibration_factor;
    float o2_calibration_factor;
    
    // Internal methods
    float readMQ4Sensor();
    float readMQ136Sensor();
    float readMQ7Sensor();
    float readO2Sensor();
    float readUltrasonicSensor();
    bool readBME280Sensors(float &temp, float &humidity, float &pressure);
    bool captureImage(size_t &image_size);
    
    void updateSensorHealth(SensorHealth &health, float reading, bool success);
    float convertAnalogToPPM(int analog_value, float calibration_factor);
    
public:
    SensorManager();
    ~SensorManager();
    
    // Initialization and setup
    bool initialize();
    bool calibrateSensors();
    void setCalibrationFactor(int sensor_type, float factor);
    
    // Main sensor operations (Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7)
    SensorReading collectAllSensors();
    bool validateSensorHealth();
    
    // Individual sensor access
    float getMethaneReading();
    float getH2SReading();
    float getCOReading();
    float getOxygenReading();
    float getTemperature();
    float getHumidity();
    float getPressure();
    float getWaterLevel();
    
    // Health and diagnostics
    SensorHealth getSensorHealth(int sensor_type);
    void printSensorStatus();
    bool performSelfTest();
    
    // Calibration management
    void startCalibration(int sensor_type);
    bool isCalibrationComplete(int sensor_type);
    void saveCalibrationData();
    void loadCalibrationData();
    
    // Sensor type constants
    static const int SENSOR_MQ4 = 0;
    static const int SENSOR_MQ136 = 1;
    static const int SENSOR_MQ7 = 2;
    static const int SENSOR_O2 = 3;
    static const int SENSOR_BME280 = 4;
    static const int SENSOR_ULTRASONIC = 5;
    static const int SENSOR_CAMERA = 6;
};

#endif // SENSOR_MANAGER_H
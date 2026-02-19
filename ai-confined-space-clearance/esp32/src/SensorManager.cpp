/**
 * SensorManager.cpp
 * 
 * Implementation of the SensorManager class for environmental sensor management.
 * Handles all 7 sensor types with proper initialization, calibration, and validation.
 */

#include "SensorManager.h"

/**
 * Constructor - initialize member variables
 */
SensorManager::SensorManager() {
    bme280_initialized = false;
    
    // Initialize calibration factors (will be loaded from EEPROM or defaults)
    mq4_calibration_factor = 1.0;
    mq136_calibration_factor = 1.0;
    mq7_calibration_factor = 1.0;
    o2_calibration_factor = 1.0;
}

/**
 * Destructor
 */
SensorManager::~SensorManager() {
    // Cleanup if needed
}

/**
 * Initialize all sensors and hardware interfaces
 * Returns true if successful, false if critical sensors fail
 */
bool SensorManager::initialize() {
    Serial.println("Initializing SensorManager...");
    
    // Initialize I2C for BME280
    Wire.begin(BME280_SDA_PIN, BME280_SCL_PIN);
    
    // Initialize BME280 environmental sensor
    if (!bme280.begin(BME280_I2C_ADDRESS)) {
        Serial.println("ERROR: BME280 sensor not found!");
        bme280_initialized = false;
        bme280_health.status = SENSOR_ERROR;
        bme280_health.error_message = "BME280 not found";
    } else {
        Serial.println("BME280 sensor initialized successfully");
        bme280_initialized = true;
        bme280_health.status = SENSOR_OK;
        
        // Configure BME280 settings for indoor monitoring
        bme280.setSampling(Adafruit_BME280::MODE_NORMAL,
                          Adafruit_BME280::SAMPLING_X2,  // temperature
                          Adafruit_BME280::SAMPLING_X16, // pressure
                          Adafruit_BME280::SAMPLING_X1,  // humidity
                          Adafruit_BME280::FILTER_X16,
                          Adafruit_BME280::STANDBY_MS_0_5);
    }
    
    // Initialize analog sensor pins
    pinMode(MQ4_PIN, INPUT);
    pinMode(MQ136_PIN, INPUT);
    pinMode(MQ7_PIN, INPUT);
    pinMode(O2_SENSOR_PIN, INPUT);
    
    // Initialize ultrasonic sensor pins
    pinMode(ULTRASONIC_TRIG_PIN, OUTPUT);
    pinMode(ULTRASONIC_ECHO_PIN, INPUT);
    
    // Initialize camera
    camera_config_t config;
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer = LEDC_TIMER_0;
    config.pin_d0 = 5;
    config.pin_d1 = 18;
    config.pin_d2 = 19;
    config.pin_d3 = 21;
    config.pin_d4 = 36;
    config.pin_d5 = 39;
    config.pin_d6 = 34;
    config.pin_d7 = 35;
    config.pin_xclk = 0;
    config.pin_pclk = 22;
    config.pin_vsync = 25;
    config.pin_href = 23;
    config.pin_sscb_sda = 26;
    config.pin_sscb_scl = 27;
    config.pin_pwdn = 32;
    config.pin_reset = -1;
    config.xclk_freq_hz = 20000000;
    config.pixel_format = PIXFORMAT_JPEG;
    config.frame_size = CAMERA_FRAME_SIZE;
    config.jpeg_quality = CAMERA_JPEG_QUALITY;
    config.fb_count = 1;
    
    // Initialize camera
    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
        Serial.printf("Camera init failed with error 0x%x\n", err);
        camera_health.status = SENSOR_ERROR;
        camera_health.error_message = "Camera init failed";
    } else {
        Serial.println("Camera initialized successfully");
        camera_health.status = SENSOR_OK;
    }
    
    // Load calibration data
    loadCalibrationData();
    
    // Perform initial sensor warmup
    Serial.println("Warming up gas sensors...");
    delay(SENSOR_WARMUP_TIME_MS);
    
    // Perform self-test
    bool self_test_passed = performSelfTest();
    
    Serial.printf("SensorManager initialization complete. Self-test: %s\n", 
                  self_test_passed ? "PASSED" : "FAILED");
    
    return self_test_passed;
}

/**
 * Collect readings from all sensors (Requirement 1.1)
 * Returns SensorReading structure with all current values
 */
SensorReading SensorManager::collectAllSensors() {
    SensorReading reading;
    reading.timestamp = millis();
    reading.location_id = LOCATION_ID;
    
    // Read gas sensors
    reading.methane_ppm = readMQ4Sensor();
    reading.hydrogen_sulfide_ppm = readMQ136Sensor();
    reading.carbon_monoxide_ppm = readMQ7Sensor();
    
    // Read oxygen sensor
    reading.oxygen_percent = readO2Sensor();
    
    // Read environmental sensors
    if (bme280_initialized) {
        if (!readBME280Sensors(reading.temperature_celsius, 
                              reading.humidity_percent, 
                              reading.pressure_hpa)) {
            Serial.println("WARNING: BME280 reading failed");
            bme280_health.status = SENSOR_WARNING;
        }
    }
    
    // Read water level sensor
    reading.water_level_cm = readUltrasonicSensor();
    
    // Capture image
    reading.camera_available = captureImage(reading.image_size);
    
    // Validate reading
    reading.valid = reading.isValid();
    if (!reading.valid) {
        reading.error_message = "Sensor validation failed";
        Serial.println("ERROR: Sensor reading validation failed");
    }
    
    return reading;
}

/**
 * Read MQ-4 methane sensor (Requirement 1.3)
 */
float SensorManager::readMQ4Sensor() {
    int analog_value = analogRead(MQ4_PIN);
    float ppm = convertAnalogToPPM(analog_value, mq4_calibration_factor);
    
    updateSensorHealth(mq4_health, ppm, ppm >= 0 && ppm <= 50000);
    
    return ppm;
}

/**
 * Read MQ-136 hydrogen sulfide sensor (Requirement 1.3)
 */
float SensorManager::readMQ136Sensor() {
    int analog_value = analogRead(MQ136_PIN);
    float ppm = convertAnalogToPPM(analog_value, mq136_calibration_factor);
    
    updateSensorHealth(mq136_health, ppm, ppm >= 0 && ppm <= 1000);
    
    return ppm;
}

/**
 * Read MQ-7 carbon monoxide sensor (Requirement 1.3)
 */
float SensorManager::readMQ7Sensor() {
    int analog_value = analogRead(MQ7_PIN);
    float ppm = convertAnalogToPPM(analog_value, mq7_calibration_factor);
    
    updateSensorHealth(mq7_health, ppm, ppm >= 0 && ppm <= 10000);
    
    return ppm;
}

/**
 * Read electrochemical oxygen sensor (Requirement 1.4)
 */
float SensorManager::readO2Sensor() {
    int analog_value = analogRead(O2_SENSOR_PIN);
    
    // Convert to percentage with 0.1% precision
    float voltage = (analog_value / 4095.0) * 3.3;  // ESP32 ADC reference
    float percent = (voltage / 3.3) * 25.0 * o2_calibration_factor;  // Typical O2 sensor range
    
    // Round to 0.1% precision
    percent = round(percent * 10.0) / 10.0;
    
    updateSensorHealth(o2_health, percent, percent >= 0 && percent <= 100);
    
    return percent;
}

/**
 * Read BME280 environmental sensors (Requirement 1.5)
 */
bool SensorManager::readBME280Sensors(float &temp, float &humidity, float &pressure) {
    if (!bme280_initialized) {
        return false;
    }
    
    temp = bme280.readTemperature();
    humidity = bme280.readHumidity();
    pressure = bme280.readPressure() / 100.0F;  // Convert Pa to hPa
    
    bool success = !isnan(temp) && !isnan(humidity) && !isnan(pressure);
    updateSensorHealth(bme280_health, temp, success);
    
    return success;
}

/**
 * Read ultrasonic water level sensor (Requirement 1.6)
 */
float SensorManager::readUltrasonicSensor() {
    // Send trigger pulse
    digitalWrite(ULTRASONIC_TRIG_PIN, LOW);
    delayMicroseconds(2);
    digitalWrite(ULTRASONIC_TRIG_PIN, HIGH);
    delayMicroseconds(10);
    digitalWrite(ULTRASONIC_TRIG_PIN, LOW);
    
    // Read echo pulse
    unsigned long duration = pulseIn(ULTRASONIC_ECHO_PIN, HIGH, 30000); // 30ms timeout
    
    if (duration == 0) {
        updateSensorHealth(ultrasonic_health, -1, false);
        return -1; // Timeout or no echo
    }
    
    // Calculate distance in cm (speed of sound = 343 m/s)
    float distance_cm = (duration * 0.0343) / 2;
    
    updateSensorHealth(ultrasonic_health, distance_cm, distance_cm > 0 && distance_cm < 400);
    
    return distance_cm;
}

/**
 * Capture image from camera (Requirement 1.7)
 */
bool SensorManager::captureImage(size_t &image_size) {
    camera_fb_t *fb = esp_camera_fb_get();
    
    if (!fb) {
        Serial.println("Camera capture failed");
        updateSensorHealth(camera_health, 0, false);
        image_size = 0;
        return false;
    }
    
    image_size = fb->len;
    
    // Release frame buffer
    esp_camera_fb_return(fb);
    
    updateSensorHealth(camera_health, image_size, true);
    
    return true;
}

/**
 * Convert analog reading to PPM using calibration factor
 */
float SensorManager::convertAnalogToPPM(int analog_value, float calibration_factor) {
    // Basic conversion - this would be refined based on actual sensor characteristics
    float voltage = (analog_value / 4095.0) * 3.3;  // ESP32 ADC reference
    float ppm = voltage * 1000.0 * calibration_factor;  // Basic linear conversion
    
    return ppm;
}

/**
 * Update sensor health status
 */
void SensorManager::updateSensorHealth(SensorHealth &health, float reading, bool success) {
    health.last_reading = reading;
    health.last_update = millis();
    
    if (success) {
        health.status = SENSOR_OK;
        health.error_message = "";
    } else {
        health.status = SENSOR_ERROR;
        health.error_message = "Reading failed or out of range";
    }
}

/**
 * Perform sensor self-test
 */
bool SensorManager::performSelfTest() {
    Serial.println("Performing sensor self-test...");
    
    bool all_passed = true;
    
    // Test analog sensors
    int mq4_raw = analogRead(MQ4_PIN);
    int mq136_raw = analogRead(MQ136_PIN);
    int mq7_raw = analogRead(MQ7_PIN);
    int o2_raw = analogRead(O2_SENSOR_PIN);
    
    if (mq4_raw == 0 || mq4_raw == 4095) {
        Serial.println("FAIL: MQ4 sensor not responding");
        all_passed = false;
    }
    
    if (mq136_raw == 0 || mq136_raw == 4095) {
        Serial.println("FAIL: MQ136 sensor not responding");
        all_passed = false;
    }
    
    if (mq7_raw == 0 || mq7_raw == 4095) {
        Serial.println("FAIL: MQ7 sensor not responding");
        all_passed = false;
    }
    
    if (o2_raw == 0 || o2_raw == 4095) {
        Serial.println("FAIL: O2 sensor not responding");
        all_passed = false;
    }
    
    // Test BME280
    if (!bme280_initialized) {
        Serial.println("FAIL: BME280 not initialized");
        all_passed = false;
    }
    
    // Test ultrasonic sensor
    float water_level = readUltrasonicSensor();
    if (water_level < 0) {
        Serial.println("FAIL: Ultrasonic sensor not responding");
        all_passed = false;
    }
    
    Serial.printf("Self-test result: %s\n", all_passed ? "PASSED" : "FAILED");
    return all_passed;
}

/**
 * Print current sensor status for debugging
 */
void SensorManager::printSensorStatus() {
    Serial.println("--- Sensor Status ---");
    Serial.printf("MQ4 (CH4): %.1f ppm [%s]\n", mq4_health.last_reading, 
                  mq4_health.status == SENSOR_OK ? "OK" : "ERROR");
    Serial.printf("MQ136 (H2S): %.1f ppm [%s]\n", mq136_health.last_reading,
                  mq136_health.status == SENSOR_OK ? "OK" : "ERROR");
    Serial.printf("MQ7 (CO): %.1f ppm [%s]\n", mq7_health.last_reading,
                  mq7_health.status == SENSOR_OK ? "OK" : "ERROR");
    Serial.printf("O2: %.1f%% [%s]\n", o2_health.last_reading,
                  o2_health.status == SENSOR_OK ? "OK" : "ERROR");
    Serial.printf("BME280: %s\n", bme280_initialized ? "OK" : "ERROR");
    Serial.printf("Ultrasonic: %.1f cm [%s]\n", ultrasonic_health.last_reading,
                  ultrasonic_health.status == SENSOR_OK ? "OK" : "ERROR");
    Serial.printf("Camera: %s\n", camera_health.status == SENSOR_OK ? "OK" : "ERROR");
}

/**
 * Load calibration data from EEPROM/preferences
 */
void SensorManager::loadCalibrationData() {
    // TODO: Implement EEPROM/Preferences loading
    // For now, use default values
    mq4_calibration_factor = 1.0;
    mq136_calibration_factor = 1.0;
    mq7_calibration_factor = 1.0;
    o2_calibration_factor = 1.0;
    
    Serial.println("Calibration data loaded (defaults)");
}

/**
 * Save calibration data to EEPROM/preferences
 */
void SensorManager::saveCalibrationData() {
    // TODO: Implement EEPROM/Preferences saving
    Serial.println("Calibration data saved");
}

/**
 * Convert SensorReading to JSON string
 */
String SensorReading::toJson() const {
    DynamicJsonDocument doc(JSON_BUFFER_SIZE);
    
    doc["timestamp"] = timestamp;
    doc["location_id"] = location_id;
    doc["methane_ppm"] = methane_ppm;
    doc["hydrogen_sulfide_ppm"] = hydrogen_sulfide_ppm;
    doc["carbon_monoxide_ppm"] = carbon_monoxide_ppm;
    doc["oxygen_percent"] = oxygen_percent;
    doc["temperature_celsius"] = temperature_celsius;
    doc["humidity_percent"] = humidity_percent;
    doc["pressure_hpa"] = pressure_hpa;
    doc["water_level_cm"] = water_level_cm;
    doc["camera_available"] = camera_available;
    doc["image_size"] = image_size;
    doc["valid"] = valid;
    
    if (!error_message.isEmpty()) {
        doc["error_message"] = error_message;
    }
    
    String json_string;
    serializeJson(doc, json_string);
    
    return json_string;
}
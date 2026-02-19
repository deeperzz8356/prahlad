/**
 * EmergencyRules.h
 * 
 * Implements local safety rules for fail-safe operation when cloud connection is lost.
 * Provides immediate safety decisions based on hard-coded thresholds.
 * Implements Requirements 4.4, 4.5, 4.6 for emergency safety rules.
 */

#ifndef EMERGENCY_RULES_H
#define EMERGENCY_RULES_H

#include <Arduino.h>
#include "config.h"
#include "SensorManager.h"

/**
 * Emergency rule violation types
 */
enum EmergencyViolationType {
    NO_VIOLATION,
    METHANE_EXCEEDED,
    H2S_EXCEEDED,
    CO_EXCEEDED,
    OXYGEN_LOW,
    OXYGEN_HIGH,
    MULTIPLE_VIOLATIONS,
    SENSOR_FAILURE
};

/**
 * Emergency threshold configuration
 */
struct EmergencyThresholds {
    float methane_max_ppm;          // CH4 threshold (default: 5000 ppm)
    float h2s_max_ppm;              // H2S threshold (default: 100 ppm)
    float co_max_ppm;               // CO threshold (default: 1000 ppm)
    float oxygen_min_percent;       // O2 minimum (default: 19.5%)
    float oxygen_max_percent;       // O2 maximum (default: 23.5%)
    
    // Additional safety margins
    float temperature_max_celsius;  // Maximum safe temperature
    float humidity_max_percent;     // Maximum humidity for equipment
    float water_level_max_cm;       // Maximum water level
    
    EmergencyThresholds() {
        methane_max_ppm = METHANE_THRESHOLD;
        h2s_max_ppm = H2S_THRESHOLD;
        co_max_ppm = CO_THRESHOLD;
        oxygen_min_percent = OXYGEN_MIN_THRESHOLD;
        oxygen_max_percent = OXYGEN_MAX_THRESHOLD;
        temperature_max_celsius = 60.0;  // 60°C max
        humidity_max_percent = 95.0;     // 95% max humidity
        water_level_max_cm = 50.0;       // 50cm max water level
    }
};

/**
 * Emergency evaluation result
 */
struct EmergencyEvaluation {
    bool emergency_detected;
    EmergencyViolationType violation_type;
    String violation_description;
    float violation_value;
    float threshold_value;
    unsigned long evaluation_time;
    
    EmergencyEvaluation() {
        emergency_detected = false;
        violation_type = NO_VIOLATION;
        violation_description = "";
        violation_value = 0.0;
        threshold_value = 0.0;
        evaluation_time = 0;
    }
};

/**
 * Emergency rule history for trend analysis
 */
struct EmergencyHistory {
    unsigned long timestamp;
    EmergencyViolationType violation_type;
    float sensor_value;
    bool resolved;
    
    EmergencyHistory() {
        timestamp = 0;
        violation_type = NO_VIOLATION;
        sensor_value = 0.0;
        resolved = false;
    }
};

/**
 * EmergencyRules class - implements local safety logic
 */
class EmergencyRules {
private:
    // Configuration
    EmergencyThresholds thresholds;
    bool rules_enabled;
    bool strict_mode;  // More conservative thresholds
    
    // State tracking
    EmergencyEvaluation last_evaluation;
    bool emergency_state;
    unsigned long emergency_start_time;
    
    // History tracking (circular buffer)
    static const int HISTORY_SIZE = 10;
    EmergencyHistory history[HISTORY_SIZE];
    int history_index;
    int history_count;
    
    // Trend analysis
    bool trend_analysis_enabled;
    int consecutive_violations;
    unsigned long first_violation_time;
    
    // Internal methods
    EmergencyEvaluation evaluateGasSensors(const SensorReading &reading);
    EmergencyEvaluation evaluateOxygenSensor(const SensorReading &reading);
    EmergencyEvaluation evaluateEnvironmentalSensors(const SensorReading &reading);
    
    void addToHistory(EmergencyViolationType type, float value);
    bool checkTrendViolation(const SensorReading &reading);
    
    String formatViolationMessage(EmergencyViolationType type, float value, float threshold);
    
public:
    EmergencyRules();
    ~EmergencyRules();
    
    // Initialization and configuration
    void initialize();
    void setThresholds(const EmergencyThresholds &new_thresholds);
    EmergencyThresholds getThresholds();
    
    // Main evaluation method (Requirements 4.4, 4.5, 4.6)
    bool evaluate(const SensorReading &reading);
    EmergencyEvaluation getLastEvaluation();
    
    // Rule management
    void enableRules(bool enable);
    void setStrictMode(bool strict);
    bool isEnabled();
    bool isStrictMode();
    
    // Emergency state management
    bool isEmergencyActive();
    unsigned long getEmergencyDuration();
    void clearEmergencyState();
    void forceEmergencyState(const String &reason);
    
    // Threshold configuration
    void setMethaneThreshold(float ppm);
    void setH2SThreshold(float ppm);
    void setCOThreshold(float ppm);
    void setOxygenThresholds(float min_percent, float max_percent);
    void setEnvironmentalThresholds(float max_temp, float max_humidity, float max_water);
    
    // Individual sensor checks
    bool checkMethane(float ppm);
    bool checkH2S(float ppm);
    bool checkCO(float ppm);
    bool checkOxygen(float percent);
    bool checkTemperature(float celsius);
    bool checkHumidity(float percent);
    bool checkWaterLevel(float cm);
    
    // Trend analysis
    void enableTrendAnalysis(bool enable);
    bool isTrendViolation();
    int getConsecutiveViolations();
    
    // History and logging
    void getViolationHistory(EmergencyHistory* buffer, int &count);
    void clearHistory();
    void printViolationHistory();
    
    // Diagnostics and testing
    void printCurrentThresholds();
    void printLastEvaluation();
    bool performSelfTest();
    
    // Configuration persistence
    void saveConfiguration();
    void loadConfiguration();
    void resetToDefaults();
    
    // Calibration support
    void updateThresholdsFromCalibration();
    void setCalibrationMargin(float margin_percent);
    
    // Safety override methods
    void enableSafetyOverride(bool enable);  // For maintenance mode
    bool isSafetyOverrideActive();
    void logSafetyOverride(const String &reason, const String &user);
};

/**
 * Utility functions for emergency rule management
 */
String violationTypeToString(EmergencyViolationType type);
String formatEmergencyMessage(const EmergencyEvaluation &eval);
bool isGasViolation(EmergencyViolationType type);
bool isOxygenViolation(EmergencyViolationType type);
float getRecommendedThreshold(EmergencyViolationType type);

#endif // EMERGENCY_RULES_H
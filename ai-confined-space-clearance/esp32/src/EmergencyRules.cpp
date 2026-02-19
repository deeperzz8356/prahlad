/**
 * EmergencyRules.cpp
 * 
 * Implementation of local safety rules for fail-safe operation.
 * Provides immediate safety decisions when cloud connection is unavailable.
 */

#include "EmergencyRules.h"

/**
 * Constructor
 */
EmergencyRules::EmergencyRules() {
    rules_enabled = true;
    strict_mode = false;
    emergency_state = false;
    emergency_start_time = 0;
    
    history_index = 0;
    history_count = 0;
    
    trend_analysis_enabled = true;
    consecutive_violations = 0;
    first_violation_time = 0;
}

/**
 * Destructor
 */
EmergencyRules::~EmergencyRules() {
    // Cleanup if needed
}

/**
 * Initialize emergency rules system
 */
void EmergencyRules::initialize() {
    Serial.println("Initializing EmergencyRules...");
    
    // Load configuration from EEPROM/preferences if available
    loadConfiguration();
    
    // Print current thresholds
    printCurrentThresholds();
    
    Serial.println("EmergencyRules initialized successfully");
}

/**
 * Main evaluation method (Requirements 4.4, 4.5, 4.6)
 * Returns true if emergency conditions are detected
 */
bool EmergencyRules::evaluate(const SensorReading &reading) {
    if (!rules_enabled) {
        return false;
    }
    
    last_evaluation.evaluation_time = millis();
    last_evaluation.emergency_detected = false;
    last_evaluation.violation_type = NO_VIOLATION;
    
    // Check gas sensors first (most critical)
    EmergencyEvaluation gas_eval = evaluateGasSensors(reading);
    if (gas_eval.emergency_detected) {
        last_evaluation = gas_eval;
        emergency_state = true;
        if (emergency_start_time == 0) {
            emergency_start_time = millis();
        }
        addToHistory(gas_eval.violation_type, gas_eval.violation_value);
        return true;
    }
    
    // Check oxygen levels
    EmergencyEvaluation oxygen_eval = evaluateOxygenSensor(reading);
    if (oxygen_eval.emergency_detected) {
        last_evaluation = oxygen_eval;
        emergency_state = true;
        if (emergency_start_time == 0) {
            emergency_start_time = millis();
        }
        addToHistory(oxygen_eval.violation_type, oxygen_eval.violation_value);
        return true;
    }
    
    // Check environmental conditions (less critical but still important)
    EmergencyEvaluation env_eval = evaluateEnvironmentalSensors(reading);
    if (env_eval.emergency_detected) {
        last_evaluation = env_eval;
        // Environmental issues don't immediately trigger emergency state
        // but are logged for trend analysis
        addToHistory(env_eval.violation_type, env_eval.violation_value);
        
        if (strict_mode) {
            emergency_state = true;
            if (emergency_start_time == 0) {
                emergency_start_time = millis();
            }
            return true;
        }
    }
    
    // Check for trend violations if enabled
    if (trend_analysis_enabled && checkTrendViolation(reading)) {
        last_evaluation.emergency_detected = true;
        last_evaluation.violation_type = MULTIPLE_VIOLATIONS;
        last_evaluation.violation_description = "Multiple consecutive violations detected";
        
        emergency_state = true;
        if (emergency_start_time == 0) {
            emergency_start_time = millis();
        }
        return true;
    }
    
    // No emergency detected - reset consecutive violations
    consecutive_violations = 0;
    
    return false;
}

/**
 * Evaluate gas sensor readings
 */
EmergencyEvaluation EmergencyRules::evaluateGasSensors(const SensorReading &reading) {
    EmergencyEvaluation eval;
    
    // Check methane (CH4) - Requirement 4.4
    if (reading.methane_ppm > thresholds.methane_max_ppm) {
        eval.emergency_detected = true;
        eval.violation_type = METHANE_EXCEEDED;
        eval.violation_value = reading.methane_ppm;
        eval.threshold_value = thresholds.methane_max_ppm;
        eval.violation_description = formatViolationMessage(METHANE_EXCEEDED, 
                                                           reading.methane_ppm, 
                                                           thresholds.methane_max_ppm);
        return eval;
    }
    
    // Check hydrogen sulfide (H2S) - Requirement 4.5
    if (reading.hydrogen_sulfide_ppm > thresholds.h2s_max_ppm) {
        eval.emergency_detected = true;
        eval.violation_type = H2S_EXCEEDED;
        eval.violation_value = reading.hydrogen_sulfide_ppm;
        eval.threshold_value = thresholds.h2s_max_ppm;
        eval.violation_description = formatViolationMessage(H2S_EXCEEDED,
                                                           reading.hydrogen_sulfide_ppm,
                                                           thresholds.h2s_max_ppm);
        return eval;
    }
    
    // Check carbon monoxide (CO) - Additional safety
    if (reading.carbon_monoxide_ppm > thresholds.co_max_ppm) {
        eval.emergency_detected = true;
        eval.violation_type = CO_EXCEEDED;
        eval.violation_value = reading.carbon_monoxide_ppm;
        eval.threshold_value = thresholds.co_max_ppm;
        eval.violation_description = formatViolationMessage(CO_EXCEEDED,
                                                           reading.carbon_monoxide_ppm,
                                                           thresholds.co_max_ppm);
        return eval;
    }
    
    return eval; // No violations
}

/**
 * Evaluate oxygen sensor readings
 */
EmergencyEvaluation EmergencyRules::evaluateOxygenSensor(const SensorReading &reading) {
    EmergencyEvaluation eval;
    
    // Check oxygen too low - Requirement 4.6
    if (reading.oxygen_percent < thresholds.oxygen_min_percent) {
        eval.emergency_detected = true;
        eval.violation_type = OXYGEN_LOW;
        eval.violation_value = reading.oxygen_percent;
        eval.threshold_value = thresholds.oxygen_min_percent;
        eval.violation_description = formatViolationMessage(OXYGEN_LOW,
                                                           reading.oxygen_percent,
                                                           thresholds.oxygen_min_percent);
        return eval;
    }
    
    // Check oxygen too high (oxygen enrichment hazard)
    if (reading.oxygen_percent > thresholds.oxygen_max_percent) {
        eval.emergency_detected = true;
        eval.violation_type = OXYGEN_HIGH;
        eval.violation_value = reading.oxygen_percent;
        eval.threshold_value = thresholds.oxygen_max_percent;
        eval.violation_description = formatViolationMessage(OXYGEN_HIGH,
                                                           reading.oxygen_percent,
                                                           thresholds.oxygen_max_percent);
        return eval;
    }
    
    return eval; // No violations
}

/**
 * Evaluate environmental sensor readings
 */
EmergencyEvaluation EmergencyRules::evaluateEnvironmentalSensors(const SensorReading &reading) {
    EmergencyEvaluation eval;
    
    // Check temperature (equipment safety)
    if (reading.temperature_celsius > thresholds.temperature_max_celsius) {
        eval.emergency_detected = true;
        eval.violation_description = "Temperature too high for safe operation";
        eval.violation_value = reading.temperature_celsius;
        eval.threshold_value = thresholds.temperature_max_celsius;
    }
    
    // Check humidity (equipment safety)
    if (reading.humidity_percent > thresholds.humidity_max_percent) {
        eval.emergency_detected = true;
        eval.violation_description = "Humidity too high for safe operation";
        eval.violation_value = reading.humidity_percent;
        eval.threshold_value = thresholds.humidity_max_percent;
    }
    
    // Check water level (flooding hazard)
    if (reading.water_level_cm > thresholds.water_level_max_cm) {
        eval.emergency_detected = true;
        eval.violation_description = "Water level too high - flooding hazard";
        eval.violation_value = reading.water_level_cm;
        eval.threshold_value = thresholds.water_level_max_cm;
    }
    
    return eval;
}

/**
 * Check for trend violations (multiple consecutive issues)
 */
bool EmergencyRules::checkTrendViolation(const SensorReading &reading) {
    // This is a simplified trend analysis
    // In a full implementation, this would analyze patterns over time
    
    if (consecutive_violations >= 3) {
        return true; // 3 consecutive violations = trend violation
    }
    
    return false;
}

/**
 * Add violation to history buffer
 */
void EmergencyRules::addToHistory(EmergencyViolationType type, float value) {
    history[history_index].timestamp = millis();
    history[history_index].violation_type = type;
    history[history_index].sensor_value = value;
    history[history_index].resolved = false;
    
    history_index = (history_index + 1) % HISTORY_SIZE;
    if (history_count < HISTORY_SIZE) {
        history_count++;
    }
    
    consecutive_violations++;
    if (consecutive_violations == 1) {
        first_violation_time = millis();
    }
}

/**
 * Format violation message
 */
String EmergencyRules::formatViolationMessage(EmergencyViolationType type, float value, float threshold) {
    String message = "";
    
    switch (type) {
        case METHANE_EXCEEDED:
            message = "CRITICAL: Methane level " + String(value, 1) + " ppm exceeds threshold " + String(threshold, 1) + " ppm";
            break;
        case H2S_EXCEEDED:
            message = "CRITICAL: H2S level " + String(value, 1) + " ppm exceeds threshold " + String(threshold, 1) + " ppm";
            break;
        case CO_EXCEEDED:
            message = "CRITICAL: CO level " + String(value, 1) + " ppm exceeds threshold " + String(threshold, 1) + " ppm";
            break;
        case OXYGEN_LOW:
            message = "CRITICAL: Oxygen level " + String(value, 1) + "% below minimum " + String(threshold, 1) + "%";
            break;
        case OXYGEN_HIGH:
            message = "CRITICAL: Oxygen level " + String(value, 1) + "% above maximum " + String(threshold, 1) + "%";
            break;
        default:
            message = "Emergency condition detected";
            break;
    }
    
    return message;
}

/**
 * Individual sensor check methods
 */
bool EmergencyRules::checkMethane(float ppm) {
    return ppm > thresholds.methane_max_ppm;
}

bool EmergencyRules::checkH2S(float ppm) {
    return ppm > thresholds.h2s_max_ppm;
}

bool EmergencyRules::checkCO(float ppm) {
    return ppm > thresholds.co_max_ppm;
}

bool EmergencyRules::checkOxygen(float percent) {
    return (percent < thresholds.oxygen_min_percent) || 
           (percent > thresholds.oxygen_max_percent);
}

/**
 * Print current thresholds for debugging
 */
void EmergencyRules::printCurrentThresholds() {
    Serial.println("--- Emergency Thresholds ---");
    Serial.printf("Methane (CH4): %.1f ppm\n", thresholds.methane_max_ppm);
    Serial.printf("H2S: %.1f ppm\n", thresholds.h2s_max_ppm);
    Serial.printf("CO: %.1f ppm\n", thresholds.co_max_ppm);
    Serial.printf("Oxygen: %.1f%% - %.1f%%\n", thresholds.oxygen_min_percent, thresholds.oxygen_max_percent);
    Serial.printf("Temperature: %.1f°C\n", thresholds.temperature_max_celsius);
    Serial.printf("Humidity: %.1f%%\n", thresholds.humidity_max_percent);
    Serial.printf("Water Level: %.1f cm\n", thresholds.water_level_max_cm);
    Serial.printf("Rules Enabled: %s\n", rules_enabled ? "YES" : "NO");
    Serial.printf("Strict Mode: %s\n", strict_mode ? "YES" : "NO");
}

/**
 * Print last evaluation result
 */
void EmergencyRules::printLastEvaluation() {
    Serial.println("--- Last Emergency Evaluation ---");
    Serial.printf("Emergency Detected: %s\n", last_evaluation.emergency_detected ? "YES" : "NO");
    Serial.printf("Violation Type: %s\n", violationTypeToString(last_evaluation.violation_type).c_str());
    Serial.printf("Description: %s\n", last_evaluation.violation_description.c_str());
    Serial.printf("Evaluation Time: %lu ms\n", last_evaluation.evaluation_time);
}

/**
 * Load configuration from persistent storage
 */
void EmergencyRules::loadConfiguration() {
    // TODO: Implement EEPROM/Preferences loading
    // For now, use defaults from config.h
    Serial.println("Loading emergency rules configuration (defaults)");
}

/**
 * Save configuration to persistent storage
 */
void EmergencyRules::saveConfiguration() {
    // TODO: Implement EEPROM/Preferences saving
    Serial.println("Emergency rules configuration saved");
}

/**
 * Utility function to convert violation type to string
 */
String violationTypeToString(EmergencyViolationType type) {
    switch (type) {
        case METHANE_EXCEEDED: return "METHANE_EXCEEDED";
        case H2S_EXCEEDED: return "H2S_EXCEEDED";
        case CO_EXCEEDED: return "CO_EXCEEDED";
        case OXYGEN_LOW: return "OXYGEN_LOW";
        case OXYGEN_HIGH: return "OXYGEN_HIGH";
        case MULTIPLE_VIOLATIONS: return "MULTIPLE_VIOLATIONS";
        case SENSOR_FAILURE: return "SENSOR_FAILURE";
        default: return "NO_VIOLATION";
    }
}
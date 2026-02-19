/**
 * AlertController.cpp
 * 
 * Implementation of LED and buzzer alert management for the confined space system.
 * Handles visual and audio feedback based on entry decisions and emergency conditions.
 */

#include "AlertController.h"

/**
 * Constructor
 */
AlertController::AlertController() {
    red_led_state = false;
    yellow_led_state = false;
    green_led_state = false;
    buzzer_state = false;
    
    last_entry_decision = ENTRY_UNKNOWN;
    system_status = SYSTEM_INITIALIZING;
    
    last_blink_time = 0;
    blink_interval = 500;
    blink_state = false;
    
    emergency_active = false;
    emergency_start_time = 0;
    
    // Set default timing intervals
    slow_blink_interval = 1000;  // 1 Hz
    fast_blink_interval = 500;   // 2 Hz
    pulse_cycle_time = 2000;     // 2 second breathing cycle
}

/**
 * Destructor
 */
AlertController::~AlertController() {
    clearAllAlerts();
}

/**
 * Initialize alert hardware
 */
bool AlertController::initialize() {
    Serial.println("Initializing AlertController...");
    
    // Initialize LED pins
    initializeLEDPins();
    
    // Initialize buzzer pin
    initializeBuzzerPin();
    
    // Test all outputs
    testAllOutputs();
    
    // Set initial state
    resetToSafeState();
    
    Serial.println("AlertController initialized successfully");
    return true;
}

/**
 * Set entry decision and update alerts (Requirements 4.1, 4.2, 4.3)
 */
void AlertController::setEntryDecision(EntryDecision decision) {
    last_entry_decision = decision;
    
    if (emergency_active) {
        // Don't change alerts during emergency
        return;
    }
    
    switch (decision) {
        case ENTRY_ALLOWED:
            // Solid green LED (Requirement 4.1)
            setAlert(LED_GREEN, BLINK_SOLID, BUZZER_OFF);
            Serial.println("Alert: ENTRY ALLOWED - Green LED");
            break;
            
        case ENTRY_CAUTION:
            // Flashing yellow LED (Requirement 4.2)
            setAlert(LED_YELLOW, BLINK_FAST, BUZZER_OFF);
            Serial.println("Alert: ENTRY CAUTION - Flashing Yellow LED");
            break;
            
        case ENTRY_DENIED:
            // Solid red LED + buzzer (Requirement 4.3)
            setAlert(LED_RED, BLINK_SOLID, BUZZER_CONTINUOUS);
            Serial.println("Alert: ENTRY DENIED - Red LED + Buzzer");
            break;
            
        default:
            // Unknown state - default to denied for safety
            resetToSafeState();
            Serial.println("Alert: UNKNOWN STATE - Defaulting to DENIED");
            break;
    }
}

/**
 * Activate emergency alerts (Requirements 4.4, 4.5, 4.6)
 */
void AlertController::activateEmergencyAlert() {
    emergency_active = true;
    emergency_start_time = millis();
    
    // Force red LED and continuous buzzer for emergency
    setAlert(LED_RED, BLINK_SOLID, BUZZER_EMERGENCY);
    
    Serial.println("EMERGENCY ALERT ACTIVATED - Red LED + Emergency Buzzer");
}

/**
 * Deactivate emergency alerts
 */
void AlertController::deactivateEmergencyAlert() {
    if (emergency_active) {
        emergency_active = false;
        
        // Resume normal operation based on last entry decision
        setEntryDecision(last_entry_decision);
        
        Serial.println("Emergency alert deactivated - resuming normal operation");
    }
}

/**
 * Handle cloud recovery (Requirement 4.7)
 */
void AlertController::handleCloudRecovery() {
    if (emergency_active) {
        deactivateEmergencyAlert();
        Serial.println("Cloud connection restored - exiting emergency mode");
    }
}

/**
 * Set custom alert configuration
 */
void AlertController::setAlert(LEDColor led_color, BlinkPattern led_pattern, BuzzerPattern buzzer_pattern) {
    current_alert.led_color = led_color;
    current_alert.led_pattern = led_pattern;
    current_alert.buzzer_pattern = buzzer_pattern;
    current_alert.start_time = millis();
    current_alert.active = true;
    
    // Update blink interval based on pattern
    blink_interval = getBlinkInterval(led_pattern);
}

/**
 * Update normal operation alerts
 */
void AlertController::updateNormalAlerts() {
    if (emergency_active) {
        return; // Don't update during emergency
    }
    
    update();
}

/**
 * Update emergency alerts
 */
void AlertController::updateEmergencyAlerts() {
    if (!emergency_active) {
        return;
    }
    
    // Keep emergency alerts active
    update();
    
    // Check if emergency should continue (could add timeout logic here)
}

/**
 * Main update method - called from main loop
 */
void AlertController::update() {
    if (!current_alert.active) {
        return;
    }
    
    // Handle LED blink patterns
    handleBlinkPattern();
    
    // Handle buzzer patterns
    handleBuzzerPattern();
    
    // Update hardware outputs
    updateLEDOutputs();
    updateBuzzerOutput();
}

/**
 * Handle LED blink patterns
 */
void AlertController::handleBlinkPattern() {
    unsigned long current_time = millis();
    
    switch (current_alert.led_pattern) {
        case BLINK_SOLID:
            blink_state = true;
            break;
            
        case BLINK_OFF:
            blink_state = false;
            break;
            
        case BLINK_SLOW:
        case BLINK_FAST:
            if (current_time - last_blink_time >= blink_interval) {
                blink_state = !blink_state;
                last_blink_time = current_time;
            }
            break;
            
        case BLINK_PULSE:
            // Breathing effect using sine wave
            float phase = (current_time % pulse_cycle_time) / (float)pulse_cycle_time * 2 * PI;
            blink_state = (sin(phase) > 0);
            break;
    }
}

/**
 * Handle buzzer patterns
 */
void AlertController::handleBuzzerPattern() {
    unsigned long current_time = millis();
    
    switch (current_alert.buzzer_pattern) {
        case BUZZER_OFF:
            buzzer_state = false;
            break;
            
        case BUZZER_CONTINUOUS:
        case BUZZER_EMERGENCY:
            buzzer_state = true;
            break;
            
        case BUZZER_INTERMITTENT:
            // 0.5 second on, 0.5 second off
            buzzer_state = ((current_time / 500) % 2) == 0;
            break;
            
        case BUZZER_SINGLE_BEEP:
            // Single beep at start, then off
            buzzer_state = (current_time - current_alert.start_time) < 200;
            break;
            
        case BUZZER_DOUBLE_BEEP:
            // Two beeps with gap
            unsigned long elapsed = current_time - current_alert.start_time;
            buzzer_state = (elapsed < 200) || (elapsed >= 300 && elapsed < 500);
            break;
    }
}

/**
 * Update LED hardware outputs
 */
void AlertController::updateLEDOutputs() {
    // Turn off all LEDs first
    setRedLED(false);
    setYellowLED(false);
    setGreenLED(false);
    
    // Set active LED based on color and blink state
    if (blink_state) {
        switch (current_alert.led_color) {
            case LED_RED:
                setRedLED(true);
                break;
            case LED_YELLOW:
                setYellowLED(true);
                break;
            case LED_GREEN:
                setGreenLED(true);
                break;
            case LED_OFF:
            default:
                // All LEDs already off
                break;
        }
    }
}

/**
 * Update buzzer hardware output
 */
void AlertController::updateBuzzerOutput() {
    setBuzzerOutput(buzzer_state);
}

/**
 * Get blink interval for pattern
 */
unsigned long AlertController::getBlinkInterval(BlinkPattern pattern) {
    switch (pattern) {
        case BLINK_SLOW:
            return slow_blink_interval;
        case BLINK_FAST:
            return fast_blink_interval;
        default:
            return 500; // Default interval
    }
}

/**
 * Test all alert outputs
 */
void AlertController::testAllOutputs() {
    Serial.println("Testing alert outputs...");
    
    // Test LEDs
    Serial.println("Testing Red LED...");
    setRedLED(true);
    delay(500);
    setRedLED(false);
    
    Serial.println("Testing Yellow LED...");
    setYellowLED(true);
    delay(500);
    setYellowLED(false);
    
    Serial.println("Testing Green LED...");
    setGreenLED(true);
    delay(500);
    setGreenLED(false);
    
    // Test buzzer
    Serial.println("Testing Buzzer...");
    setBuzzerOutput(true);
    delay(200);
    setBuzzerOutput(false);
    
    Serial.println("Alert output test complete");
}

/**
 * Reset to safe state (DENIED)
 */
void AlertController::resetToSafeState() {
    setAlert(LED_RED, BLINK_SOLID, BUZZER_CONTINUOUS);
    last_entry_decision = ENTRY_DENIED;
    Serial.println("Alert system reset to safe state (DENIED)");
}

/**
 * Clear all alerts
 */
void AlertController::clearAllAlerts() {
    current_alert.active = false;
    setRedLED(false);
    setYellowLED(false);
    setGreenLED(false);
    setBuzzerOutput(false);
}

/**
 * Print current alert status
 */
void AlertController::printAlertStatus() {
    Serial.println("--- Alert Status ---");
    Serial.printf("Entry Decision: %s\n", entryDecisionToString(last_entry_decision).c_str());
    Serial.printf("System Status: %s\n", systemStatusToString(system_status).c_str());
    Serial.printf("Emergency Active: %s\n", emergency_active ? "YES" : "NO");
    Serial.printf("LED Color: %s\n", ledColorToString(current_alert.led_color).c_str());
    Serial.printf("LED Pattern: %s\n", blinkPatternToString(current_alert.led_pattern).c_str());
    Serial.printf("Buzzer Pattern: %s\n", buzzerPatternToString(current_alert.buzzer_pattern).c_str());
}

/**
 * Hardware abstraction functions
 */
void initializeLEDPins() {
    pinMode(LED_RED_PIN, OUTPUT);
    pinMode(LED_YELLOW_PIN, OUTPUT);
    pinMode(LED_GREEN_PIN, OUTPUT);
    
    // Turn off all LEDs initially
    digitalWrite(LED_RED_PIN, LOW);
    digitalWrite(LED_YELLOW_PIN, LOW);
    digitalWrite(LED_GREEN_PIN, LOW);
}

void initializeBuzzerPin() {
    pinMode(BUZZER_PIN, OUTPUT);
    digitalWrite(BUZZER_PIN, LOW);
}

void setRedLED(bool state) {
    digitalWrite(LED_RED_PIN, state ? HIGH : LOW);
}

void setYellowLED(bool state) {
    digitalWrite(LED_YELLOW_PIN, state ? HIGH : LOW);
}

void setGreenLED(bool state) {
    digitalWrite(LED_GREEN_PIN, state ? HIGH : LOW);
}

void setBuzzerOutput(bool state) {
    digitalWrite(BUZZER_PIN, state ? HIGH : LOW);
}

/**
 * Utility functions
 */
String ledColorToString(LEDColor color) {
    switch (color) {
        case LED_RED: return "RED";
        case LED_YELLOW: return "YELLOW";
        case LED_GREEN: return "GREEN";
        default: return "OFF";
    }
}

String blinkPatternToString(BlinkPattern pattern) {
    switch (pattern) {
        case BLINK_SOLID: return "SOLID";
        case BLINK_SLOW: return "SLOW";
        case BLINK_FAST: return "FAST";
        case BLINK_PULSE: return "PULSE";
        default: return "OFF";
    }
}

String buzzerPatternToString(BuzzerPattern pattern) {
    switch (pattern) {
        case BUZZER_CONTINUOUS: return "CONTINUOUS";
        case BUZZER_INTERMITTENT: return "INTERMITTENT";
        case BUZZER_EMERGENCY: return "EMERGENCY";
        case BUZZER_SINGLE_BEEP: return "SINGLE_BEEP";
        case BUZZER_DOUBLE_BEEP: return "DOUBLE_BEEP";
        default: return "OFF";
    }
}

String systemStatusToString(SystemStatus status) {
    switch (status) {
        case SYSTEM_READY: return "READY";
        case SYSTEM_ERROR: return "ERROR";
        case SYSTEM_EMERGENCY: return "EMERGENCY";
        case SYSTEM_OFFLINE: return "OFFLINE";
        default: return "INITIALIZING";
    }
}
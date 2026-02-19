/**
 * AlertController.h
 * 
 * Manages LED and buzzer alerts for the confined space monitoring system.
 * Provides visual and audio feedback based on entry decisions and system status.
 * Implements Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7 for local alerts.
 */

#ifndef ALERT_CONTROLLER_H
#define ALERT_CONTROLLER_H

#include <Arduino.h>
#include "config.h"
#include "DataTransmitter.h"

/**
 * LED colors for different alert states
 */
enum LEDColor {
    LED_OFF,
    LED_GREEN,     // Entry allowed
    LED_YELLOW,    // Entry caution
    LED_RED        // Entry denied / Emergency
};

/**
 * LED blink patterns
 */
enum BlinkPattern {
    BLINK_OFF,
    BLINK_SOLID,
    BLINK_SLOW,      // 1 Hz
    BLINK_FAST,      // 2 Hz
    BLINK_PULSE      // Breathing effect
};

/**
 * Buzzer patterns for audio alerts
 */
enum BuzzerPattern {
    BUZZER_OFF,
    BUZZER_SINGLE_BEEP,
    BUZZER_DOUBLE_BEEP,
    BUZZER_CONTINUOUS,
    BUZZER_INTERMITTENT,
    BUZZER_EMERGENCY     // Loud continuous for emergencies
};

/**
 * System status indicators
 */
enum SystemStatus {
    SYSTEM_INITIALIZING,
    SYSTEM_READY,
    SYSTEM_ERROR,
    SYSTEM_EMERGENCY,
    SYSTEM_OFFLINE
};

/**
 * Alert state structure
 */
struct AlertState {
    LEDColor led_color;
    BlinkPattern led_pattern;
    BuzzerPattern buzzer_pattern;
    unsigned long start_time;
    bool active;
    
    AlertState() {
        led_color = LED_OFF;
        led_pattern = BLINK_OFF;
        buzzer_pattern = BUZZER_OFF;
        start_time = 0;
        active = false;
    }
};

/**
 * AlertController class - manages all visual and audio alerts
 */
class AlertController {
private:
    // Hardware pin states
    bool red_led_state;
    bool yellow_led_state;
    bool green_led_state;
    bool buzzer_state;
    
    // Current alert configuration
    AlertState current_alert;
    EntryDecision last_entry_decision;
    SystemStatus system_status;
    
    // Timing for blink patterns
    unsigned long last_blink_time;
    unsigned long blink_interval;
    bool blink_state;
    
    // Emergency alert tracking
    bool emergency_active;
    unsigned long emergency_start_time;
    
    // Pattern timing configurations
    unsigned long slow_blink_interval;
    unsigned long fast_blink_interval;
    unsigned long pulse_cycle_time;
    
    // Internal methods
    void updateLEDOutputs();
    void updateBuzzerOutput();
    void handleBlinkPattern();
    void handleBuzzerPattern();
    
    void setLEDState(LEDColor color, bool state);
    void setBuzzerState(bool state);
    
    unsigned long getBlinkInterval(BlinkPattern pattern);
    unsigned long getBuzzerInterval(BuzzerPattern pattern);
    
public:
    AlertController();
    ~AlertController();
    
    // Initialization
    bool initialize();
    void testAllOutputs();
    
    // Main alert control methods (Requirements 4.1, 4.2, 4.3)
    void setEntryDecision(EntryDecision decision);
    void setSystemStatus(SystemStatus status);
    
    // Emergency alerts (Requirements 4.4, 4.5, 4.6)
    void activateEmergencyAlert();
    void deactivateEmergencyAlert();
    bool isEmergencyActive();
    
    // Cloud recovery handling (Requirement 4.7)
    void handleCloudRecovery();
    
    // Manual control methods
    void setLED(LEDColor color, BlinkPattern pattern);
    void setBuzzer(BuzzerPattern pattern);
    void setAlert(LEDColor led_color, BlinkPattern led_pattern, BuzzerPattern buzzer_pattern);
    
    // Update methods (called from main loop)
    void updateNormalAlerts();
    void updateEmergencyAlerts();
    void update(); // General update method
    
    // Status and diagnostics
    EntryDecision getLastEntryDecision();
    SystemStatus getSystemStatus();
    AlertState getCurrentAlert();
    void printAlertStatus();
    
    // Configuration
    void setBlinkIntervals(unsigned long slow_ms, unsigned long fast_ms);
    void setPulseCycleTime(unsigned long cycle_ms);
    void setEmergencyDuration(unsigned long duration_ms);
    
    // Hardware test methods
    bool testLEDs();
    bool testBuzzer();
    bool testAllHardware();
    
    // Power management
    void enterLowPowerMode();
    void exitLowPowerMode();
    void setLowPowerAlert();
    
    // Safety methods
    void forceEmergencyState();  // Override all other alerts
    void clearAllAlerts();
    void resetToSafeState();     // Default to DENIED state
};

/**
 * Utility functions for alert management
 */
String ledColorToString(LEDColor color);
String blinkPatternToString(BlinkPattern pattern);
String buzzerPatternToString(BuzzerPattern pattern);
String systemStatusToString(SystemStatus status);

// Hardware abstraction functions
void initializeLEDPins();
void initializeBuzzerPin();
void setRedLED(bool state);
void setYellowLED(bool state);
void setGreenLED(bool state);
void setBuzzerOutput(bool state);

#endif // ALERT_CONTROLLER_H
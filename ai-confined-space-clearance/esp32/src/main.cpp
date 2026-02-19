/**
 * AI-Based Confined Space Entry Clearance System - ESP32 Controller
 * 
 * This is the main entry point for the ESP32-CAM controller that handles:
 * - Real-time sensor data collection (7 environmental sensors)
 * - Cloud communication via MQTT/HTTP
 * - Local safety alerts (LED + buzzer)
 * - Emergency fail-safe rules when cloud connection is lost
 * 
 * Hardware: ESP32-CAM with environmental sensors
 * Framework: Arduino/ESP-IDF via PlatformIO
 * 
 * Safety-Critical System: Defaults to DENIED entry on any failure
 */

#include <Arduino.h>
#include <WiFi.h>
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <HTTPClient.h>
#include <esp_camera.h>
#include <Wire.h>
#include <Adafruit_BME280.h>
#include <Adafruit_Sensor.h>

// Project headers
#include "config.h"
#include "SensorManager.h"
#include "DataTransmitter.h"
#include "AlertController.h"
#include "EmergencyRules.h"

// Global objects
SensorManager sensorManager;
DataTransmitter dataTransmitter;
AlertController alertController;
EmergencyRules emergencyRules;

// System state
unsigned long lastSensorReading = 0;
unsigned long lastHeartbeat = 0;
bool systemInitialized = false;
bool emergencyMode = false;

// Function declarations
void setup();
void loop();
bool initializeSystem();
void handleSensorReading();
void handleEmergencyMode();
void handleNormalOperation();
void printSystemStatus();

/**
 * Arduino setup function - runs once at startup
 * Initializes all system components and performs safety checks
 */
void setup() {
    // Initialize serial communication for debugging
    Serial.begin(DEBUG_SERIAL_SPEED);
    Serial.println("\n=== AI Confined Space Entry Clearance System ===");
    Serial.println("ESP32 Controller Starting...");
    
    // Initialize system components
    systemInitialized = initializeSystem();
    
    if (!systemInitialized) {
        Serial.println("CRITICAL: System initialization failed!");
        Serial.println("Entering emergency mode - ENTRY DENIED");
        emergencyMode = true;
        alertController.activateEmergencyAlert();
    } else {
        Serial.println("System initialized successfully");
        alertController.setSystemStatus(SYSTEM_READY);
    }
    
    // Record startup time
    lastSensorReading = millis();
    lastHeartbeat = millis();
    
    Serial.println("Setup complete - entering main loop");
}

/**
 * Arduino main loop - runs continuously
 * Handles sensor readings, data transmission, and safety monitoring
 */
void loop() {
    unsigned long currentTime = millis();
    
    // Handle sensor readings every 2 seconds (Requirement 1.1)
    if (currentTime - lastSensorReading >= SENSOR_READ_INTERVAL_MS) {
        handleSensorReading();
        lastSensorReading = currentTime;
    }
    
    // System heartbeat and status monitoring
    if (currentTime - lastHeartbeat >= 10000) { // Every 10 seconds
        printSystemStatus();
        lastHeartbeat = currentTime;
    }
    
    // Handle emergency vs normal operation modes
    if (emergencyMode) {
        handleEmergencyMode();
    } else {
        handleNormalOperation();
    }
    
    // Small delay to prevent watchdog issues
    delay(10);
}

/**
 * Initialize all system components
 * Returns true if successful, false if any critical component fails
 */
bool initializeSystem() {
    Serial.println("Initializing system components...");
    
    // Initialize alert controller first (for emergency signaling)
    if (!alertController.initialize()) {
        Serial.println("ERROR: Alert controller initialization failed");
        return false;
    }
    
    // Initialize sensor manager
    if (!sensorManager.initialize()) {
        Serial.println("ERROR: Sensor manager initialization failed");
        return false;
    }
    
    // Initialize data transmitter (WiFi, MQTT, HTTP)
    if (!dataTransmitter.initialize()) {
        Serial.println("WARNING: Data transmitter initialization failed");
        Serial.println("System will operate in emergency mode");
        return true; // Continue in emergency mode
    }
    
    // Initialize emergency rules
    emergencyRules.initialize();
    
    Serial.println("All components initialized successfully");
    return true;
}

/**
 * Handle sensor reading cycle
 * Collects data from all sensors and processes it
 */
void handleSensorReading() {
    Serial.println("--- Sensor Reading Cycle ---");
    
    // Collect sensor data
    SensorReading reading = sensorManager.collectAllSensors();
    
    if (!reading.isValid()) {
        Serial.println("ERROR: Invalid sensor reading - entering emergency mode");
        emergencyMode = true;
        alertController.activateEmergencyAlert();
        return;
    }
    
    // Check emergency rules first (local safety)
    if (emergencyRules.evaluate(reading)) {
        Serial.println("EMERGENCY: Safety thresholds exceeded!");
        emergencyMode = true;
        alertController.activateEmergencyAlert();
        return;
    }
    
    // If not in emergency mode, try to transmit to cloud
    if (!emergencyMode) {
        bool transmitted = dataTransmitter.sendToCloud(reading);
        
        if (transmitted) {
            // Wait for entry decision from cloud
            EntryDecision decision = dataTransmitter.receiveDecision();
            alertController.setEntryDecision(decision);
        } else {
            // Cloud communication failed - enter emergency mode
            Serial.println("Cloud communication failed - entering emergency mode");
            emergencyMode = true;
            alertController.activateEmergencyAlert();
        }
    }
}

/**
 * Handle emergency mode operation
 * Uses local rules only, no cloud communication
 */
void handleEmergencyMode() {
    // In emergency mode, continuously monitor for cloud recovery
    if (dataTransmitter.isCloudConnected()) {
        Serial.println("Cloud connection restored - exiting emergency mode");
        emergencyMode = false;
        alertController.setSystemStatus(SYSTEM_READY);
    }
    
    // Keep emergency alerts active
    alertController.updateEmergencyAlerts();
}

/**
 * Handle normal operation mode
 * Cloud communication is available
 */
void handleNormalOperation() {
    // Monitor cloud connection status
    if (!dataTransmitter.isCloudConnected()) {
        Serial.println("Cloud connection lost - entering emergency mode");
        emergencyMode = true;
        alertController.activateEmergencyAlert();
    }
    
    // Update normal operation alerts
    alertController.updateNormalAlerts();
}

/**
 * Print system status for debugging and monitoring
 */
void printSystemStatus() {
    Serial.println("\n=== System Status ===");
    Serial.printf("Uptime: %lu ms\n", millis());
    Serial.printf("Emergency Mode: %s\n", emergencyMode ? "YES" : "NO");
    Serial.printf("Cloud Connected: %s\n", dataTransmitter.isCloudConnected() ? "YES" : "NO");
    Serial.printf("Free Heap: %d bytes\n", ESP.getFreeHeap());
    Serial.printf("WiFi RSSI: %d dBm\n", WiFi.RSSI());
    
    // Sensor status
    sensorManager.printSensorStatus();
    
    Serial.println("====================\n");
}
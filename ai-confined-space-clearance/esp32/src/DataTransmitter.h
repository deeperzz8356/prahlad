/**
 * DataTransmitter.h
 * 
 * Handles all cloud communication for the confined space monitoring system.
 * Supports both MQTT and HTTP protocols with automatic failover and retry logic.
 * Implements Requirements 2.1, 2.2, 2.3, 2.4 for reliable data transmission.
 */

#ifndef DATA_TRANSMITTER_H
#define DATA_TRANSMITTER_H

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <WiFiClientSecure.h>
#include "config.h"
#include "SensorManager.h"

/**
 * Entry decision received from cloud AI backend
 */
enum EntryDecision {
    ENTRY_ALLOWED,    // Green - Safe to enter (Risk 0-30)
    ENTRY_CAUTION,    // Yellow - Caution required (Risk 31-70)  
    ENTRY_DENIED,     // Red - Entry prohibited (Risk 71-100)
    ENTRY_UNKNOWN     // Default/error state
};

/**
 * Communication protocol options
 */
enum CommProtocol {
    PROTOCOL_HTTP,
    PROTOCOL_MQTT,
    PROTOCOL_AUTO    // Automatic selection
};

/**
 * Connection status tracking
 */
enum ConnectionStatus {
    CONN_DISCONNECTED,
    CONN_CONNECTING,
    CONN_CONNECTED,
    CONN_ERROR
};

/**
 * Risk assessment response from cloud
 */
struct RiskAssessment {
    int risk_score;              // 0-100
    EntryDecision entry_decision;
    float confidence;            // 0.0-1.0
    String contributing_factors;
    unsigned long timestamp;
    int processing_time_ms;
    bool valid;
    
    RiskAssessment() {
        risk_score = 100;  // Default to highest risk
        entry_decision = ENTRY_DENIED;
        confidence = 0.0;
        contributing_factors = "";
        timestamp = 0;
        processing_time_ms = 0;
        valid = false;
    }
};

/**
 * DataTransmitter class - handles all cloud communication
 */
class DataTransmitter {
private:
    // Network clients
    WiFiClient wifi_client;
    WiFiClientSecure secure_client;
    PubSubClient mqtt_client;
    HTTPClient http_client;
    
    // Connection state
    ConnectionStatus wifi_status;
    ConnectionStatus cloud_status;
    CommProtocol active_protocol;
    
    // Retry logic
    int retry_count;
    unsigned long last_retry_time;
    unsigned long retry_delay;
    
    // Performance tracking
    unsigned long last_transmission_time;
    unsigned long last_response_time;
    int successful_transmissions;
    int failed_transmissions;
    
    // Internal methods
    bool connectWiFi();
    bool connectMQTT();
    bool connectHTTP();
    
    bool sendViaMQTT(const SensorReading &reading);
    bool sendViaHTTP(const SensorReading &reading);
    
    RiskAssessment receiveViaMQTT();
    RiskAssessment receiveViaHTTP();
    
    void handleRetryLogic();
    void resetRetryCounter();
    bool shouldRetry();
    
    // MQTT callbacks
    static void mqttCallback(char* topic, byte* payload, unsigned int length);
    void processMQTTMessage(const String &topic, const String &payload);
    
    // JSON processing
    String sensorReadingToJson(const SensorReading &reading);
    RiskAssessment parseRiskAssessment(const String &json);
    
public:
    DataTransmitter();
    ~DataTransmitter();
    
    // Initialization and setup
    bool initialize();
    void setProtocol(CommProtocol protocol);
    
    // Main communication methods (Requirements 2.1, 2.2)
    bool sendToCloud(const SensorReading &reading);
    EntryDecision receiveDecision();
    RiskAssessment getLastAssessment();
    
    // Connection management (Requirement 2.3)
    bool isCloudConnected();
    bool isWiFiConnected();
    void reconnect();
    void disconnect();
    
    // Performance and monitoring
    unsigned long getLastTransmissionTime();
    unsigned long getLastResponseTime();
    float getSuccessRate();
    void printConnectionStatus();
    
    // Configuration
    void updateBackendURL(const String &url);
    void updateMQTTBroker(const String &broker, int port);
    void setCredentials(const String &username, const String &password);
    
    // Health check (Requirement 2.4)
    bool performHealthCheck();
    bool testConnectivity();
    
    // Retry management (Requirement 2.2)
    void setRetryParameters(int max_attempts, unsigned long base_delay);
    int getRetryCount();
    void forceRetry();
    
    // Security
    void enableTLS(bool enable);
    void setCertificate(const char* cert);
    
    // Static instance for MQTT callbacks
    static DataTransmitter* instance;
};

/**
 * Utility functions for entry decision handling
 */
String entryDecisionToString(EntryDecision decision);
EntryDecision stringToEntryDecision(const String &str);
const char* getEntryDecisionColor(EntryDecision decision);

#endif // DATA_TRANSMITTER_H
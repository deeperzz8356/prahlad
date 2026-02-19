/**
 * DataTransmitter.cpp
 * 
 * Implementation of cloud communication for the confined space monitoring system.
 * Handles WiFi, MQTT, and HTTP communication with retry logic and failover.
 */

#include "DataTransmitter.h"

// Static instance for MQTT callbacks
DataTransmitter* DataTransmitter::instance = nullptr;

/**
 * Constructor
 */
DataTransmitter::DataTransmitter() : mqtt_client(wifi_client) {
    instance = this;
    
    wifi_status = CONN_DISCONNECTED;
    cloud_status = CONN_DISCONNECTED;
    active_protocol = PROTOCOL_AUTO;
    
    retry_count = 0;
    last_retry_time = 0;
    retry_delay = RETRY_DELAY_BASE_MS;
    
    last_transmission_time = 0;
    last_response_time = 0;
    successful_transmissions = 0;
    failed_transmissions = 0;
}

/**
 * Destructor
 */
DataTransmitter::~DataTransmitter() {
    disconnect();
    instance = nullptr;
}

/**
 * Initialize communication systems
 */
bool DataTransmitter::initialize() {
    Serial.println("Initializing DataTransmitter...");
    
    // Connect to WiFi first
    if (!connectWiFi()) {
        Serial.println("ERROR: WiFi connection failed");
        return false;
    }
    
    // Try to connect to cloud services
    bool mqtt_connected = connectMQTT();
    bool http_available = connectHTTP();
    
    if (mqtt_connected) {
        active_protocol = PROTOCOL_MQTT;
        cloud_status = CONN_CONNECTED;
        Serial.println("Using MQTT protocol for cloud communication");
    } else if (http_available) {
        active_protocol = PROTOCOL_HTTP;
        cloud_status = CONN_CONNECTED;
        Serial.println("Using HTTP protocol for cloud communication");
    } else {
        Serial.println("WARNING: No cloud communication available");
        cloud_status = CONN_ERROR;
        return false;
    }
    
    Serial.println("DataTransmitter initialized successfully");
    return true;
}

/**
 * Connect to WiFi network
 */
bool DataTransmitter::connectWiFi() {
    Serial.printf("Connecting to WiFi: %s\n", WIFI_SSID);
    
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    wifi_status = CONN_CONNECTING;
    
    unsigned long start_time = millis();
    while (WiFi.status() != WL_CONNECTED && 
           (millis() - start_time) < WIFI_TIMEOUT_MS) {
        delay(500);
        Serial.print(".");
    }
    
    if (WiFi.status() == WL_CONNECTED) {
        wifi_status = CONN_CONNECTED;
        Serial.printf("\nWiFi connected! IP: %s\n", WiFi.localIP().toString().c_str());
        Serial.printf("Signal strength: %d dBm\n", WiFi.RSSI());
        return true;
    } else {
        wifi_status = CONN_ERROR;
        Serial.println("\nWiFi connection failed!");
        return false;
    }
}

/**
 * Connect to MQTT broker
 */
bool DataTransmitter::connectMQTT() {
    if (wifi_status != CONN_CONNECTED) {
        return false;
    }
    
    Serial.printf("Connecting to MQTT broker: %s:%d\n", MQTT_BROKER, MQTT_PORT);
    
    mqtt_client.setServer(MQTT_BROKER, MQTT_PORT);
    mqtt_client.setCallback(mqttCallback);
    
    // Generate unique client ID
    String client_id = String(DEVICE_ID) + "_" + String(random(0xffff), HEX);
    
    bool connected = false;
    if (strlen(MQTT_USERNAME) > 0) {
        connected = mqtt_client.connect(client_id.c_str(), MQTT_USERNAME, MQTT_PASSWORD);
    } else {
        connected = mqtt_client.connect(client_id.c_str());
    }
    
    if (connected) {
        Serial.println("MQTT connected successfully");
        
        // Subscribe to entry decision topic
        mqtt_client.subscribe(MQTT_TOPIC_ENTRY_DECISION);
        Serial.printf("Subscribed to: %s\n", MQTT_TOPIC_ENTRY_DECISION);
        
        return true;
    } else {
        Serial.printf("MQTT connection failed, rc=%d\n", mqtt_client.state());
        return false;
    }
}

/**
 * Initialize HTTP client
 */
bool DataTransmitter::connectHTTP() {
    if (wifi_status != CONN_CONNECTED) {
        return false;
    }
    
    Serial.printf("Initializing HTTP client for: %s\n", BACKEND_URL);
    
    // Test connectivity with health check
    return performHealthCheck();
}

/**
 * Send sensor data to cloud (Requirements 2.1, 2.2)
 */
bool DataTransmitter::sendToCloud(const SensorReading &reading) {
    if (wifi_status != CONN_CONNECTED) {
        Serial.println("ERROR: WiFi not connected");
        return false;
    }
    
    unsigned long start_time = millis();
    bool success = false;
    
    // Try current protocol first
    if (active_protocol == PROTOCOL_MQTT) {
        success = sendViaMQTT(reading);
    } else if (active_protocol == PROTOCOL_HTTP) {
        success = sendViaHTTP(reading);
    }
    
    // If failed, try alternative protocol
    if (!success && active_protocol != PROTOCOL_AUTO) {
        Serial.println("Primary protocol failed, trying alternative...");
        
        if (active_protocol == PROTOCOL_MQTT) {
            success = sendViaHTTP(reading);
            if (success) active_protocol = PROTOCOL_HTTP;
        } else {
            success = sendViaMQTT(reading);
            if (success) active_protocol = PROTOCOL_MQTT;
        }
    }
    
    // Update statistics
    last_transmission_time = millis() - start_time;
    
    if (success) {
        successful_transmissions++;
        resetRetryCounter();
        cloud_status = CONN_CONNECTED;
    } else {
        failed_transmissions++;
        handleRetryLogic();
    }
    
    return success;
}

/**
 * Send data via MQTT
 */
bool DataTransmitter::sendViaMQTT(const SensorReading &reading) {
    if (!mqtt_client.connected()) {
        if (!connectMQTT()) {
            return false;
        }
    }
    
    String json_data = reading.toJson();
    
    bool published = mqtt_client.publish(MQTT_TOPIC_SENSOR_DATA, json_data.c_str());
    
    if (published) {
        Serial.println("Data sent via MQTT successfully");
    } else {
        Serial.println("MQTT publish failed");
    }
    
    return published;
}

/**
 * Send data via HTTP
 */
bool DataTransmitter::sendViaHTTP(const SensorReading &reading) {
    http_client.begin(String(BACKEND_URL) + API_ENDPOINT);
    http_client.addHeader("Content-Type", "application/json");
    http_client.setTimeout(HTTP_TIMEOUT_MS);
    
    String json_data = reading.toJson();
    
    int response_code = http_client.POST(json_data);
    
    if (response_code == 200) {
        Serial.println("Data sent via HTTP successfully");
        http_client.end();
        return true;
    } else {
        Serial.printf("HTTP POST failed, code: %d\n", response_code);
        http_client.end();
        return false;
    }
}

/**
 * Receive entry decision from cloud
 */
EntryDecision DataTransmitter::receiveDecision() {
    unsigned long start_time = millis();
    
    // Wait for response (up to 1 second for AI processing)
    while ((millis() - start_time) < 1000) {
        if (active_protocol == PROTOCOL_MQTT) {
            mqtt_client.loop(); // Process MQTT messages
        }
        
        // Check if we received a decision
        RiskAssessment assessment = getLastAssessment();
        if (assessment.valid && (assessment.timestamp > start_time)) {
            last_response_time = millis() - start_time;
            return assessment.entry_decision;
        }
        
        delay(10);
    }
    
    // Timeout - return unknown (will trigger emergency rules)
    Serial.println("WARNING: No response from cloud within timeout");
    return ENTRY_UNKNOWN;
}

/**
 * MQTT callback for incoming messages
 */
void DataTransmitter::mqttCallback(char* topic, byte* payload, unsigned int length) {
    if (instance) {
        String topic_str = String(topic);
        String payload_str = "";
        
        for (unsigned int i = 0; i < length; i++) {
            payload_str += (char)payload[i];
        }
        
        instance->processMQTTMessage(topic_str, payload_str);
    }
}

/**
 * Process received MQTT message
 */
void DataTransmitter::processMQTTMessage(const String &topic, const String &payload) {
    if (topic == MQTT_TOPIC_ENTRY_DECISION) {
        // Parse risk assessment from JSON
        // This would store the result for getLastAssessment()
        Serial.printf("Received entry decision: %s\n", payload.c_str());
    }
}

/**
 * Check if cloud is connected
 */
bool DataTransmitter::isCloudConnected() {
    if (wifi_status != CONN_CONNECTED) {
        return false;
    }
    
    if (active_protocol == PROTOCOL_MQTT) {
        return mqtt_client.connected();
    } else if (active_protocol == PROTOCOL_HTTP) {
        return performHealthCheck();
    }
    
    return false;
}

/**
 * Check WiFi connection status
 */
bool DataTransmitter::isWiFiConnected() {
    return WiFi.status() == WL_CONNECTED;
}

/**
 * Perform health check with backend
 */
bool DataTransmitter::performHealthCheck() {
    if (wifi_status != CONN_CONNECTED) {
        return false;
    }
    
    http_client.begin(String(BACKEND_URL) + HEALTH_ENDPOINT);
    http_client.setTimeout(2000); // 2 second timeout for health check
    
    int response_code = http_client.GET();
    http_client.end();
    
    return (response_code == 200);
}

/**
 * Handle retry logic with exponential backoff (Requirement 2.2)
 */
void DataTransmitter::handleRetryLogic() {
    retry_count++;
    
    if (retry_count <= RETRY_ATTEMPTS) {
        retry_delay = RETRY_DELAY_BASE_MS * (1 << (retry_count - 1)); // Exponential backoff
        last_retry_time = millis();
        
        Serial.printf("Retry %d/%d scheduled in %lu ms\n", 
                      retry_count, RETRY_ATTEMPTS, retry_delay);
    } else {
        Serial.println("Max retry attempts reached - entering emergency mode");
        cloud_status = CONN_ERROR;
    }
}

/**
 * Reset retry counter after successful transmission
 */
void DataTransmitter::resetRetryCounter() {
    retry_count = 0;
    retry_delay = RETRY_DELAY_BASE_MS;
}

/**
 * Get transmission success rate
 */
float DataTransmitter::getSuccessRate() {
    int total = successful_transmissions + failed_transmissions;
    if (total == 0) return 0.0;
    
    return (float)successful_transmissions / total * 100.0;
}

/**
 * Print connection status for debugging
 */
void DataTransmitter::printConnectionStatus() {
    Serial.println("--- Connection Status ---");
    Serial.printf("WiFi: %s (RSSI: %d dBm)\n", 
                  isWiFiConnected() ? "Connected" : "Disconnected", WiFi.RSSI());
    Serial.printf("Cloud: %s (Protocol: %s)\n",
                  isCloudConnected() ? "Connected" : "Disconnected",
                  active_protocol == PROTOCOL_MQTT ? "MQTT" : "HTTP");
    Serial.printf("Success Rate: %.1f%% (%d/%d)\n",
                  getSuccessRate(), successful_transmissions, 
                  successful_transmissions + failed_transmissions);
    Serial.printf("Last Transmission: %lu ms\n", last_transmission_time);
    Serial.printf("Last Response: %lu ms\n", last_response_time);
}

/**
 * Placeholder for getLastAssessment - would store received assessments
 */
RiskAssessment DataTransmitter::getLastAssessment() {
    // TODO: Implement storage and retrieval of last risk assessment
    RiskAssessment assessment;
    return assessment;
}

/**
 * Utility function to convert entry decision to string
 */
String entryDecisionToString(EntryDecision decision) {
    switch (decision) {
        case ENTRY_ALLOWED: return "ALLOWED";
        case ENTRY_CAUTION: return "CAUTION";
        case ENTRY_DENIED: return "DENIED";
        default: return "UNKNOWN";
    }
}

/**
 * Utility function to convert string to entry decision
 */
EntryDecision stringToEntryDecision(const String &str) {
    if (str == "ALLOWED") return ENTRY_ALLOWED;
    if (str == "CAUTION") return ENTRY_CAUTION;
    if (str == "DENIED") return ENTRY_DENIED;
    return ENTRY_UNKNOWN;
}
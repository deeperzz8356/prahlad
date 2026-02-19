# Design Document: AI-Based Confined Space Entry Clearance System

## Overview

The AI-Based Confined Space Entry Clearance System is a distributed IoT architecture that combines edge computing (ESP32), cloud-based machine learning, and real-time web interfaces to provide rapid safety assessments for confined space entry. The system processes environmental sensor data through AI models to generate entry decisions within 2 seconds, replacing lengthy manual inspections while maintaining fail-safe operation.

The architecture follows a three-tier approach:
- **Edge Tier**: ESP32 microcontrollers with sensors and local safety controls
- **Cloud Tier**: FastAPI backend with ML models and MongoDB storage
- **Presentation Tier**: React.js dashboard with real-time updates

## Architecture

```mermaid
graph TB
    subgraph "Edge Tier (On-Site)"
        ESP32[ESP32-CAM Controller]
        Sensors[7 Environmental Sensors]
        Alerts[LED + Buzzer Alerts]
        
        Sensors --> ESP32
        ESP32 --> Alerts
    end
    
    subgraph "Cloud Tier (AWS/Azure)"
        API[FastAPI Backend]
        ML[ML Risk Assessment Engine]
        DB[(MongoDB Database)]
        
        API --> ML
        API --> DB
    end
    
    subgraph "Presentation Tier"
        Dashboard[React.js Dashboard]
        Mobile[Mobile Interface]
        
        Dashboard --> Mobile
    end
    
    ESP32 -.->|MQTT/HTTP| API
    API -.->|WebSocket| Dashboard
    
    subgraph "Emergency Fallback"
        LocalRules[Local Safety Rules]
        ESP32 --> LocalRules
    end
```

The system implements a hybrid cloud-edge architecture where critical safety decisions can be made locally if cloud connectivity fails, ensuring worker safety is never compromised by network issues.

## Components and Interfaces

### ESP32 Edge Controller

**Purpose**: Real-time sensor data collection and local safety control

**Core Components**:
- **SensorManager**: Orchestrates reading from all 7 sensors every 2 seconds
- **DataTransmitter**: Handles MQTT/HTTP communication with cloud backend
- **AlertController**: Manages LED and buzzer outputs based on entry decisions
- **EmergencyRules**: Local fail-safe logic when cloud connection is lost

**Key Interfaces**:
```cpp
class SensorManager {
    SensorReading collectAllSensors();
    bool validateSensorHealth();
    void calibrateSensor(SensorType type);
};

class DataTransmitter {
    bool sendToCloud(SensorReading data);
    EntryDecision receiveDecision();
    bool isCloudConnected();
};

class AlertController {
    void setLED(LEDColor color, BlinkPattern pattern);
    void setBuzzer(BuzzerPattern pattern);
    void activateEmergencyAlert();
};
```

**Sensor Integration**:
- MQ-4 (CH₄): Analog reading with ppm conversion
- MQ-136 (H₂S): Analog reading with ppm conversion  
- MQ-7 (CO): Analog reading with ppm conversion
- Electrochemical O₂: Analog reading with percentage conversion
- BME280: I2C communication for temperature, humidity, pressure
- Ultrasonic: Digital pulse measurement for water level
- Camera: Image capture with basic preprocessing

### Cloud AI Backend

**Purpose**: Machine learning risk assessment and data management

**Core Components**:
- **RiskAssessmentEngine**: ML model for processing sensor data and calculating risk scores
- **DecisionMaker**: Converts risk scores to entry decisions (ALLOWED/CAUTION/DENIED)
- **DataProcessor**: Validates and preprocesses incoming sensor data
- **HistoricalAnalyzer**: Trend analysis and pattern detection

**API Endpoints**:
```python
@app.post("/api/v1/assess-risk")
async def assess_risk(sensor_data: SensorReading) -> RiskAssessment

@app.get("/api/v1/historical/{location_id}")
async def get_historical_data(location_id: str, timeframe: str) -> HistoricalData

@app.post("/api/v1/calibration")
async def update_calibration(calibration_data: CalibrationData) -> CalibrationResponse

@app.get("/api/v1/health")
async def health_check() -> SystemHealth
```

**Machine Learning Pipeline**:
- **Feature Engineering**: Normalize sensor values, calculate derived features (gas ratios, trend analysis)
- **Model Architecture**: Ensemble of Random Forest and Neural Network for robust predictions
- **Training Data**: Historical sensor data labeled with expert safety assessments
- **Model Validation**: Cross-validation with 90%+ accuracy requirement
- **Inference**: Real-time prediction with confidence scoring

### Web Dashboard

**Purpose**: Real-time monitoring and historical analysis interface

**Core Components**:
- **SensorDisplay**: Real-time sensor value visualization with color-coded thresholds
- **RiskMeter**: Circular gauge showing current risk score (0-100)
- **AlertPanel**: Entry decision display with prominent visual indicators
- **HistoricalCharts**: Time-series charts for trend analysis
- **LocationManager**: Multi-site monitoring and management

**Real-time Updates**:
- WebSocket connection for sub-second data updates
- Automatic reconnection with exponential backoff
- Offline indicator when connection is lost
- Local caching for smooth user experience

## Data Models

### Sensor Reading Model
```python
class SensorReading:
    timestamp: datetime
    location_id: str
    methane_ppm: float
    hydrogen_sulfide_ppm: float
    carbon_monoxide_ppm: float
    oxygen_percent: float
    temperature_celsius: float
    humidity_percent: float
    pressure_hpa: float
    water_level_cm: float
    image_analysis: Optional[ImageAnalysis]
    
    def validate(self) -> bool:
        # Validate sensor ranges and data integrity
        pass
```

### Risk Assessment Model
```python
class RiskAssessment:
    risk_score: int  # 0-100
    entry_decision: EntryDecision  # ALLOWED/CAUTION/DENIED
    confidence: float  # 0.0-1.0
    contributing_factors: List[str]
    timestamp: datetime
    processing_time_ms: int
    
    def to_esp32_response(self) -> dict:
        # Format for ESP32 consumption
        pass
```

### Emergency Rules Model
```python
class EmergencyRules:
    methane_threshold: float = 5000.0  # ppm
    h2s_threshold: float = 100.0       # ppm
    oxygen_min_threshold: float = 19.5  # percent
    
    def evaluate(self, reading: SensorReading) -> bool:
        # Return True if emergency conditions detected
        return (reading.methane_ppm > self.methane_threshold or
                reading.hydrogen_sulfide_ppm > self.h2s_threshold or
                reading.oxygen_percent < self.oxygen_min_threshold)
```

### Historical Data Model
```python
class HistoricalRecord:
    id: ObjectId
    sensor_reading: SensorReading
    risk_assessment: RiskAssessment
    location_metadata: LocationInfo
    system_status: SystemStatus
    
    # Indexes for efficient querying
    # - timestamp (for time-range queries)
    # - location_id (for site-specific data)
    # - entry_decision (for decision analysis)
```

Now I need to use the prework tool to analyze the acceptance criteria before writing the Correctness Properties section.

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the requirements analysis, the following correctness properties ensure the system operates safely and reliably:

### Property 1: Sensor Reading Timing Consistency
*For any* system startup and operational period, sensor readings should occur at exactly 2-second intervals with timing variance not exceeding 100ms
**Validates: Requirements 1.1**

### Property 2: JSON Data Format Integrity
*For any* sensor reading collection, the formatted JSON output should contain all required fields (timestamp, location_id, all sensor values) with valid data types and no missing values
**Validates: Requirements 1.2**

### Property 3: Sensor Value Range and Precision Validation
*For any* sensor reading, gas sensor values should be within physically possible ranges (0-50000 ppm), oxygen values should have 0.1% precision (19.0%, 19.1%, etc.), and environmental sensors should have appropriate precision for safety assessment
**Validates: Requirements 1.3, 1.4, 1.5**

### Property 4: Data Transmission Timing
*For any* sensor data collection, transmission to the AI backend should complete within 500 milliseconds or trigger the retry mechanism
**Validates: Requirements 2.1**

### Property 5: Transmission Retry Behavior
*For any* failed cloud transmission, the system should retry exactly 3 times with exponential backoff (1s, 2s, 4s intervals) before activating emergency rules
**Validates: Requirements 2.2**

### Property 6: Emergency Rules Activation
*For any* cloud connection loss or emergency threshold violation (CH₄ > 5000 ppm OR H₂S > 100 ppm OR O₂ < 19.5%), emergency rules should activate immediately and force red LED with continuous buzzer
**Validates: Requirements 2.3, 4.4, 4.5, 4.6**

### Property 7: AI Processing Performance
*For any* received sensor data, the AI backend should complete risk assessment processing within 1 second and generate a risk score between 0-100
**Validates: Requirements 3.1, 3.2**

### Property 8: Risk Score to Decision Mapping
*For any* calculated risk score, the entry decision should map correctly: 0-30 → ALLOWED (green), 31-70 → CAUTION (yellow), 71-100 → DENIED (red)
**Validates: Requirements 3.3, 3.4, 3.5**

### Property 9: Low Confidence Safety Fallback
*For any* AI model prediction with confidence below 90%, the system should default to DENIED status regardless of the calculated risk score
**Validates: Requirements 3.6**

### Property 10: Highest Risk Selection
*For any* conflicting sensor readings indicating different risk levels, the AI backend should always select and act upon the highest risk determination
**Validates: Requirements 3.7**

### Property 11: Alert Control Consistency
*For any* entry decision received by the ESP32, the LED and buzzer should be set correctly: ALLOWED → solid green LED, CAUTION → flashing yellow LED, DENIED → solid red LED + buzzer activation
**Validates: Requirements 4.1, 4.2, 4.3**

### Property 12: Cloud Recovery Behavior
*For any* cloud connection restoration after emergency rules activation, the system should resume normal AI-based decision making and deactivate local emergency alerts
**Validates: Requirements 4.7**

### Property 13: Dashboard Real-time Updates
*For any* new sensor data arrival, the dashboard should update all display elements (risk meter, entry status, sensor values) within 3 seconds with correct color coding based on safety thresholds
**Validates: Requirements 5.1, 5.2, 5.3**

### Property 14: Responsive Design Functionality
*For any* mobile device access to the dashboard, all functionality should remain available and properly formatted across different screen sizes
**Validates: Requirements 5.4**

### Property 15: Comprehensive Data Logging
*For any* system operation (sensor readings, entry decisions, emergency activations, errors), complete information should be logged to MongoDB with accurate timestamps, and all required fields should be present
**Validates: Requirements 6.1, 6.2, 6.3, 6.6**

### Property 16: End-to-End Performance
*For any* complete sensor-to-decision cycle, the total processing time from sensor reading to ESP32 receiving the entry decision should not exceed 2 seconds
**Validates: Requirements 7.1**

### Property 17: Database Query Performance
*For any* real-time database query, the response time should not exceed 100 milliseconds
**Validates: Requirements 7.3**

### Property 18: Configuration Change Logging
*For any* system configuration modification (thresholds, calibration, emergency rules), the change should be logged with user identification, timestamp, old value, and new value
**Validates: Requirements 8.3, 8.4**

### Property 19: Authentication and Authorization Enforcement
*For any* dashboard access or configuration change attempt, proper authentication should be required and role-based permissions should be enforced before allowing access
**Validates: Requirements 9.1, 9.2**

### Property 20: Communication Security
*For any* data transmission between system components, encrypted protocols (TLS/SSL) should be used and authentication tokens should be validated
**Validates: Requirements 9.3, 9.4**

### Property 21: API Response Format Consistency
*For any* external system requesting data through REST API endpoints, responses should follow standardized JSON formats with consistent field names and data types
**Validates: Requirements 10.1**

### Property 22: Multi-channel Notification Delivery
*For any* safety alert or system notification, messages should be delivered through all configured channels (email, SMS, webhook) with proper formatting and timestamps
**Validates: Requirements 10.3**

## Error Handling

The system implements comprehensive error handling across all tiers:

### Edge Tier Error Handling
- **Sensor Failures**: Individual sensor health monitoring with graceful degradation
- **Communication Failures**: Automatic retry with exponential backoff, emergency rules activation
- **Power Failures**: Battery backup for critical alerts, graceful shutdown procedures
- **Memory Issues**: Circular buffer management, memory leak prevention

### Cloud Tier Error Handling
- **ML Model Failures**: Fallback to rule-based assessment, confidence scoring
- **Database Failures**: Connection pooling, automatic failover, data queuing
- **API Failures**: Circuit breaker pattern, rate limiting, graceful degradation
- **Scaling Issues**: Auto-scaling triggers, load balancing, resource monitoring

### Presentation Tier Error Handling
- **Network Failures**: Offline mode, cached data display, automatic reconnection
- **Browser Compatibility**: Progressive enhancement, fallback interfaces
- **Data Loading Failures**: Error messages, retry mechanisms, partial data display

### Safety-Critical Error Handling
- **Unknown States**: Default to DENIED entry decision
- **Conflicting Data**: Use most restrictive safety determination
- **System Failures**: Activate local emergency rules immediately
- **Communication Loss**: Maintain last known safe state until recovery

## Testing Strategy

The system requires a dual testing approach combining unit tests for specific scenarios and property-based tests for comprehensive validation:

### Unit Testing Focus
- **Specific Examples**: Test known sensor value combinations and expected outcomes
- **Edge Cases**: Test boundary conditions (exactly 5000 ppm CH₄, exactly 19.5% O₂)
- **Error Conditions**: Test sensor failures, network timeouts, invalid data
- **Integration Points**: Test ESP32-to-cloud communication, database connections
- **User Interface**: Test dashboard functionality, mobile responsiveness

### Property-Based Testing Configuration
- **Testing Library**: Use Hypothesis (Python) for backend, fast-check (TypeScript) for frontend
- **Test Iterations**: Minimum 100 iterations per property test to ensure statistical confidence
- **Data Generation**: Custom generators for realistic sensor data ranges and patterns
- **Shrinking**: Automatic test case minimization when failures are found
- **Regression Testing**: Maintain failing examples as regression test cases

### Property Test Implementation Requirements
Each correctness property must be implemented as a property-based test with:
- **Test Tag Format**: `# Feature: ai-confined-space-clearance, Property {number}: {property_text}`
- **Generator Configuration**: Realistic sensor value ranges, timing constraints
- **Assertion Validation**: Clear pass/fail criteria matching the property statement
- **Performance Monitoring**: Track test execution time and resource usage

### Safety Testing Requirements
- **Fail-Safe Validation**: Verify system defaults to safe state under all error conditions
- **Emergency Response**: Test all emergency rule triggers and alert mechanisms
- **Performance Under Load**: Validate 2-second response time under various load conditions
- **Security Testing**: Penetration testing, authentication bypass attempts, data encryption validation

### Continuous Integration
- **Automated Testing**: All tests run on every code commit
- **Performance Benchmarks**: Track system performance metrics over time
- **Safety Compliance**: Automated checks against safety standards and regulations
- **Deployment Gates**: Tests must pass before production deployment
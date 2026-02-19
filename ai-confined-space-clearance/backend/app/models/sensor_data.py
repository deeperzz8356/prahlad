"""
Sensor data models for the AI-Based Confined Space Entry Clearance System.

This module defines the data models for sensor readings collected from
ESP32 controllers, including validation and processing logic.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from enum import Enum

from beanie import Document
from pydantic import BaseModel, Field, field_validator
import structlog

logger = structlog.get_logger(__name__)


class SensorType(str, Enum):
    """Enumeration of supported sensor types."""
    METHANE = "methane"
    HYDROGEN_SULFIDE = "hydrogen_sulfide"
    CARBON_MONOXIDE = "carbon_monoxide"
    OXYGEN = "oxygen"
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    PRESSURE = "pressure"
    WATER_LEVEL = "water_level"
    CAMERA = "camera"


class ImageAnalysis(BaseModel):
    """
    Image analysis results from camera sensor.
    
    This model contains the results of basic image processing
    performed on the ESP32 or cloud-based analysis.
    """
    
    image_id: str = Field(..., description="Unique identifier for the image")
    timestamp: datetime = Field(..., description="When the image was captured")
    analysis_type: str = Field(default="basic", description="Type of analysis performed")
    visibility_score: Optional[float] = Field(
        None, 
        ge=0.0, 
        le=1.0, 
        description="Visibility score (0.0 = poor, 1.0 = excellent)"
    )
    detected_objects: List[str] = Field(
        default_factory=list,
        description="List of detected objects in the image"
    )
    anomalies_detected: bool = Field(
        default=False,
        description="Whether any visual anomalies were detected"
    )
    confidence_score: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Confidence in the analysis results"
    )
    processing_time_ms: Optional[int] = Field(
        None,
        description="Time taken to process the image in milliseconds"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the image analysis"
    )


class SensorReading(Document):
    """
    Sensor reading document stored in MongoDB.
    
    This model represents a complete set of sensor readings from
    an ESP32 controller at a specific point in time.
    """
    
    # Identification and timing
    timestamp: datetime = Field(..., description="When the reading was taken")
    location_id: str = Field(..., description="Unique identifier for the location")
    device_id: Optional[str] = Field(None, description="ESP32 device identifier")
    
    # Gas sensor readings (in ppm - parts per million)
    methane_ppm: float = Field(
        ..., 
        ge=0.0, 
        le=50000.0,
        description="Methane concentration in parts per million"
    )
    hydrogen_sulfide_ppm: float = Field(
        ..., 
        ge=0.0, 
        le=1000.0,
        description="Hydrogen sulfide concentration in parts per million"
    )
    carbon_monoxide_ppm: float = Field(
        ..., 
        ge=0.0, 
        le=10000.0,
        description="Carbon monoxide concentration in parts per million"
    )
    
    # Oxygen sensor reading (percentage)
    oxygen_percent: float = Field(
        ..., 
        ge=0.0, 
        le=25.0,
        description="Oxygen concentration as percentage"
    )
    
    # Environmental sensors
    temperature_celsius: float = Field(
        ..., 
        ge=-50.0, 
        le=100.0,
        description="Temperature in degrees Celsius"
    )
    humidity_percent: float = Field(
        ..., 
        ge=0.0, 
        le=100.0,
        description="Relative humidity as percentage"
    )
    pressure_hpa: float = Field(
        ..., 
        ge=800.0, 
        le=1200.0,
        description="Atmospheric pressure in hectopascals"
    )
    
    # Water level sensor
    water_level_cm: float = Field(
        ..., 
        ge=0.0, 
        le=1000.0,
        description="Water level in centimeters"
    )
    
    # Image analysis (optional)
    image_analysis: Optional[ImageAnalysis] = Field(
        None,
        description="Results from camera image analysis"
    )
    
    # Data quality and metadata
    data_quality_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Quality score for the sensor data (0.0 = poor, 1.0 = excellent)"
    )
    sensor_health: Dict[str, bool] = Field(
        default_factory=dict,
        description="Health status of individual sensors"
    )
    calibration_status: Dict[str, datetime] = Field(
        default_factory=dict,
        description="Last calibration timestamp for each sensor"
    )
    
    # Processing metadata
    received_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When the data was received by the backend"
    )
    processing_flags: List[str] = Field(
        default_factory=list,
        description="Flags indicating any processing issues or notes"
    )
    
    @field_validator("oxygen_percent")
    @classmethod
    def validate_oxygen_precision(cls, v):
        """Ensure oxygen readings have 0.1% precision as required."""
        # Round to 1 decimal place to ensure 0.1% precision
        return round(v, 1)
    
    @field_validator("methane_ppm", "hydrogen_sulfide_ppm", "carbon_monoxide_ppm")
    @classmethod
    def validate_gas_concentrations(cls, v):
        """Validate gas concentration readings are within safe measurement ranges."""
        if v < 0:
            raise ValueError(f"Gas concentration cannot be negative")
        return v
    
    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, v):
        """Ensure timestamp is not in the future."""
        from datetime import timezone
        now = datetime.now(timezone.utc)
        # Make comparison timezone-aware
        if v.tzinfo is None:
            v_aware = v.replace(tzinfo=timezone.utc)
        else:
            v_aware = v
        if v_aware > now:
            raise ValueError("Timestamp cannot be in the future")
        return v
    
    def is_emergency_condition(self) -> bool:
        """
        Check if the sensor readings indicate emergency conditions.
        
        Returns:
            bool: True if emergency conditions are detected
        """
        # Emergency thresholds as defined in requirements
        emergency_conditions = [
            self.methane_ppm > 5000.0,  # CH₄ > 5000 ppm
            self.hydrogen_sulfide_ppm > 100.0,  # H₂S > 100 ppm
            self.oxygen_percent < 19.5,  # O₂ < 19.5%
        ]
        
        return any(emergency_conditions)
    
    def get_emergency_reasons(self) -> List[str]:
        """
        Get list of reasons why this reading triggers emergency conditions.
        
        Returns:
            List[str]: List of emergency condition descriptions
        """
        reasons = []
        
        if self.methane_ppm > 5000.0:
            reasons.append(f"Methane level ({self.methane_ppm} ppm) exceeds emergency threshold (5000 ppm)")
        
        if self.hydrogen_sulfide_ppm > 100.0:
            reasons.append(f"Hydrogen sulfide level ({self.hydrogen_sulfide_ppm} ppm) exceeds emergency threshold (100 ppm)")
        
        if self.oxygen_percent < 19.5:
            reasons.append(f"Oxygen level ({self.oxygen_percent}%) below emergency threshold (19.5%)")
        
        return reasons
    
    def calculate_data_quality_score(self) -> float:
        """
        Calculate a data quality score based on sensor health and readings.
        
        Returns:
            float: Quality score between 0.0 and 1.0
        """
        quality_factors = []
        
        # Check if all required sensors are healthy
        required_sensors = [
            SensorType.METHANE,
            SensorType.HYDROGEN_SULFIDE,
            SensorType.CARBON_MONOXIDE,
            SensorType.OXYGEN,
            SensorType.TEMPERATURE,
            SensorType.HUMIDITY,
            SensorType.PRESSURE,
            SensorType.WATER_LEVEL,
        ]
        
        healthy_sensors = sum(
            1 for sensor in required_sensors
            if self.sensor_health.get(sensor.value, True)
        )
        
        sensor_health_score = healthy_sensors / len(required_sensors)
        quality_factors.append(sensor_health_score)
        
        # Check for reasonable value ranges (not at extremes)
        range_checks = [
            0.1 < self.methane_ppm < 45000.0,  # Not at sensor limits
            0.1 < self.hydrogen_sulfide_ppm < 900.0,
            0.1 < self.carbon_monoxide_ppm < 9000.0,
            16.0 < self.oxygen_percent < 24.0,  # Reasonable atmospheric range
            -10.0 < self.temperature_celsius < 60.0,  # Typical confined space range
            10.0 < self.humidity_percent < 95.0,  # Reasonable humidity range
            900.0 < self.pressure_hpa < 1100.0,  # Normal atmospheric pressure range
        ]
        
        reasonable_values_score = sum(range_checks) / len(range_checks)
        quality_factors.append(reasonable_values_score)
        
        # Check timestamp freshness (within last 10 seconds)
        now = datetime.now(timezone.utc)
        # Make both timezone-aware for comparison
        ts = self.timestamp if self.timestamp.tzinfo else self.timestamp.replace(tzinfo=timezone.utc)
        time_diff = (now - ts).total_seconds()
        freshness_score = max(0.0, 1.0 - (time_diff / 60.0))  # Degrade over 1 minute
        quality_factors.append(freshness_score)
        
        # Calculate overall quality score
        overall_score = sum(quality_factors) / len(quality_factors)
        
        return round(overall_score, 3)
    
    def to_esp32_format(self) -> Dict[str, Any]:
        """
        Convert sensor reading to format expected by ESP32.
        
        Returns:
            Dict[str, Any]: Sensor data in ESP32-compatible format
        """
        return {
            "timestamp": self.timestamp.isoformat(),
            "location_id": self.location_id,
            "sensors": {
                "methane_ppm": self.methane_ppm,
                "h2s_ppm": self.hydrogen_sulfide_ppm,
                "co_ppm": self.carbon_monoxide_ppm,
                "oxygen_percent": self.oxygen_percent,
                "temperature_c": self.temperature_celsius,
                "humidity_percent": self.humidity_percent,
                "pressure_hpa": self.pressure_hpa,
                "water_level_cm": self.water_level_cm,
            },
            "quality_score": self.data_quality_score,
            "emergency": self.is_emergency_condition(),
        }
    
    class Settings:
        """Beanie document settings."""
        name = "sensor_readings"
        indexes = [
            "timestamp",
            "location_id",
            [("location_id", 1), ("timestamp", -1)],
        ]


class SensorReadingCreate(BaseModel):
    """
    Pydantic model for creating new sensor readings.
    
    This model is used for API input validation when receiving
    sensor data from ESP32 controllers.
    """
    
    timestamp: datetime = Field(..., description="When the reading was taken")
    location_id: str = Field(..., description="Unique identifier for the location")
    device_id: Optional[str] = Field(None, description="ESP32 device identifier")
    
    # Gas sensor readings
    methane_ppm: float = Field(..., ge=0.0, le=50000.0)
    hydrogen_sulfide_ppm: float = Field(..., ge=0.0, le=1000.0)
    carbon_monoxide_ppm: float = Field(..., ge=0.0, le=10000.0)
    
    # Oxygen sensor reading
    oxygen_percent: float = Field(..., ge=0.0, le=25.0)
    
    # Environmental sensors
    temperature_celsius: float = Field(..., ge=-50.0, le=100.0)
    humidity_percent: float = Field(..., ge=0.0, le=100.0)
    pressure_hpa: float = Field(..., ge=800.0, le=1200.0)
    
    # Water level sensor
    water_level_cm: float = Field(..., ge=0.0, le=1000.0)
    
    # Optional image analysis
    image_analysis: Optional[ImageAnalysis] = None
    
    # Optional metadata
    sensor_health: Optional[Dict[str, bool]] = None
    calibration_status: Optional[Dict[str, datetime]] = None


class SensorReadingResponse(BaseModel):
    """
    Pydantic model for sensor reading API responses.
    
    This model is used when returning sensor data through the API.
    """
    
    id: str = Field(..., description="Unique document ID")
    timestamp: datetime = Field(..., description="When the reading was taken")
    location_id: str = Field(..., description="Location identifier")
    device_id: Optional[str] = Field(None, description="Device identifier")
    
    # Sensor values
    methane_ppm: float
    hydrogen_sulfide_ppm: float
    carbon_monoxide_ppm: float
    oxygen_percent: float
    temperature_celsius: float
    humidity_percent: float
    pressure_hpa: float
    water_level_cm: float
    
    # Analysis and metadata
    image_analysis: Optional[ImageAnalysis] = None
    data_quality_score: float
    emergency_condition: bool
    emergency_reasons: List[str] = Field(default_factory=list)
    
    # Processing info
    received_at: datetime
    processing_flags: List[str] = Field(default_factory=list)
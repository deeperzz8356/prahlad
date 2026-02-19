"""
Emergency rules models for the AI-Based Confined Space Entry Clearance System.

This module defines the emergency rules that activate when cloud connection
fails, providing local fail-safe operation on ESP32 controllers.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from enum import Enum

from beanie import Document
from pydantic import BaseModel, Field, field_validator
import structlog

logger = structlog.get_logger(__name__)


class EmergencyRuleType(str, Enum):
    """Types of emergency rules."""
    GAS_THRESHOLD = "gas_threshold"
    OXYGEN_LEVEL = "oxygen_level"
    ENVIRONMENTAL = "environmental"
    SENSOR_FAILURE = "sensor_failure"
    COMMUNICATION_LOSS = "communication_loss"


class EmergencyThreshold(BaseModel):
    """
    Individual emergency threshold configuration.
    
    Represents a specific threshold that triggers emergency alerts
    when exceeded during local fail-safe operation.
    """
    
    parameter_name: str = Field(..., description="Name of the parameter (e.g., 'methane_ppm')")
    threshold_value: float = Field(..., description="Threshold value that triggers emergency")
    comparison_operator: str = Field(..., description="Comparison operator: 'gt', 'lt', 'gte', 'lte'")
    unit: str = Field(..., description="Unit of measurement (e.g., 'ppm', 'percent')")
    description: str = Field(..., description="Human-readable description of the threshold")
    severity: str = Field(default="critical", description="Severity level: 'warning', 'critical'")
    alert_message: str = Field(..., description="Message to display when threshold is violated")
    
    @field_validator("comparison_operator")
    @classmethod
    def validate_operator(cls, v):
        """Validate comparison operator."""
        valid_operators = ["gt", "lt", "gte", "lte", "eq"]
        if v not in valid_operators:
            raise ValueError(f"comparison_operator must be one of {valid_operators}")
        return v
    
    def evaluate(self, value: float) -> bool:
        """
        Evaluate if the threshold is violated.
        
        Args:
            value: Current sensor value
            
        Returns:
            bool: True if threshold is violated (emergency condition)
        """
        operators = {
            "gt": lambda v, t: v > t,
            "lt": lambda v, t: v < t,
            "gte": lambda v, t: v >= t,
            "lte": lambda v, t: v <= t,
            "eq": lambda v, t: v == t,
        }
        
        return operators[self.comparison_operator](value, self.threshold_value)


class EmergencyRules(Document):
    """
    Emergency rules configuration document.
    
    This model defines the safety thresholds and rules that activate
    during cloud connection loss or emergency conditions, as specified
    in Requirements 2.3, 4.4, 4.5, 4.6.
    """
    
    # Identification
    location_id: str = Field(..., description="Location identifier for these rules")
    device_id: Optional[str] = Field(None, description="Specific device ID (optional)")
    rule_name: str = Field(..., description="Name of this rule set")
    
    # Gas sensor thresholds (Requirements 4.4, 4.5)
    methane_threshold: float = Field(
        default=5000.0,
        ge=0.0,
        description="Methane threshold in ppm (default: 5000 ppm)"
    )
    hydrogen_sulfide_threshold: float = Field(
        default=100.0,
        ge=0.0,
        description="Hydrogen sulfide threshold in ppm (default: 100 ppm)"
    )
    carbon_monoxide_threshold: float = Field(
        default=1000.0,
        ge=0.0,
        description="Carbon monoxide threshold in ppm (default: 1000 ppm)"
    )
    
    # Oxygen thresholds (Requirement 4.6)
    oxygen_min_threshold: float = Field(
        default=19.5,
        ge=0.0,
        le=25.0,
        description="Minimum oxygen threshold in percent (default: 19.5%)"
    )
    oxygen_max_threshold: float = Field(
        default=23.5,
        ge=0.0,
        le=25.0,
        description="Maximum oxygen threshold in percent (default: 23.5%)"
    )
    
    # Environmental thresholds (optional)
    temperature_min_threshold: Optional[float] = Field(
        default=-10.0,
        description="Minimum safe temperature in Celsius"
    )
    temperature_max_threshold: Optional[float] = Field(
        default=50.0,
        description="Maximum safe temperature in Celsius"
    )
    water_level_threshold: Optional[float] = Field(
        default=50.0,
        description="Maximum safe water level in cm"
    )
    
    # Rule behavior configuration
    enabled: bool = Field(default=True, description="Whether these rules are active")
    strict_mode: bool = Field(
        default=True,
        description="If True, any single violation triggers emergency"
    )
    require_multiple_readings: int = Field(
        default=1,
        ge=1,
        le=5,
        description="Number of consecutive violations required to trigger emergency"
    )
    
    # Alert configuration
    continuous_buzzer: bool = Field(
        default=True,
        description="Activate continuous buzzer on emergency (Requirement 4.4, 4.5, 4.6)"
    )
    red_led_solid: bool = Field(
        default=True,
        description="Activate solid red LED on emergency (Requirement 4.4, 4.5, 4.6)"
    )
    
    # Metadata
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When rules were created"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When rules were last updated"
    )
    updated_by: Optional[str] = Field(None, description="User who last updated the rules")
    
    # Version control
    version: int = Field(default=1, description="Rule version for tracking changes")
    notes: Optional[str] = Field(None, description="Notes about rule configuration")
    
    @field_validator("oxygen_min_threshold", "oxygen_max_threshold")
    @classmethod
    def validate_oxygen_thresholds(cls, v, info):
        """Ensure oxygen thresholds are reasonable."""
        if info.field_name == "oxygen_max_threshold":
            data = info.data
            min_threshold = data.get("oxygen_min_threshold", 19.5)
            if v <= min_threshold:
                raise ValueError("oxygen_max_threshold must be greater than oxygen_min_threshold")
        return v
    
    def evaluate(self, sensor_reading: Dict[str, float]) -> tuple[bool, List[str]]:
        """
        Evaluate sensor readings against emergency rules.
        
        Args:
            sensor_reading: Dictionary of sensor values
            
        Returns:
            tuple: (is_emergency, list of violation reasons)
        """
        if not self.enabled:
            return False, []
        
        violations = []
        
        # Check methane (Requirement 4.4)
        if sensor_reading.get("methane_ppm", 0.0) > self.methane_threshold:
            violations.append(
                f"Methane ({sensor_reading['methane_ppm']:.1f} ppm) exceeds threshold ({self.methane_threshold} ppm)"
            )
        
        # Check hydrogen sulfide (Requirement 4.5)
        if sensor_reading.get("hydrogen_sulfide_ppm", 0.0) > self.hydrogen_sulfide_threshold:
            violations.append(
                f"H₂S ({sensor_reading['hydrogen_sulfide_ppm']:.1f} ppm) exceeds threshold ({self.hydrogen_sulfide_threshold} ppm)"
            )
        
        # Check carbon monoxide (additional safety)
        if sensor_reading.get("carbon_monoxide_ppm", 0.0) > self.carbon_monoxide_threshold:
            violations.append(
                f"CO ({sensor_reading['carbon_monoxide_ppm']:.1f} ppm) exceeds threshold ({self.carbon_monoxide_threshold} ppm)"
            )
        
        # Check oxygen minimum (Requirement 4.6)
        oxygen = sensor_reading.get("oxygen_percent", 21.0)
        if oxygen < self.oxygen_min_threshold:
            violations.append(
                f"Oxygen ({oxygen:.1f}%) below minimum threshold ({self.oxygen_min_threshold}%)"
            )
        
        # Check oxygen maximum (oxygen enrichment hazard)
        if oxygen > self.oxygen_max_threshold:
            violations.append(
                f"Oxygen ({oxygen:.1f}%) above maximum threshold ({self.oxygen_max_threshold}%)"
            )
        
        # Check optional thresholds
        if self.temperature_min_threshold is not None:
            temp = sensor_reading.get("temperature_celsius", 20.0)
            if temp < self.temperature_min_threshold:
                violations.append(f"Temperature ({temp:.1f}°C) below minimum threshold")
        
        if self.temperature_max_threshold is not None:
            temp = sensor_reading.get("temperature_celsius", 20.0)
            if temp > self.temperature_max_threshold:
                violations.append(f"Temperature ({temp:.1f}°C) above maximum threshold")
        
        if self.water_level_threshold is not None:
            water = sensor_reading.get("water_level_cm", 0.0)
            if water > self.water_level_threshold:
                violations.append(f"Water level ({water:.1f} cm) exceeds threshold")
        
        # Determine if emergency condition exists
        is_emergency = len(violations) > 0 if self.strict_mode else len(violations) >= 2
        
        if is_emergency:
            logger.warning(
                "Emergency rules triggered",
                location_id=self.location_id,
                violations=violations,
                sensor_reading=sensor_reading
            )
        
        return is_emergency, violations
    
    def get_alert_config(self) -> Dict[str, bool]:
        """
        Get alert configuration for ESP32.
        
        Returns:
            Dict[str, bool]: Alert configuration
        """
        return {
            "continuous_buzzer": self.continuous_buzzer,
            "red_led_solid": self.red_led_solid,
        }
    
    def to_esp32_format(self) -> Dict[str, Any]:
        """
        Convert emergency rules to format expected by ESP32.
        
        Returns:
            Dict[str, Any]: Rules in ESP32-compatible format
        """
        return {
            "location_id": self.location_id,
            "device_id": self.device_id,
            "enabled": self.enabled,
            "thresholds": {
                "methane_ppm": self.methane_threshold,
                "h2s_ppm": self.hydrogen_sulfide_threshold,
                "co_ppm": self.carbon_monoxide_threshold,
                "oxygen_min_percent": self.oxygen_min_threshold,
                "oxygen_max_percent": self.oxygen_max_threshold,
                "temperature_min_c": self.temperature_min_threshold,
                "temperature_max_c": self.temperature_max_threshold,
                "water_level_cm": self.water_level_threshold,
            },
            "alerts": self.get_alert_config(),
            "version": self.version,
        }
    
    @classmethod
    def get_default_rules(cls, location_id: str, device_id: Optional[str] = None) -> "EmergencyRules":
        """
        Get default emergency rules as specified in requirements.
        
        Args:
            location_id: Location identifier
            device_id: Optional device identifier
            
        Returns:
            EmergencyRules: Default rule configuration
        """
        return cls(
            location_id=location_id,
            device_id=device_id,
            rule_name="Default Emergency Rules",
            methane_threshold=5000.0,  # Requirement 4.4
            hydrogen_sulfide_threshold=100.0,  # Requirement 4.5
            carbon_monoxide_threshold=1000.0,
            oxygen_min_threshold=19.5,  # Requirement 4.6
            oxygen_max_threshold=23.5,
            enabled=True,
            strict_mode=True,
            continuous_buzzer=True,
            red_led_solid=True,
            notes="Default emergency rules per system requirements"
        )
    
    class Settings:
        """Beanie document settings."""
        name = "emergency_rules"
        indexes = [
            "location_id",
            "device_id",
            [("location_id", 1), ("enabled", 1)],
        ]


class EmergencyRulesCreate(BaseModel):
    """
    Pydantic model for creating new emergency rules.
    """
    
    location_id: str = Field(..., description="Location identifier")
    device_id: Optional[str] = None
    rule_name: str = Field(..., description="Name of rule set")
    
    # Thresholds
    methane_threshold: float = Field(default=5000.0, ge=0.0)
    hydrogen_sulfide_threshold: float = Field(default=100.0, ge=0.0)
    carbon_monoxide_threshold: float = Field(default=1000.0, ge=0.0)
    oxygen_min_threshold: float = Field(default=19.5, ge=0.0, le=25.0)
    oxygen_max_threshold: float = Field(default=23.5, ge=0.0, le=25.0)
    
    # Optional thresholds
    temperature_min_threshold: Optional[float] = None
    temperature_max_threshold: Optional[float] = None
    water_level_threshold: Optional[float] = None
    
    # Configuration
    enabled: bool = Field(default=True)
    strict_mode: bool = Field(default=True)
    continuous_buzzer: bool = Field(default=True)
    red_led_solid: bool = Field(default=True)
    
    notes: Optional[str] = None


class EmergencyRulesUpdate(BaseModel):
    """
    Pydantic model for updating emergency rules.
    """
    
    rule_name: Optional[str] = None
    
    # Thresholds
    methane_threshold: Optional[float] = Field(None, ge=0.0)
    hydrogen_sulfide_threshold: Optional[float] = Field(None, ge=0.0)
    carbon_monoxide_threshold: Optional[float] = Field(None, ge=0.0)
    oxygen_min_threshold: Optional[float] = Field(None, ge=0.0, le=25.0)
    oxygen_max_threshold: Optional[float] = Field(None, ge=0.0, le=25.0)
    
    # Optional thresholds
    temperature_min_threshold: Optional[float] = None
    temperature_max_threshold: Optional[float] = None
    water_level_threshold: Optional[float] = None
    
    # Configuration
    enabled: Optional[bool] = None
    strict_mode: Optional[bool] = None
    continuous_buzzer: Optional[bool] = None
    red_led_solid: Optional[bool] = None
    
    notes: Optional[str] = None
    updated_by: Optional[str] = None


class EmergencyRulesResponse(BaseModel):
    """
    Pydantic model for emergency rules API responses.
    """
    
    id: str = Field(..., description="Unique document ID")
    location_id: str
    device_id: Optional[str] = None
    rule_name: str
    
    # Thresholds
    methane_threshold: float
    hydrogen_sulfide_threshold: float
    carbon_monoxide_threshold: float
    oxygen_min_threshold: float
    oxygen_max_threshold: float
    temperature_min_threshold: Optional[float] = None
    temperature_max_threshold: Optional[float] = None
    water_level_threshold: Optional[float] = None
    
    # Configuration
    enabled: bool
    strict_mode: bool
    continuous_buzzer: bool
    red_led_solid: bool
    
    # Metadata
    created_at: datetime
    updated_at: datetime
    updated_by: Optional[str] = None
    version: int
    notes: Optional[str] = None


class EmergencyEvent(Document):
    """
    Emergency event log document.
    
    Records when emergency rules are triggered for audit and analysis.
    """
    
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    location_id: str = Field(..., description="Location where emergency occurred")
    device_id: Optional[str] = Field(None, description="Device that detected emergency")
    
    # Emergency details
    triggered_by: str = Field(..., description="What triggered the emergency")
    violations: List[str] = Field(..., description="List of threshold violations")
    sensor_reading: Dict[str, float] = Field(..., description="Sensor values at time of emergency")
    
    # Rules used
    rules_id: str = Field(..., description="ID of emergency rules that were applied")
    rules_version: int = Field(..., description="Version of emergency rules")
    
    # Alert status
    alert_activated: bool = Field(default=True, description="Whether alerts were activated")
    alert_acknowledged: bool = Field(default=False, description="Whether alert was acknowledged by operator")
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    
    # Resolution
    resolved: bool = Field(default=False, description="Whether emergency has been resolved")
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    resolution_notes: Optional[str] = None
    
    class Settings:
        """Beanie document settings."""
        name = "emergency_events"
        indexes = [
            "timestamp",
            "location_id",
            "resolved",
            [("location_id", 1), ("timestamp", -1)],
            [("resolved", 1), ("timestamp", -1)],
        ]

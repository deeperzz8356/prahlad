"""
Custom exceptions for the AI-Based Confined Space Entry Clearance System.

This module defines application-specific exceptions that provide
clear error handling and appropriate HTTP status codes.
"""

from typing import Any, Dict, Optional


class ConfinedSpaceException(Exception):
    """
    Base exception class for all application-specific exceptions.
    
    Attributes:
        message: Human-readable error message
        error_code: Application-specific error code
        details: Additional error details
    """
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class SensorDataValidationError(ConfinedSpaceException):
    """
    Raised when sensor data fails validation.
    
    This exception is raised when:
    - Sensor readings are outside valid ranges
    - Required sensor data is missing
    - Data format is invalid
    - Timestamp issues are detected
    """
    
    def __init__(
        self,
        message: str,
        sensor_type: Optional[str] = None,
        invalid_value: Optional[Any] = None,
        expected_range: Optional[tuple] = None,
        **kwargs
    ):
        details = {
            "sensor_type": sensor_type,
            "invalid_value": invalid_value,
            "expected_range": expected_range,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="SENSOR_VALIDATION_ERROR",
            details=details
        )


class RiskAssessmentError(ConfinedSpaceException):
    """
    Raised when risk assessment processing fails.
    
    This exception is raised when:
    - ML model prediction fails
    - Risk calculation encounters errors
    - Processing timeout occurs
    - Model confidence is too low
    """
    
    def __init__(
        self,
        message: str,
        processing_stage: Optional[str] = None,
        model_error: Optional[str] = None,
        confidence_score: Optional[float] = None,
        **kwargs
    ):
        details = {
            "processing_stage": processing_stage,
            "model_error": model_error,
            "confidence_score": confidence_score,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="RISK_ASSESSMENT_ERROR",
            details=details
        )


class DatabaseConnectionError(ConfinedSpaceException):
    """
    Raised when database operations fail.
    
    This exception is raised when:
    - MongoDB connection is lost
    - Query timeout occurs
    - Database is unavailable
    - Connection pool is exhausted
    """
    
    def __init__(
        self,
        message: str,
        operation: Optional[str] = None,
        collection: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        **kwargs
    ):
        details = {
            "operation": operation,
            "collection": collection,
            "timeout_ms": timeout_ms,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="DATABASE_CONNECTION_ERROR",
            details=details
        )


class AuthenticationError(ConfinedSpaceException):
    """
    Raised when authentication fails.
    
    This exception is raised when:
    - Invalid credentials are provided
    - JWT token is invalid or expired
    - User account is disabled
    - Rate limiting is triggered
    """
    
    def __init__(
        self,
        message: str,
        auth_type: Optional[str] = None,
        user_id: Optional[str] = None,
        token_expired: Optional[bool] = None,
        **kwargs
    ):
        details = {
            "auth_type": auth_type,
            "user_id": user_id,
            "token_expired": token_expired,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_ERROR",
            details=details
        )


class AuthorizationError(ConfinedSpaceException):
    """
    Raised when authorization fails.
    
    This exception is raised when:
    - User lacks required permissions
    - Role-based access control denies access
    - Resource access is restricted
    - API endpoint requires higher privileges
    """
    
    def __init__(
        self,
        message: str,
        required_permission: Optional[str] = None,
        user_role: Optional[str] = None,
        resource: Optional[str] = None,
        **kwargs
    ):
        details = {
            "required_permission": required_permission,
            "user_role": user_role,
            "resource": resource,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="AUTHORIZATION_ERROR",
            details=details
        )


class ConfigurationError(ConfinedSpaceException):
    """
    Raised when configuration is invalid or missing.
    
    This exception is raised when:
    - Required environment variables are missing
    - Configuration values are invalid
    - Service dependencies are not configured
    - ML model configuration is incorrect
    """
    
    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        config_value: Optional[Any] = None,
        expected_type: Optional[str] = None,
        **kwargs
    ):
        details = {
            "config_key": config_key,
            "config_value": config_value,
            "expected_type": expected_type,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            details=details
        )


class EmergencyRulesActivationError(ConfinedSpaceException):
    """
    Raised when emergency rules activation fails.
    
    This exception is raised when:
    - Emergency thresholds cannot be evaluated
    - Local safety rules fail to activate
    - Communication with ESP32 fails during emergency
    - Emergency alert system malfunctions
    """
    
    def __init__(
        self,
        message: str,
        location_id: Optional[str] = None,
        threshold_type: Optional[str] = None,
        sensor_value: Optional[float] = None,
        threshold_value: Optional[float] = None,
        **kwargs
    ):
        details = {
            "location_id": location_id,
            "threshold_type": threshold_type,
            "sensor_value": sensor_value,
            "threshold_value": threshold_value,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="EMERGENCY_RULES_ERROR",
            details=details
        )


class WebSocketConnectionError(ConfinedSpaceException):
    """
    Raised when WebSocket operations fail.
    
    This exception is raised when:
    - WebSocket connection cannot be established
    - Real-time data transmission fails
    - Client disconnection handling fails
    - Message queue overflow occurs
    """
    
    def __init__(
        self,
        message: str,
        connection_id: Optional[str] = None,
        client_ip: Optional[str] = None,
        error_type: Optional[str] = None,
        **kwargs
    ):
        details = {
            "connection_id": connection_id,
            "client_ip": client_ip,
            "error_type": error_type,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="WEBSOCKET_CONNECTION_ERROR",
            details=details
        )


class ExternalServiceError(ConfinedSpaceException):
    """
    Raised when external service integration fails.
    
    This exception is raised when:
    - Email/SMS notification services fail
    - Webhook delivery fails
    - Third-party API calls timeout
    - External monitoring systems are unavailable
    """
    
    def __init__(
        self,
        message: str,
        service_name: Optional[str] = None,
        service_url: Optional[str] = None,
        status_code: Optional[int] = None,
        retry_count: Optional[int] = None,
        **kwargs
    ):
        details = {
            "service_name": service_name,
            "service_url": service_url,
            "status_code": status_code,
            "retry_count": retry_count,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="EXTERNAL_SERVICE_ERROR",
            details=details
        )


class DataRetentionError(ConfinedSpaceException):
    """
    Raised when data retention operations fail.
    
    This exception is raised when:
    - Data cleanup operations fail
    - Archive operations encounter errors
    - Retention policy validation fails
    - Storage quota is exceeded
    """
    
    def __init__(
        self,
        message: str,
        operation_type: Optional[str] = None,
        affected_records: Optional[int] = None,
        retention_period: Optional[str] = None,
        **kwargs
    ):
        details = {
            "operation_type": operation_type,
            "affected_records": affected_records,
            "retention_period": retention_period,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="DATA_RETENTION_ERROR",
            details=details
        )


class PerformanceThresholdError(ConfinedSpaceException):
    """
    Raised when performance thresholds are exceeded.
    
    This exception is raised when:
    - Processing time exceeds 1-second requirement
    - Database queries exceed 100ms timeout
    - Memory usage is too high
    - CPU utilization exceeds limits
    """
    
    def __init__(
        self,
        message: str,
        metric_name: Optional[str] = None,
        actual_value: Optional[float] = None,
        threshold_value: Optional[float] = None,
        unit: Optional[str] = None,
        **kwargs
    ):
        details = {
            "metric_name": metric_name,
            "actual_value": actual_value,
            "threshold_value": threshold_value,
            "unit": unit,
            **kwargs
        }
        super().__init__(
            message=message,
            error_code="PERFORMANCE_THRESHOLD_ERROR",
            details=details
        )
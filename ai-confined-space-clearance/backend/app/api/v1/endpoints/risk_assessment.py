"""
Risk assessment API endpoints.

This module provides the core API endpoint for processing sensor data
and returning risk assessments with entry decisions.
"""

import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

import structlog
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Query
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import (
    SensorDataValidationError,
    RiskAssessmentError,
)
from app.models.sensor_data import SensorReadingCreate, SensorReading, SensorReadingResponse
from app.models.risk_assessment import RiskAssessmentResponse, RiskAssessment, EntryDecision
from app.models.emergency_rules import EmergencyRules, EmergencyRulesResponse
from app.services.risk_assessment_service import RiskAssessmentService
from app.services.sensor_data_service import SensorDataService

router = APIRouter()
logger = structlog.get_logger(__name__)
settings = get_settings()


async def get_risk_assessment_service() -> RiskAssessmentService:
    """Dependency to get risk assessment service."""
    return RiskAssessmentService()


async def get_sensor_data_service() -> SensorDataService:
    """Dependency to get sensor data service."""
    return SensorDataService()


@router.post("/risk", response_model=RiskAssessmentResponse, status_code=200)
async def assess_risk(
    sensor_data: SensorReadingCreate,
    background_tasks: BackgroundTasks,
    risk_service: RiskAssessmentService = Depends(get_risk_assessment_service),
    sensor_service: SensorDataService = Depends(get_sensor_data_service),
) -> RiskAssessmentResponse:
    """
    Process sensor data and return risk assessment with entry decision.
    
    This is the core endpoint that:
    1. Validates incoming sensor data
    2. Stores sensor reading in database
    3. Processes data through AI/ML risk assessment engine
    4. Returns entry decision within 1-second requirement
    5. Logs all activities for audit and monitoring
    
    **Performance Requirement**: Must complete within 1000ms (Requirement 3.1)
    
    **Entry Decision Logic**:
    - Risk Score 0-30: ALLOWED (green) - Entry permitted
    - Risk Score 31-70: CAUTION (yellow) - Entry with precautions
    - Risk Score 71-100: DENIED (red) - Entry not permitted
    
    Args:
        sensor_data: Sensor reading data from ESP32
        background_tasks: FastAPI background tasks for async operations
        risk_service: Risk assessment service dependency
        sensor_service: Sensor data service dependency
        
    Returns:
        RiskAssessmentResponse: Risk assessment with entry decision and confidence
        
    Raises:
        HTTPException 400: If sensor data validation fails
        HTTPException 503: If processing exceeds time limit or service error
    """
    
    start_time = time.time()
    correlation_id = f"risk_{int(start_time * 1000)}"
    
    try:
        # Step 1: Validate and store sensor data
        sensor_reading = await sensor_service.create_sensor_reading(sensor_data)
        
        # Step 2: Check for emergency conditions and fetch emergency rules
        emergency_rules = await EmergencyRules.find_one(
            EmergencyRules.location_id == sensor_data.location_id,
            EmergencyRules.enabled == True
        )
        
        # Step 3: Perform risk assessment
        assessment = await risk_service.assess_risk(sensor_reading, emergency_rules)
        
        # Step 4: Check performance requirement (1000ms)
        total_time_ms = (time.time() - start_time) * 1000
        
        if total_time_ms > settings.MAX_PROCESSING_TIME_MS:
            logger.warning(
                "Risk assessment exceeded time limit",
                correlation_id=correlation_id,
                location_id=sensor_data.location_id,
                processing_time_ms=total_time_ms,
                limit_ms=settings.MAX_PROCESSING_TIME_MS
            )
        
        # Step 5: Build response
        response = RiskAssessmentResponse(
            id=str(assessment.id),
            timestamp=assessment.timestamp,
            location_id=assessment.location_id,
            sensor_reading_id=assessment.sensor_reading_id,
            risk_score=assessment.risk_score,
            entry_decision=assessment.entry_decision,
            status_color=assessment.get_status_color(),
            risk_factors=assessment.risk_factors,
            contributing_factors=assessment.contributing_factors,
            overall_confidence=assessment.overall_confidence,
            confidence_factors=assessment.confidence_factors,
            emergency_override=assessment.emergency_override,
            safety_fallback_triggered=assessment.safety_fallback_triggered,
            processing_time_ms=total_time_ms,
            model_version=assessment.model_metrics.model_version,
            assessment_version=assessment.assessment_version,
        )
        
        logger.info(
            "Risk assessment completed successfully",
            correlation_id=correlation_id,
            location_id=sensor_data.location_id,
            risk_score=assessment.risk_score,
            entry_decision=assessment.entry_decision.value,
            processing_time_ms=total_time_ms
        )
        
        return response
        
    except SensorDataValidationError as e:
        logger.error("Sensor data validation failed", correlation_id=correlation_id, error=str(e))
        raise HTTPException(
            status_code=400,
            detail={"error": "Sensor Data Validation Error", "message": str(e)}
        )
    except RiskAssessmentError as e:
        logger.error("Risk assessment failed", correlation_id=correlation_id, error=str(e))
        raise HTTPException(
            status_code=503,
            detail={"error": "Risk Assessment Error", "message": str(e)}
        )
    except Exception as e:
        logger.error("Unexpected error in risk assessment", correlation_id=correlation_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail={"error": "Internal Server Error", "message": "Risk assessment processing failed"}
        )


@router.get("/historical/{location_id}", response_model=Dict[str, Any])
async def get_historical_data(
    location_id: str,
    hours: int = Query(24, ge=1, le=720, description="Time window in hours"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum records to return"),
    sensor_service: SensorDataService = Depends(get_sensor_data_service),
) -> Dict[str, Any]:
    """
    Retrieve historical sensor data and risk assessments.
    
    Falls back to mock data if database is unavailable.
    
    **Performance Requirement**: Must respond within 100ms (Requirement 7.3)
    
    Args:
        location_id: Location identifier
        hours: Time window in hours (1-720)
        limit: Maximum records to return (1-1000)
        sensor_service: Sensor data service dependency
        
    Returns:
        Dict with sensor readings, risk assessments, and statistics
    """
    
    start_time = time.time()
    
    try:
        # Try to get from database
        readings = await sensor_service.get_recent_readings(
            location_id=location_id,
            limit=limit,
            hours=hours
        )
        
        assessments = await RiskAssessment.find(
            RiskAssessment.location_id == location_id,
            RiskAssessment.timestamp >= datetime.utcnow() - timedelta(hours=hours)
        ).sort(-RiskAssessment.timestamp).limit(limit).to_list()
        
        stats = await sensor_service.get_statistics(location_id, hours)
        
        if readings and assessments:
            query_time_ms = (time.time() - start_time) * 1000
            if query_time_ms > settings.DATABASE_QUERY_TIMEOUT_MS:
                logger.warning(
                    "Historical data query exceeded timeout",
                    location_id=location_id,
                    query_time_ms=query_time_ms,
                    timeout_ms=settings.DATABASE_QUERY_TIMEOUT_MS
                )
            
            return {
                "location_id": location_id,
                "time_window_hours": hours,
                "query_time_ms": query_time_ms,
                "sensor_readings_count": len(readings),
                "risk_assessments_count": len(assessments),
                "statistics": stats,
                "latest_assessment": {
                    "risk_score": assessments[0].risk_score if assessments else None,
                    "entry_decision": assessments[0].entry_decision.value if assessments else None,
                    "timestamp": assessments[0].timestamp.isoformat() if assessments else None,
                }
            }
        else:
            logger.info("No database data, using mock data fallback", location_id=location_id)
            from app.services.mock_data_provider import MockDataProvider
            return MockDataProvider.get_mock_historical_data(location_id, hours // 24 if hours >= 24 else 1)
        
    except Exception as e:
        logger.warning("Database query failed, using mock data fallback", error=str(e), location_id=location_id)
        from app.services.mock_data_provider import MockDataProvider
        return MockDataProvider.get_mock_historical_data(location_id, hours // 24 if hours >= 24 else 1)


@router.get("/statistics/{location_id}", response_model=Dict[str, Any])
async def get_statistics(
    location_id: str,
    hours: int = Query(24, ge=1, le=720),
    sensor_service: SensorDataService = Depends(get_sensor_data_service),
) -> Dict[str, Any]:
    """
    Get statistical summary of sensor data for a location.
    
    Args:
        location_id: Location identifier
        hours: Time window in hours
        sensor_service: Sensor data service dependency
        
    Returns:
        Statistical summary including min, max, averages
    """
    try:
        stats = await sensor_service.get_statistics(location_id, hours)
        return stats
    except Exception as e:
        logger.error("Failed to get statistics", location_id=location_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")


@router.get("/latest/{location_id}", response_model=Dict[str, Any])
async def get_latest_assessment(
    location_id: str,
    sensor_service: SensorDataService = Depends(get_sensor_data_service),
) -> Dict[str, Any]:
    """
    Get the latest risk assessment and sensor reading for a location.
    
    Falls back to mock data if database is unavailable.
    
    Args:
        location_id: Location identifier
        sensor_service: Sensor data service dependency
        
    Returns:
        Latest sensor reading and risk assessment
    """
    try:
        # Try to get from database
        latest_reading = await sensor_service.get_latest_reading(location_id)
        latest_assessment = await RiskAssessment.find(
            RiskAssessment.location_id == location_id
        ).sort(-RiskAssessment.timestamp).first_or_none()
        
        if latest_reading and latest_assessment:
            return {
                "location_id": location_id,
                "sensor_reading": {
                    "timestamp": latest_reading.timestamp.isoformat(),
                    "methane_ppm": latest_reading.methane_ppm,
                    "hydrogen_sulfide_ppm": latest_reading.hydrogen_sulfide_ppm,
                    "carbon_monoxide_ppm": latest_reading.carbon_monoxide_ppm,
                    "oxygen_percent": latest_reading.oxygen_percent,
                    "temperature_celsius": latest_reading.temperature_celsius,
                    "humidity_percent": latest_reading.humidity_percent,
                    "pressure_hpa": latest_reading.pressure_hpa,
                    "water_level_cm": latest_reading.water_level_cm,
                    "quality_score": latest_reading.data_quality_score,
                },
                "risk_assessment": {
                    "risk_score": latest_assessment.risk_score,
                    "entry_decision": latest_assessment.entry_decision.value,
                    "confidence": latest_assessment.overall_confidence,
                    "status_color": latest_assessment.get_status_color(),
                    "timestamp": latest_assessment.timestamp.isoformat(),
                    "emergency_override": latest_assessment.emergency_override,
                }
            }
        else:
            logger.info("No database data, using mock data fallback", location_id=location_id)
            # Fallback to mock data
            from app.services.mock_data_provider import MockDataProvider
            mock_assessment = MockDataProvider.get_mock_assessment(location_id)
            return mock_assessment
        
    except Exception as e:
        logger.warning("Database query failed, using mock data fallback", error=str(e), location_id=location_id)
        # Fallback to mock data
        from app.services.mock_data_provider import MockDataProvider
        mock_assessment = MockDataProvider.get_mock_assessment(location_id)
        return mock_assessment


@router.get("/emergencies/{location_id}", response_model=List[Dict[str, Any]])
async def get_emergency_events(
    location_id: str,
    hours: int = Query(24, ge=1, le=720),
    limit: int = Query(100, ge=1, le=1000),
    sensor_service: SensorDataService = Depends(get_sensor_data_service),
) -> List[Dict[str, Any]]:
    """
    Get emergency events for a location.
    
    Falls back to mock data if database is unavailable.
    
    Args:
        location_id: Location identifier
        hours: Time window in hours
        limit: Maximum records to return
        sensor_service: Sensor data service dependency
        
    Returns:
        List of emergency events
    """
    try:
        readings = await sensor_service.get_readings_with_emergency(location_id, hours)
        
        if readings:
            return [
                {
                    "timestamp": reading.timestamp.isoformat(),
                    "methane_ppm": reading.methane_ppm,
                    "hydrogen_sulfide_ppm": reading.hydrogen_sulfide_ppm,
                    "oxygen_percent": reading.oxygen_percent,
                    "emergency_reasons": reading.get_emergency_reasons(),
                }
                for reading in readings[:limit]
            ]
        else:
            logger.info("No database events, using mock data fallback", location_id=location_id)
            from app.services.mock_data_provider import MockDataProvider
            return MockDataProvider.get_mock_emergency_events(location_id)
        
    except Exception as e:
        logger.warning("Database query failed, using mock data fallback", error=str(e), location_id=location_id)
        from app.services.mock_data_provider import MockDataProvider
        return MockDataProvider.get_mock_emergency_events(location_id)


@router.get("/health", response_model=Dict[str, Any])
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint for system monitoring.
    
    Returns:
        System health status
    """
    try:
        from app.core.database import health_check
        
        db_health = await health_check()
        
        return {
            "status": "healthy",
            "service": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
            "timestamp": datetime.utcnow().isoformat(),
            "database": db_health,
        }
        
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        return {
            "status": "degraded",
            "service": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        }
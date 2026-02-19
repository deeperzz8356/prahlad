"""
Sensor Data Service for handling sensor reading operations.

This service manages sensor data storage, validation, and retrieval.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

import structlog
from beanie.operators import In

from app.core.config import get_settings
from app.core.exceptions import SensorDataValidationError
from app.models.sensor_data import (
    SensorReading,
    SensorReadingCreate,
    SensorReadingResponse,
)

logger = structlog.get_logger(__name__)
settings = get_settings()


class SensorDataService:
    """Service for managing sensor data operations."""
    
    async def create_sensor_reading(
        self,
        sensor_data: SensorReadingCreate
    ) -> SensorReading:
        """
        Create and store a new sensor reading.
        
        Args:
            sensor_data: Sensor data from ESP32
            
        Returns:
            SensorReading: Stored sensor reading document
            
        Raises:
            SensorDataValidationError: If validation fails
        """
        try:
            # Create sensor reading document
            sensor_reading = SensorReading(
                **sensor_data.dict(),
                received_at=datetime.utcnow(),
            )
            
            # Calculate data quality score
            sensor_reading.data_quality_score = sensor_reading.calculate_data_quality_score()
            
            # Check for emergency conditions
            if sensor_reading.is_emergency_condition():
                emergency_reasons = sensor_reading.get_emergency_reasons()
                sensor_reading.processing_flags.append("EMERGENCY_CONDITION_DETECTED")
                logger.warning(
                    "Emergency condition detected in sensor reading",
                    location_id=sensor_reading.location_id,
                    reasons=emergency_reasons
                )
            
            # Save to database
            await sensor_reading.insert()
            
            logger.info(
                "Sensor reading stored",
                sensor_reading_id=str(sensor_reading.id),
                location_id=sensor_reading.location_id,
                quality_score=sensor_reading.data_quality_score
            )
            
            return sensor_reading
            
        except Exception as e:
            logger.error("Failed to create sensor reading", error=str(e))
            raise SensorDataValidationError(
                message=f"Failed to create sensor reading: {str(e)}",
                sensor_type="all"
            )
    
    async def get_sensor_reading(self, reading_id: str) -> Optional[SensorReading]:
        """Get a sensor reading by ID."""
        return await SensorReading.get(reading_id)
    
    async def get_recent_readings(
        self,
        location_id: str,
        limit: int = 100,
        hours: int = 24
    ) -> List[SensorReading]:
        """
        Get recent sensor readings for a location.
        
        Args:
            location_id: Location identifier
            limit: Maximum number of readings to return
            hours: Time window in hours
            
        Returns:
            List[SensorReading]: Recent sensor readings
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        readings = await SensorReading.find(
            SensorReading.location_id == location_id,
            SensorReading.timestamp >= cutoff_time
        ).sort(-SensorReading.timestamp).limit(limit).to_list()
        
        return readings
    
    async def get_latest_reading(self, location_id: str) -> Optional[SensorReading]:
        """Get the most recent sensor reading for a location."""
        reading = await SensorReading.find(
            SensorReading.location_id == location_id
        ).sort(-SensorReading.timestamp).first_or_none()
        
        return reading
    
    async def get_readings_with_emergency(
        self,
        location_id: Optional[str] = None,
        hours: int = 24
    ) -> List[SensorReading]:
        """Get sensor readings that triggered emergency conditions."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        query = SensorReading.find(SensorReading.timestamp >= cutoff_time)
        
        if location_id:
            query = query.find(SensorReading.location_id == location_id)
        
        all_readings = await query.to_list()
        
        # Filter for emergency conditions
        emergency_readings = [
            reading for reading in all_readings
            if reading.is_emergency_condition()
        ]
        
        return emergency_readings
    
    async def get_statistics(
        self,
        location_id: str,
        hours: int = 24
    ) -> Dict[str, Any]:
        """
        Get statistical summary of sensor data for a location.
        
        Args:
            location_id: Location identifier
            hours: Time window in hours
            
        Returns:
            Dict[str, Any]: Statistics including min, max, avg
        """
        readings = await self.get_recent_readings(location_id, limit=1000, hours=hours)
        
        if not readings:
            return {"message": "No data available"}
        
        import statistics
        
        stats = {
            "location_id": location_id,
            "time_window_hours": hours,
            "reading_count": len(readings),
            "methane": {
                "min": min(r.methane_ppm for r in readings),
                "max": max(r.methane_ppm for r in readings),
                "avg": statistics.mean(r.methane_ppm for r in readings),
            },
            "hydrogen_sulfide": {
                "min": min(r.hydrogen_sulfide_ppm for r in readings),
                "max": max(r.hydrogen_sulfide_ppm for r in readings),
                "avg": statistics.mean(r.hydrogen_sulfide_ppm for r in readings),
            },
            "oxygen": {
                "min": min(r.oxygen_percent for r in readings),
                "max": max(r.oxygen_percent for r in readings),
                "avg": statistics.mean(r.oxygen_percent for r in readings),
            },
            "temperature": {
                "min": min(r.temperature_celsius for r in readings),
                "max": max(r.temperature_celsius for r in readings),
                "avg": statistics.mean(r.temperature_celsius for r in readings),
            },
            "emergency_count": sum(1 for r in readings if r.is_emergency_condition()),
        }
        
        return stats

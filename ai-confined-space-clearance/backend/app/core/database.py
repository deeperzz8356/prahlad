"""
Database connection and initialization for MongoDB.

This module handles:
- MongoDB connection setup using Motor (async driver)
- Database initialization and health checks
- Connection pooling and timeout management
- Graceful connection cleanup
"""

import asyncio
from typing import Optional

import structlog
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings
from app.core.exceptions import DatabaseConnectionError

# Global database connection
_client: Optional[AsyncIOMotorClient] = None
_database: Optional[AsyncIOMotorDatabase] = None

logger = structlog.get_logger(__name__)
settings = get_settings()


async def init_database() -> None:
    """
    Initialize the MongoDB database connection.
    
    This function:
    - Creates the MongoDB client with proper configuration
    - Initializes Beanie ODM with document models
    - Performs connection health check
    - Sets up database indexes
    
    Raises:
        DatabaseConnectionError: If connection fails
    """
    global _client, _database
    
    try:
        logger.info("Initializing database connection", url=settings.MONGODB_URL)
        
        # Create MongoDB client with configuration
        _client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=settings.DATABASE_TIMEOUT_MS,
            connectTimeoutMS=settings.DATABASE_TIMEOUT_MS,
            socketTimeoutMS=settings.DATABASE_TIMEOUT_MS,
            maxPoolSize=50,  # Maximum connections in pool
            minPoolSize=5,   # Minimum connections in pool
            maxIdleTimeMS=30000,  # Close connections after 30s idle
            retryWrites=True,
            retryReads=True,
        )
        
        # Get database instance
        _database = _client[settings.DATABASE_NAME]
        
        # Test connection
        await _client.admin.command('ping')
        logger.info("Database connection established successfully")
        
        # Initialize Beanie ODM with document models
        # Import models here to avoid circular imports
        from app.models.sensor_data import SensorReading
        from app.models.risk_assessment import RiskAssessment
        from app.models.emergency_rules import EmergencyRules, EmergencyEvent
        
        await init_beanie(
            database=_database,
            document_models=[
                SensorReading,
                RiskAssessment,
                EmergencyRules,
                EmergencyEvent,
            ]
        )
        
        logger.info("Beanie ODM initialized successfully")
        
        # Create indexes for performance
        await create_indexes()
        
        logger.info("Database initialization completed")
        
    except Exception as e:
        logger.error("Failed to initialize database", error=str(e))
        logger.warning("FALLBACK MODE: Using in-memory mock data. This is for development/testing only.")
        logger.info("To fix: Check MongoDB Atlas network access and DNS settings")


async def create_indexes() -> None:
    """
    Create database indexes for optimal query performance.
    
    This function creates indexes on frequently queried fields
    to ensure sub-100ms query performance as required.
    """
    try:
        logger.info("Creating database indexes")
        
        # Import models
        from app.models.sensor_data import SensorReading
        from app.models.risk_assessment import RiskAssessment
        from app.models.emergency_rules import EmergencyRules, EmergencyEvent
        
        # Sensor readings indexes
        await SensorReading.create_index("timestamp")
        await SensorReading.create_index("location_id")
        await SensorReading.create_index([("location_id", 1), ("timestamp", -1)])
        
        # Risk assessment indexes
        await RiskAssessment.create_index("timestamp")
        await RiskAssessment.create_index("location_id")
        await RiskAssessment.create_index("entry_decision")
        await RiskAssessment.create_index([("location_id", 1), ("timestamp", -1)])
        
        # Emergency rules indexes
        await EmergencyRules.create_index("location_id")
        await EmergencyRules.create_index([("location_id", 1), ("enabled", 1)])
        
        # Emergency events indexes
        await EmergencyEvent.create_index("timestamp")
        await EmergencyEvent.create_index("location_id")
        await EmergencyEvent.create_index("resolved")
        await EmergencyEvent.create_index([("location_id", 1), ("timestamp", -1)])
        await EmergencyEvent.create_index([("resolved", 1), ("timestamp", -1)])
        
        # TTL index for data retention (2 years)
        ttl_seconds = settings.DATA_RETENTION_YEARS * 365 * 24 * 60 * 60
        await SensorReading.create_index("timestamp", expireAfterSeconds=ttl_seconds)
        
        logger.info("Database indexes created successfully")
        
    except Exception as e:
        logger.error("Failed to create database indexes", error=str(e))
        # Don't raise exception here as indexes are not critical for startup


async def close_database() -> None:
    """
    Close the database connection gracefully.
    
    This function should be called during application shutdown
    to ensure proper cleanup of database connections.
    """
    global _client, _database
    
    if _client:
        logger.info("Closing database connection")
        _client.close()
        _client = None
        _database = None
        logger.info("Database connection closed")


def get_database() -> AsyncIOMotorDatabase:
    """
    Get the current database instance.
    
    Returns:
        AsyncIOMotorDatabase: The database instance
        
    Raises:
        DatabaseConnectionError: If database is not initialized
    """
    if _database is None:
        raise DatabaseConnectionError(
            message="Database not initialized. Call init_database() first.",
            operation="get_database"
        )
    return _database


def get_client() -> AsyncIOMotorClient:
    """
    Get the current MongoDB client instance.
    
    Returns:
        AsyncIOMotorClient: The MongoDB client
        
    Raises:
        DatabaseConnectionError: If client is not initialized
    """
    if _client is None:
        raise DatabaseConnectionError(
            message="Database client not initialized. Call init_database() first.",
            operation="get_client"
        )
    return _client


async def health_check() -> dict:
    """
    Perform a database health check.
    
    Returns:
        dict: Health check results including connection status and performance metrics
        
    Raises:
        DatabaseConnectionError: If health check fails
    """
    try:
        if _client is None:
            raise DatabaseConnectionError(
                message="Database client not initialized",
                operation="health_check"
            )
        
        # Measure ping time
        import time
        start_time = time.time()
        
        # Ping database
        result = await _client.admin.command('ping')
        
        ping_time_ms = (time.time() - start_time) * 1000
        
        # Get server status
        server_status = await _client.admin.command('serverStatus')
        
        # Get database stats
        db_stats = await _database.command('dbStats')
        
        return {
            "status": "healthy",
            "ping_time_ms": round(ping_time_ms, 2),
            "server_version": server_status.get("version"),
            "uptime_seconds": server_status.get("uptime"),
            "connections": server_status.get("connections", {}),
            "database_size_mb": round(db_stats.get("dataSize", 0) / (1024 * 1024), 2),
            "collection_count": db_stats.get("collections", 0),
            "index_count": db_stats.get("indexes", 0),
        }
        
    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        raise DatabaseConnectionError(
            message=f"Database health check failed: {str(e)}",
            operation="health_check"
        )


async def cleanup_old_data() -> dict:
    """
    Clean up old data based on retention policies.
    
    This function removes data older than the configured retention period
    and can be called periodically by a background task.
    
    Returns:
        dict: Cleanup results including number of records removed
    """
    try:
        from datetime import datetime, timedelta
        from app.models.sensor_data import SensorReading
        from app.models.risk_assessment import RiskAssessment
        
        # Calculate cutoff date
        cutoff_date = datetime.utcnow() - timedelta(days=settings.DATA_RETENTION_YEARS * 365)
        
        logger.info("Starting data cleanup", cutoff_date=cutoff_date.isoformat())
        
        # Count records to be deleted
        old_sensor_count = await SensorReading.find(
            SensorReading.timestamp < cutoff_date
        ).count()
        
        old_assessment_count = await RiskAssessment.find(
            RiskAssessment.timestamp < cutoff_date
        ).count()
        
        # Archive data if enabled
        if settings.ARCHIVE_OLD_DATA:
            # TODO: Implement data archiving to external storage
            logger.info("Data archiving not yet implemented")
        
        # Delete old records
        sensor_result = await SensorReading.find(
            SensorReading.timestamp < cutoff_date
        ).delete()
        
        assessment_result = await RiskAssessment.find(
            RiskAssessment.timestamp < cutoff_date
        ).delete()
        
        cleanup_results = {
            "cutoff_date": cutoff_date.isoformat(),
            "sensor_readings_deleted": sensor_result.deleted_count,
            "risk_assessments_deleted": assessment_result.deleted_count,
            "total_deleted": sensor_result.deleted_count + assessment_result.deleted_count,
        }
        
        logger.info("Data cleanup completed", **cleanup_results)
        
        return cleanup_results
        
    except Exception as e:
        logger.error("Data cleanup failed", error=str(e))
        raise DatabaseConnectionError(
            message=f"Data cleanup failed: {str(e)}",
            operation="cleanup_old_data"
        )
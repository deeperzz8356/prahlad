"""
Advanced Connection Pool Manager for MongoDB Atlas
Handles multiple concurrent connections and provides fallback support
"""

import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
import pymongo

logger = logging.getLogger(__name__)


class ConnectionPoolManager:
    """
    Manages MongoDB connection pool with:
    - Automatic retry logic
    - Connection health checks
    - Fallback support
    - Multiple concurrent connections
    """
    
    _instance: Optional['ConnectionPoolManager'] = None
    _lock = asyncio.Lock()
    
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.client: Optional[AsyncIOMotorClient] = None
        self.database: Optional[AsyncIOMotorDatabase] = None
        self.is_connected = False
        self.last_health_check: Optional[datetime] = None
        self.connection_attempts = 0
        self.max_retries = 3
        self.health_check_interval = 60  # seconds
        
    @classmethod
    async def get_instance(cls, connection_string: str) -> 'ConnectionPoolManager':
        """Get or create singleton instance"""
        if cls._instance is None:
            async with cls._lock:
                if cls._instance is None:
                    cls._instance = cls(connection_string)
                    await cls._instance._connect()
        return cls._instance
    
    async def _connect(self) -> bool:
        """Establish connection with retry logic"""
        for attempt in range(self.max_retries):
            try:
                logger.info(f"🔗 MongoDB connection attempt {attempt + 1}/{self.max_retries}")
                
                self.client = AsyncIOMotorClient(
                    self.connection_string,
                    serverSelectionTimeoutMS=60000,
                    connectTimeoutMS=60000,
                    socketTimeoutMS=60000,
                    maxPoolSize=50,  # Support multiple concurrent connections
                    minPoolSize=2,
                    maxIdleTimeMS=45000,
                    retryWrites=True,
                    retryReads=True,
                    appName="confined-space-backend",
                    waitQueueTimeoutMS=60000,  # Wait up to 60s for connection
                )
                
                # Test connection
                await asyncio.wait_for(
                    self.client.admin.command('ping'),
                    timeout=30
                )
                
                self.database = self.client['confined-space']
                self.is_connected = True
                self.last_health_check = datetime.utcnow()
                logger.info("✅ MongoDB connection established")
                
                # Log pool info
                logger.info(f"📊 Connection Pool: maxPoolSize=50, minPoolSize=2")
                logger.info(f"⚙️  Retry Settings: retryWrites=true, retryReads=true")
                
                return True
                
            except asyncio.TimeoutError:
                logger.warning(f"⏱️  Connection timeout on attempt {attempt + 1}")
                self.connection_attempts += 1
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(10 * (attempt + 1))  # Exponential backoff
                    
            except Exception as e:
                logger.error(f"❌ Connection error: {e}")
                self.connection_attempts += 1
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(10 * (attempt + 1))
        
        self.is_connected = False
        return False
    
    async def health_check(self) -> bool:
        """Check connection health"""
        if not self.is_connected:
            return False
        
        # Only check every interval
        if self.last_health_check:
            if datetime.utcnow() - self.last_health_check < timedelta(seconds=self.health_check_interval):
                return True
        
        try:
            await asyncio.wait_for(
                self.client.admin.command('ping'),
                timeout=10
            )
            self.last_health_check = datetime.utcnow()
            return True
        except Exception as e:
            logger.warning(f"⚠️  Health check failed: {e}")
            self.is_connected = False
            return False
    
    def get_database(self) -> Optional[AsyncIOMotorDatabase]:
        """Get database instance"""
        if self.is_connected:
            return self.database
        return None
    
    @asynccontextmanager
    async def get_connection(self):
        """Context manager for safe connection handling"""
        if not await self.health_check():
            raise ConnectionError("MongoDB connection not available")
        
        try:
            yield self.database
        except Exception as e:
            logger.error(f"Connection error during operation: {e}")
            raise
    
    async def close(self):
        """Close connection and cleanup"""
        if self.client:
            self.client.close()
            self.is_connected = False
            logger.info("🔌 MongoDB connection closed")
    
    async def get_pool_stats(self) -> Dict[str, Any]:
        """Get connection pool statistics"""
        try:
            if not self.is_connected:
                return {"status": "disconnected"}
            
            # Get server info
            server_info = await self.client.server_info()
            
            return {
                "status": "connected",
                "mongodb_version": server_info.get('version', 'unknown'),
                "connection_attempts": self.connection_attempts,
                "max_pool_size": 50,
                "min_pool_size": 2,
                "retry_writes": True,
                "retry_reads": True,
            }
        except Exception as e:
            logger.error(f"Error getting pool stats: {e}")
            return {"status": "error", "message": str(e)}


class MultiLocationConnectionManager:
    """
    Manages connections for multiple confined space locations
    Provides location-specific collection access
    """
    
    def __init__(self, pool_manager: ConnectionPoolManager):
        self.pool = pool_manager
        self.location_caches: Dict[str, Any] = {}
    
    async def get_latest_assessment(self, location_id: str) -> Optional[Dict]:
        """Get latest risk assessment for location"""
        db = self.pool.get_database()
        if not db:
            return None
        
        try:
            async with self.pool.get_connection() as conn:
                result = await conn['riskassessments'].find_one(
                    {'location_id': location_id},
                    sort=[('timestamp', -1)]
                )
                return result
        except Exception as e:
            logger.error(f"Error getting assessment for {location_id}: {e}")
            return None
    
    async def get_historical_data(self, location_id: str, days: int = 7) -> list:
        """Get historical risk assessments"""
        db = self.pool.get_database()
        if not db:
            return []
        
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            async with self.pool.get_connection() as conn:
                cursor = conn['riskassessments'].find({
                    'location_id': location_id,
                    'timestamp': {'$gte': start_date}
                }).sort('timestamp', -1)
                
                return await cursor.to_list(length=None)
        except Exception as e:
            logger.error(f"Error getting historical data for {location_id}: {e}")
            return []
    
    async def get_emergency_events(self, location_id: str, days: int = 7) -> list:
        """Get emergency events for location"""
        db = self.pool.get_database()
        if not db:
            return []
        
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            async with self.pool.get_connection() as conn:
                cursor = conn['emergencyevents'].find({
                    'location_id': location_id,
                    'timestamp': {'$gte': start_date}
                }).sort('timestamp', -1)
                
                return await cursor.to_list(length=None)
        except Exception as e:
            logger.error(f"Error getting emergency events for {location_id}: {e}")
            return []
    
    async def get_all_locations_latest(self) -> Dict[str, Dict]:
        """Get latest assessment for all locations"""
        db = self.pool.get_database()
        if not db:
            return {}
        
        try:
            async with self.pool.get_connection() as conn:
                # Get latest for each location
                pipeline = [
                    {'$sort': {'timestamp': -1}},
                    {'$group': {
                        '_id': '$location_id',
                        'latest': {'$first': '$$ROOT'}
                    }},
                ]
                
                cursor = conn['riskassessments'].aggregate(pipeline)
                results = await cursor.to_list(length=None)
                
                return {r['_id']: r['latest'] for r in results}
        except Exception as e:
            logger.error(f"Error getting all locations: {e}")
            return {}

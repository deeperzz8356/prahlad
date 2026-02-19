"""
Robust MongoDB Atlas Seeding Script with Connection Pooling

This script:
1. Connects to MongoDB Atlas with retry logic
2. Creates collections with proper indexes
3. Seeds realistic mock data
4. Handles multiple concurrent connections
5. Provides detailed logging

Usage:
    python seed_atlas_full.py
"""

import asyncio
import os
import sys
from datetime import datetime, timedelta
import random
from pathlib import Path

# Set higher timeouts for network
os.environ['PYMONGO_ALLOW_FORK'] = 'false'

import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add backend to path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING
import pymongo
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# MongoDB Atlas connection settings with retry logic
class MongoDBConnector:
    def __init__(self, connection_string: str, max_retries: int = 3, retry_delay: int = 5):
        self.connection_string = connection_string
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.client = None
        self.db = None

    async def connect(self) -> AsyncIOMotorDatabase:
        """Connect to MongoDB with retry logic"""
        logger.info(f"🔗 Using connection string: {self.connection_string[:50]}...")
        for attempt in range(self.max_retries):
            try:
                logger.info(f"📡 Connection attempt {attempt + 1}/{self.max_retries}...")
                
                # Use higher timeouts and connection pooling
                self.client = AsyncIOMotorClient(
                    self.connection_string,
                    serverSelectionTimeoutMS=60000,  # 60 seconds
                    connectTimeoutMS=60000,
                    socketTimeoutMS=60000,
                    maxPoolSize=10,
                    minPoolSize=2,
                    maxIdleTimeMS=60000,
                    retryWrites=True,
                    retryReads=True,
                    appName="confined-space-backend",
                )
                
                # Test connection
                await asyncio.wait_for(
                    self.client.admin.command('ping'),
                    timeout=30
                )
                
                logger.info("✅ Successfully connected to MongoDB Atlas!")
                self.db = self.client['confined-space']
                return self.db
                
            except asyncio.TimeoutError:
                logger.warning(f"⏱️ Connection timeout on attempt {attempt + 1}")
                if attempt < self.max_retries - 1:
                    logger.info(f"⏳ Waiting {self.retry_delay}s before retry...")
                    await asyncio.sleep(self.retry_delay)
            except Exception as e:
                logger.error(f"❌ Connection error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    logger.info(f"⏳ Waiting {self.retry_delay}s before retry...")
                    await asyncio.sleep(self.retry_delay)
        
        raise ConnectionError("Failed to connect to MongoDB Atlas after all retries")

    async def close(self):
        """Close connection"""
        if self.client:
            self.client.close()
            logger.info("🔌 Connection closed")


async def create_collections_with_indexes(db: AsyncIOMotorDatabase):
    """Create collections with proper indexes"""
    logger.info("\n📋 Creating collections and indexes...")
    
    try:
        # Drop existing collections to start fresh
        for collection_name in ['sensorreadings', 'riskassessments', 'emergencyevents']:
            try:
                await db[collection_name].drop()
                logger.info(f"  🗑️ Dropped existing {collection_name}")
            except:
                pass
        
        # Create sensorreadings collection with indexes
        logger.info("  📍 Creating sensorreadings collection...")
        await db.create_collection('sensorreadings')
        await db['sensorreadings'].create_index([('location_id', ASCENDING), ('timestamp', DESCENDING)])
        await db['sensorreadings'].create_index([('timestamp', DESCENDING)])
        logger.info("    ✅ Indexes created for sensorreadings")
        
        # Create riskassessments collection with indexes
        logger.info("  📍 Creating riskassessments collection...")
        await db.create_collection('riskassessments')
        await db['riskassessments'].create_index([('location_id', ASCENDING), ('timestamp', DESCENDING)])
        await db['riskassessments'].create_index([('risk_score', ASCENDING)])
        await db['riskassessments'].create_index([('timestamp', DESCENDING)])
        logger.info("    ✅ Indexes created for riskassessments")
        
        # Create emergencyevents collection with indexes
        logger.info("  📍 Creating emergencyevents collection...")
        await db.create_collection('emergencyevents')
        await db['emergencyevents'].create_index([('location_id', ASCENDING), ('timestamp', DESCENDING)])
        await db['emergencyevents'].create_index([('status', ASCENDING)])
        logger.info("    ✅ Indexes created for emergencyevents")
        
        logger.info("✅ All collections created successfully")
        
    except Exception as e:
        logger.error(f"❌ Error creating collections: {e}")
        raise


async def seed_sensor_readings(db: AsyncIOMotorDatabase, count: int = 100):
    """Seed sensor readings with realistic data"""
    logger.info(f"\n📊 Seeding {count} sensor readings...")
    
    readings = []
    base_time = datetime.utcnow()
    locations = ['site-001', 'site-002', 'site-003']
    
    for i in range(count):
        timestamp = base_time - timedelta(minutes=i * 2)  # Every 2 minutes
        location = random.choice(locations)
        
        # Realistic sensor values
        methane = random.uniform(800, 4000)
        h2s = random.uniform(10, 80)
        oxygen = random.uniform(19.5, 21.5)
        co = random.uniform(0, 5)
        temp = random.uniform(15, 30)
        humidity = random.uniform(30, 90)
        water = random.uniform(0, 50)
        
        # 15% chance of concerning readings
        if random.random() < 0.15:
            methane = random.uniform(8000, 20000)
            h2s = random.uniform(100, 250)
            oxygen = random.uniform(17, 19)
        
        reading = {
            'timestamp': timestamp,
            'location_id': location,
            'methane_ppm': round(methane, 2),
            'hydrogen_sulfide_ppm': round(h2s, 2),
            'carbon_monoxide_ppm': round(co, 2),
            'oxygen_percent': round(oxygen, 2),
            'temperature_celsius': round(temp, 2),
            'humidity_percent': round(humidity, 2),
            'pressure_hpa': round(random.uniform(990, 1030), 2),
            'water_level_cm': round(water, 2),
            'device_id': f"sensor-{random.randint(1, 10):02d}",
            'signal_strength': random.randint(40, 100),
            'battery_level': random.randint(20, 100),
            'data_quality_score': round(random.uniform(0.8, 1.0), 2),
        }
        readings.append(reading)
    
    # Batch insert for performance
    try:
        result = await db['sensorreadings'].insert_many(readings, ordered=False)
        logger.info(f"  ✅ Inserted {len(result.inserted_ids)} sensor readings")
    except Exception as e:
        logger.error(f"  ❌ Error inserting sensor readings: {e}")
        raise


async def seed_risk_assessments(db: AsyncIOMotorDatabase):
    """Seed risk assessments matching sensor readings"""
    logger.info("\n🎯 Seeding risk assessments...")
    
    # Get all sensor readings
    readings = await db['sensorreadings'].find().to_list(None)
    logger.info(f"  Found {len(readings)} sensor readings to assess")
    
    assessments = []
    
    for reading in readings:
        methane = reading['methane_ppm']
        h2s = reading['hydrogen_sulfide_ppm']
        oxygen = reading['oxygen_percent']
        
        # Calculate risk score
        if methane < 5000:
            methane_risk = (methane / 5000) * 30
        elif methane < 15000:
            methane_risk = 30 + ((methane - 5000) / 10000) * 40
        else:
            methane_risk = 100
        
        if h2s < 100:
            h2s_risk = (h2s / 100) * 25
        elif h2s < 300:
            h2s_risk = 25 + ((h2s - 100) / 200) * 50
        else:
            h2s_risk = 100
        
        oxygen_risk = 30 if (oxygen < 19.5 or oxygen > 23.5) else 0
        
        risk_score = int(min(100, methane_risk * 0.35 + h2s_risk * 0.35 + oxygen_risk * 0.30))
        
        # Determine decision
        if risk_score <= 30:
            decision = 'ALLOWED'
            status = 'SAFE'
        elif risk_score <= 70:
            decision = 'CAUTION'
            status = 'WARNING'
        else:
            decision = 'DENIED'
            status = 'CRITICAL'
        
        assessment = {
            'timestamp': reading['timestamp'],
            'location_id': reading['location_id'],
            'sensor_reading_id': str(reading['_id']),
            'risk_score': risk_score,
            'entry_decision': decision,
            'risk_level': status,
            'status': status,
            'confidence': round(random.uniform(0.85, 0.99), 3),
            'overall_confidence': round(random.uniform(0.85, 0.99), 3),
            'risk_factors': [
                {
                    'factor_name': 'Methane',
                    'value': methane,
                    'risk_contribution': methane_risk * 0.35,
                    'severity': 'high' if methane > 5000 else 'low',
                },
                {
                    'factor_name': 'Hydrogen Sulfide',
                    'value': h2s,
                    'risk_contribution': h2s_risk * 0.35,
                    'severity': 'high' if h2s > 100 else 'low',
                },
                {
                    'factor_name': 'Oxygen',
                    'value': oxygen,
                    'risk_contribution': oxygen_risk * 0.30,
                    'severity': 'critical' if oxygen < 19.5 or oxygen > 23.5 else 'low',
                },
            ],
            'contributing_factors': [
                f"Methane: {methane:.1f} ppm",
                f"H2S: {h2s:.1f} ppm",
                f"Oxygen: {oxygen:.1f}%",
            ],
            'recommendations': [
                'Ensure proper ventilation' if methane > 3000 else 'Monitor methane',
                'Check H2S sensors' if h2s > 80 else 'H2S nominal',
                'Verify oxygen levels' if oxygen < 19.5 or oxygen > 23.5 else 'Oxygen OK',
            ],
            'sensor_reading': {
                'methane_ppm': methane,
                'hydrogen_sulfide_ppm': h2s,
                'oxygen_percent': oxygen,
                'temperature_celsius': reading['temperature_celsius'],
                'humidity_percent': reading['humidity_percent'],
                'water_level_cm': reading['water_level_cm'],
            },
            'model_metrics': {
                'model_version': '1.0.0',
                'model_type': 'gradient_boosting',
                'processing_time_ms': round(random.uniform(15, 100), 2),
                'confidence_score': round(random.uniform(0.85, 0.99), 3),
                'feature_importance': {
                    'methane': 0.35,
                    'hydrogen_sulfide': 0.35,
                    'oxygen': 0.30,
                },
            },
        }
        assessments.append(assessment)
    
    # Batch insert
    try:
        result = await db['riskassessments'].insert_many(assessments, ordered=False)
        logger.info(f"  ✅ Inserted {len(result.inserted_ids)} risk assessments")
    except Exception as e:
        logger.error(f"  ❌ Error inserting assessments: {e}")
        raise


async def seed_emergency_events(db: AsyncIOMotorDatabase):
    """Seed emergency events"""
    logger.info("\n⚠️  Seeding emergency events...")
    
    base_time = datetime.utcnow()
    locations = ['site-001', 'site-002', 'site-003']
    
    events = [
        {
            'timestamp': base_time - timedelta(hours=5),
            'location_id': locations[0],
            'event_type': 'HIGH_METHANE_DETECTION',
            'severity': 'CRITICAL',
            'message': 'Methane exceeded 15000 ppm',
            'triggered_by': 'sensor-001',
            'corrective_actions': ['EVACUATE', 'VENTILATE', 'SOUND_ALARM'],
            'status': 'RESOLVED',
        },
        {
            'timestamp': base_time - timedelta(hours=3),
            'location_id': locations[1],
            'event_type': 'LOW_OXYGEN',
            'severity': 'CRITICAL',
            'message': 'Oxygen below 19.5%',
            'triggered_by': 'sensor-002',
            'corrective_actions': ['SUSPEND_ENTRY', 'EMERGENCY_VENTILATION'],
            'status': 'RESOLVED',
        },
        {
            'timestamp': base_time - timedelta(hours=1),
            'location_id': locations[2],
            'event_type': 'HIGH_H2S_DETECTION',
            'severity': 'CRITICAL',
            'message': 'H2S exceeded 100 ppm',
            'triggered_by': 'sensor-003',
            'corrective_actions': ['EVACUATE', 'SOUND_ALARM'],
            'status': 'RESOLVED',
        },
        {
            'timestamp': base_time - timedelta(minutes=30),
            'location_id': locations[0],
            'event_type': 'SENSOR_MALFUNCTION',
            'severity': 'HIGH',
            'message': 'Sensor signal lost',
            'triggered_by': 'sensor-004',
            'corrective_actions': ['CHECK_SENSOR', 'REPLACE_BATTERY'],
            'status': 'ACTIVE',
        },
    ]
    
    try:
        result = await db['emergencyevents'].insert_many(events, ordered=False)
        logger.info(f"  ✅ Inserted {len(result.inserted_ids)} emergency events")
    except Exception as e:
        logger.error(f"  ❌ Error inserting events: {e}")
        raise


async def verify_data(db: AsyncIOMotorDatabase):
    """Verify data was inserted correctly"""
    logger.info("\n📈 Verifying data...")
    
    try:
        sensors_count = await db['sensorreadings'].count_documents({})
        assessments_count = await db['riskassessments'].count_documents({})
        events_count = await db['emergencyevents'].count_documents({})
        
        logger.info(f"  📊 Sensor Readings: {sensors_count}")
        logger.info(f"  🎯 Risk Assessments: {assessments_count}")
        logger.info(f"  ⚠️  Emergency Events: {events_count}")
        
        # Show sample data
        logger.info("\n📌 Sample Data:")
        latest = await db['riskassessments'].find_one(sort=[('timestamp', -1)])
        if latest:
            logger.info(f"  Latest Assessment:")
            logger.info(f"    - Risk Score: {latest['risk_score']}")
            logger.info(f"    - Decision: {latest['entry_decision']}")
            logger.info(f"    - Location: {latest['location_id']}")
            logger.info(f"    - Methane: {latest['sensor_reading']['methane_ppm']} ppm")
            logger.info(f"    - H2S: {latest['sensor_reading']['hydrogen_sulfide_ppm']} ppm")
            logger.info(f"    - Oxygen: {latest['sensor_reading']['oxygen_percent']}%")
        
        return sensors_count > 0 and assessments_count > 0
        
    except Exception as e:
        logger.error(f"  ❌ Error verifying data: {e}")
        return False


async def main():
    """Main seeding function"""
    connector = None
    
    try:
        logger.info("=" * 70)
        logger.info("🚀 MONGODB ATLAS SEEDING - ROBUST CONNECTOR")
        logger.info("=" * 70)
        
        # Get connection string from environment
        connection_string = os.getenv('MONGODB_URL')
        
        if not connection_string:
            logger.error("❌ MONGODB_URL not found in environment variables!")
            logger.error("   Please check your .env file exists and has MONGODB_URL set")
            return 1
        
        logger.info(f"\n🔗 Connection String: {connection_string[:50]}...")
        
        # Connect with retry logic
        connector = MongoDBConnector(connection_string, max_retries=3, retry_delay=10)
        db = await connector.connect()
        
        # Create collections
        await create_collections_with_indexes(db)
        
        # Seed data
        await seed_sensor_readings(db, count=100)
        await seed_risk_assessments(db)
        await seed_emergency_events(db)
        
        # Verify
        success = await verify_data(db)
        
        if success:
            logger.info("\n" + "=" * 70)
            logger.info("✨ SEEDING COMPLETED SUCCESSFULLY!")
            logger.info("=" * 70)
            logger.info("\n🎯 Next Steps:")
            logger.info("  1. Start backend: python main.py")
            logger.info("  2. Open: http://localhost:5174/")
            logger.info("  3. Dashboard will show REAL data from MongoDB Atlas!")
            logger.info("\n💡 Tips:")
            logger.info("  - Collections auto-scale on Atlas")
            logger.info("  - Data persists across restarts")
            logger.info("  - Multiple connections supported")
            logger.info("=" * 70)
            return 0
        else:
            logger.error("\n❌ Data verification failed")
            return 1
            
    except Exception as e:
        logger.error(f"\n❌ FATAL ERROR: {e}")
        logger.error("\n🔧 Troubleshooting:")
        logger.error("  1. Check internet connection")
        logger.error("  2. Verify MongoDB Atlas is running")
        logger.error("  3. Check IP whitelist at: https://cloud.mongodb.com/")
        logger.error("  4. Verify credentials in connection string")
        logger.error("  5. Try changing DNS to 8.8.8.8")
        return 1
        
    finally:
        if connector:
            await connector.close()


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)

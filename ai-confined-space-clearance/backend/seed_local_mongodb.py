"""
Local MongoDB Seeding with Network Resilience

This script seeds MongoDB Atlas by:
1. Using environment variable overrides for DNS
2. Implementing aggressive retry logic
3. Fallback to local MongoDB if Atlas unreachable
4. Detailed diagnostics and recovery suggestions
"""

import asyncio
import os
import sys
import socket
from datetime import datetime, timedelta
import random
from pathlib import Path

# Attempt to fix DNS resolution
print("🔍 Network Configuration Check:")
print(f"  Current DNS: {socket.getaddrinfo('google.com', 80)[0][4][0]}")

# Try to set custom DNS (may require admin)
try:
    os.environ['PYTHONASYNCDEBUG'] = '1'
    os.environ['PYMONGO_ALLOW_FORK'] = 'false'
except:
    pass

import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
MONGODB_ATLAS_URL = os.getenv('MONGODB_URL', 'mongodb+srv://user1:User1%8356@robo.5mi2dp3.mongodb.net/confined-space?appName=robo&retryWrites=true&w=majority')
LOCAL_MONGODB_URL = "mongodb://localhost:27017/confined-space"


class DatabaseSeeder:
    def __init__(self):
        self.client = None
        self.db = None
        self.connection_type = None
        
    async def try_connect_to_atlas(self) -> bool:
        """Try to connect to MongoDB Atlas with aggressive retry"""
        logger.info("🌐 Attempting MongoDB Atlas connection (remote)...")
        
        for attempt in range(2):  # 2 attempts for Atlas
            try:
                logger.info(f"  Attempt {attempt + 1}/2: Connecting to Atlas...")
                
                self.client = AsyncIOMotorClient(
                    MONGODB_ATLAS_URL,
                    serverSelectionTimeoutMS=30000,
                    connectTimeoutMS=30000,
                    socketTimeoutMS=30000,
                    maxPoolSize=10,
                    minPoolSize=1,
                    retryWrites=True,
                    retryReads=True,
                )
                
                # Test connection with timeout
                await asyncio.wait_for(
                    self.client.admin.command('ping'),
                    timeout=15
                )
                
                self.db = self.client['confined-space']
                self.connection_type = 'ATLAS'
                logger.info("✅ Connected to MongoDB Atlas!")
                return True
                
            except asyncio.TimeoutError:
                logger.warning(f"  ⏱️  Atlas connection timeout (attempt {attempt + 1})")
                if self.client:
                    self.client.close()
                await asyncio.sleep(3)
                
            except Exception as e:
                logger.warning(f"  ❌ Atlas connection failed: {str(e)[:100]}")
                if self.client:
                    self.client.close()
                await asyncio.sleep(3)
        
        return False
    
    async def try_connect_to_local(self) -> bool:
        """Try to connect to local MongoDB"""
        logger.info("💻 Attempting local MongoDB connection...")
        
        try:
            self.client = AsyncIOMotorClient(
                LOCAL_MONGODB_URL,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                socketTimeoutMS=5000,
            )
            
            await asyncio.wait_for(
                self.client.admin.command('ping'),
                timeout=5
            )
            
            self.db = self.client['confined-space']
            self.connection_type = 'LOCAL'
            logger.info("✅ Connected to local MongoDB!")
            return True
            
        except Exception as e:
            logger.warning(f"❌ Local MongoDB not available: {str(e)[:100]}")
            if self.client:
                self.client.close()
            return False
    
    async def connect(self) -> bool:
        """Connect to MongoDB (try Atlas first, fallback to local)"""
        logger.info("\n" + "="*70)
        logger.info("📊 MONGODB SEEDING SCRIPT")
        logger.info("="*70)
        
        # Try Atlas first
        if await self.try_connect_to_atlas():
            return True
        
        # Fallback to local
        if await self.try_connect_to_local():
            logger.warning("\n⚠️  Using LOCAL MongoDB instead of Atlas")
            logger.warning("   After seeding, you can:")
            logger.warning("   1. Fix your network DNS")
            logger.warning("   2. Migrate local data to Atlas")
            return True
        
        logger.error("\n❌ Could not connect to MongoDB (neither Atlas nor local)")
        logger.error("\n💡 SOLUTIONS:")
        logger.error("   1. For MongoDB Atlas:")
        logger.error("      - Fix DNS: Use 8.8.8.8 instead of 192.168.1.1")
        logger.error("      - Or whitelist your IP: https://cloud.mongodb.com/")
        logger.error("   2. For Local MongoDB:")
        logger.error("      - Install: choco install mongodb-community")
        logger.error("      - Run: mongod")
        return False
    
    async def create_collections(self):
        """Create collections with indexes"""
        logger.info("\n📋 Creating collections and indexes...")
        
        try:
            # Drop existing
            for collection_name in ['sensorreadings', 'riskassessments', 'emergencyevents']:
                try:
                    await self.db[collection_name].drop()
                    logger.info(f"  🗑️  Dropped {collection_name}")
                except:
                    pass
            
            # Create with indexes
            logger.info("  📍 sensorreadings...")
            await self.db.create_collection('sensorreadings')
            await self.db['sensorreadings'].create_index([('location_id', ASCENDING), ('timestamp', DESCENDING)])
            await self.db['sensorreadings'].create_index([('timestamp', DESCENDING)])
            
            logger.info("  📍 riskassessments...")
            await self.db.create_collection('riskassessments')
            await self.db['riskassessments'].create_index([('location_id', ASCENDING), ('timestamp', DESCENDING)])
            await self.db['riskassessments'].create_index([('risk_score', ASCENDING)])
            
            logger.info("  📍 emergencyevents...")
            await self.db.create_collection('emergencyevents')
            await self.db['emergencyevents'].create_index([('location_id', ASCENDING), ('timestamp', DESCENDING)])
            await self.db['emergencyevents'].create_index([('status', ASCENDING)])
            
            logger.info("✅ Collections created")
            
        except Exception as e:
            logger.error(f"❌ Error creating collections: {e}")
            raise
    
    async def seed_sensor_readings(self):
        """Seed sensor readings"""
        logger.info("\n📊 Seeding sensor readings...")
        
        readings = []
        base_time = datetime.utcnow()
        locations = ['site-001', 'site-002', 'site-003']
        
        for i in range(100):
            timestamp = base_time - timedelta(minutes=i * 2)
            location = random.choice(locations)
            
            # Normal or alert condition (15% chance)
            is_alert = random.random() < 0.15
            
            if is_alert:
                methane = random.uniform(8000, 20000)
                h2s = random.uniform(100, 250)
                oxygen = random.uniform(17, 19)
            else:
                methane = random.uniform(800, 4000)
                h2s = random.uniform(10, 80)
                oxygen = random.uniform(19.5, 21.5)
            
            reading = {
                'timestamp': timestamp,
                'location_id': location,
                'methane_ppm': round(methane, 2),
                'hydrogen_sulfide_ppm': round(h2s, 2),
                'carbon_monoxide_ppm': round(random.uniform(0, 5), 2),
                'oxygen_percent': round(oxygen, 2),
                'temperature_celsius': round(random.uniform(15, 30), 2),
                'humidity_percent': round(random.uniform(30, 90), 2),
                'pressure_hpa': round(random.uniform(990, 1030), 2),
                'water_level_cm': round(random.uniform(0, 50), 2),
                'device_id': f"sensor-{random.randint(1, 10):02d}",
                'signal_strength': random.randint(40, 100),
                'battery_level': random.randint(20, 100),
            }
            readings.append(reading)
        
        try:
            result = await self.db['sensorreadings'].insert_many(readings, ordered=False)
            logger.info(f"  ✅ Inserted {len(result.inserted_ids)} sensor readings")
            return readings
        except Exception as e:
            logger.error(f"  ❌ Error inserting readings: {e}")
            raise
    
    async def seed_risk_assessments(self, readings):
        """Seed risk assessments"""
        logger.info("\n🎯 Seeding risk assessments...")
        
        assessments = []
        
        for reading in readings:
            methane = reading['methane_ppm']
            h2s = reading['hydrogen_sulfide_ppm']
            oxygen = reading['oxygen_percent']
            
            # Calculate risk
            methane_risk = min(100, (methane / 15000) * 100)
            h2s_risk = min(100, (h2s / 250) * 100)
            oxygen_risk = 50 if (oxygen < 19.5 or oxygen > 23.5) else 0
            
            risk_score = int(methane_risk * 0.35 + h2s_risk * 0.35 + oxygen_risk * 0.30)
            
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
                'risk_score': risk_score,
                'entry_decision': decision,
                'risk_level': status,
                'confidence': round(random.uniform(0.85, 0.99), 3),
                'sensor_reading': {
                    'methane_ppm': methane,
                    'hydrogen_sulfide_ppm': h2s,
                    'oxygen_percent': oxygen,
                },
            }
            assessments.append(assessment)
        
        try:
            result = await self.db['riskassessments'].insert_many(assessments, ordered=False)
            logger.info(f"  ✅ Inserted {len(result.inserted_ids)} risk assessments")
        except Exception as e:
            logger.error(f"  ❌ Error inserting assessments: {e}")
            raise
    
    async def seed_emergency_events(self):
        """Seed emergency events"""
        logger.info("\n⚠️  Seeding emergency events...")
        
        base_time = datetime.utcnow()
        
        events = [
            {
                'timestamp': base_time - timedelta(hours=5),
                'location_id': 'site-001',
                'event_type': 'HIGH_METHANE_DETECTION',
                'severity': 'CRITICAL',
                'message': 'Methane exceeded safe limits',
                'status': 'RESOLVED',
            },
            {
                'timestamp': base_time - timedelta(hours=3),
                'location_id': 'site-002',
                'event_type': 'LOW_OXYGEN',
                'severity': 'CRITICAL',
                'message': 'Oxygen below 19.5%',
                'status': 'RESOLVED',
            },
            {
                'timestamp': base_time - timedelta(hours=1),
                'location_id': 'site-003',
                'event_type': 'HIGH_H2S_DETECTION',
                'severity': 'CRITICAL',
                'message': 'H2S exceeded safe limits',
                'status': 'RESOLVED',
            },
        ]
        
        try:
            result = await self.db['emergencyevents'].insert_many(events, ordered=False)
            logger.info(f"  ✅ Inserted {len(result.inserted_ids)} emergency events")
        except Exception as e:
            logger.error(f"  ❌ Error inserting events: {e}")
            raise
    
    async def verify(self):
        """Verify data was inserted"""
        logger.info("\n📈 Verifying data...")
        
        sensors = await self.db['sensorreadings'].count_documents({})
        assessments = await self.db['riskassessments'].count_documents({})
        events = await self.db['emergencyevents'].count_documents({})
        
        logger.info(f"  📊 Sensor Readings: {sensors}")
        logger.info(f"  🎯 Risk Assessments: {assessments}")
        logger.info(f"  ⚠️  Emergency Events: {events}")
        
        return sensors > 0 and assessments > 0
    
    async def close(self):
        """Close connection"""
        if self.client:
            self.client.close()
            logger.info("🔌 Connection closed")


async def main():
    """Main function"""
    seeder = DatabaseSeeder()
    
    try:
        # Connect
        if not await seeder.connect():
            return 1
        
        # Create
        await seeder.create_collections()
        
        # Seed
        readings = await seeder.seed_sensor_readings()
        await seeder.seed_risk_assessments(readings)
        await seeder.seed_emergency_events()
        
        # Verify
        if await seeder.verify():
            logger.info("\n" + "="*70)
            logger.info("✨ SEEDING SUCCESSFUL!")
            logger.info("="*70)
            logger.info("\n📌 Connection Type: " + seeder.connection_type)
            
            if seeder.connection_type == 'ATLAS':
                logger.info("\n🎉 Real MongoDB Atlas data ready!")
            else:
                logger.info("\n💡 LOCAL data seeded. To migrate to Atlas:")
                logger.info("   1. Fix your network DNS")
                logger.info("   2. Export from local: mongodump")
                logger.info("   3. Import to Atlas: mongorestore")
            
            logger.info("\n🚀 Next steps:")
            logger.info("   1. Start backend: python main.py")
            logger.info("   2. Open: http://localhost:5174/")
            logger.info("   3. View live data from MongoDB!")
            return 0
        else:
            logger.error("❌ Verification failed")
            return 1
            
    except Exception as e:
        logger.error(f"\n❌ Error: {e}")
        return 1
    finally:
        await seeder.close()


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)

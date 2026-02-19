"""
Seed MongoDB Atlas with realistic mock data.

This script populates a MongoDB Atlas cluster with:
- Sensor readings
- Risk assessments  
- Emergency events

Usage:
    python scripts/seed_atlas_data.py

Requirements:
    - MongoDB Atlas cluster running
    - Connection string in .env as MONGODB_URL
    - Network access (IP whitelist)
"""

import asyncio
import os
from datetime import datetime, timedelta
import random
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.core.config import get_settings
from app.models.risk_assessment import (
    RiskAssessment,
    EntryDecision,
    RiskFactor,
    ModelMetrics,
)
from app.models.sensor_data import SensorReading
from app.models.emergency_rules import EmergencyEvent


async def seed_atlas():
    """Seed MongoDB Atlas with test data."""
    
    settings = get_settings()
    
    try:
        print("🔌 Connecting to MongoDB Atlas...")
        print(f"   URL: {settings.MONGODB_URL}")
        
        # Connect to Atlas
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=settings.DATABASE_TIMEOUT_MS,
            connectTimeoutMS=settings.DATABASE_TIMEOUT_MS,
        )
        
        # Verify connection
        await client.admin.command('ping')
        print("✅ Connected to MongoDB Atlas successfully!")
        
        db = client[settings.DATABASE_NAME]
        
        # Initialize Beanie
        await init_beanie(
            database=db,
            document_models=[
                SensorReading,
                RiskAssessment,
                EmergencyEvent,
            ]
        )
        
        # Clear existing data
        print("\n🧹 Clearing existing data...")
        await SensorReading.delete_all()
        await RiskAssessment.delete_all()
        await EmergencyEvent.delete_all()
        print("✅ Cleared existing data")
        
        # Generate sensor readings
        print("\n📊 Generating sensor readings...")
        base_time = datetime.utcnow()
        sensor_readings = []
        
        for i in range(20):
            timestamp = base_time - timedelta(minutes=i * 3)
            
            # Safe readings
            methane = random.uniform(1000, 3000)
            h2s = random.uniform(10, 50)
            oxygen = random.uniform(20, 21)
            temp = random.uniform(20, 25)
            humidity = random.uniform(50, 70)
            water = random.uniform(5, 20)
            
            # Occasional high readings
            if random.random() < 0.1:
                methane = random.uniform(8000, 15000)
                h2s = random.uniform(100, 200)
            
            reading = SensorReading(
                timestamp=timestamp,
                location_id="site-001",
                methane_ppm=round(methane, 2),
                hydrogen_sulfide_ppm=round(h2s, 2),
                oxygen_percent=round(oxygen, 2),
                temperature_celsius=round(temp, 2),
                humidity_percent=round(humidity, 2),
                water_level_cm=round(water, 2),
                device_id=f"sensor-{random.randint(1, 5):03d}",
                signal_strength=random.randint(60, 100),
                battery_level=random.randint(50, 100),
            )
            await reading.insert()
            sensor_readings.append(reading)
        
        print(f"✅ Inserted {len(sensor_readings)} sensor readings")
        
        # Generate risk assessments
        print("\n🎯 Generating risk assessments...")
        
        for reading in sensor_readings:
            methane = reading.methane_ppm
            h2s = reading.hydrogen_sulfide_ppm
            oxygen = reading.oxygen_percent
            
            # Risk scoring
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
            
            oxygen_risk = 20 if (oxygen < 19.5 or oxygen > 23.5) else 0
            
            risk_score = int(min(100, methane_risk * 0.4 + h2s_risk * 0.4 + oxygen_risk * 0.2))
            
            # Entry decision
            if risk_score <= 30:
                entry_decision = EntryDecision.ALLOWED
                status = "SAFE"
            elif risk_score <= 70:
                entry_decision = EntryDecision.CAUTION
                status = "WARNING"
            else:
                entry_decision = EntryDecision.DENIED
                status = "CRITICAL"
            
            risk_factors = [
                RiskFactor(
                    factor_name="Methane",
                    factor_type="Flammable Gas",
                    value=methane,
                    threshold=5000,
                    risk_contribution=methane_risk * 0.4,
                    severity="high" if methane > 5000 else "low",
                    description=f"Methane level at {methane:.1f} ppm",
                ),
                RiskFactor(
                    factor_name="Hydrogen Sulfide",
                    factor_type="Toxic Gas",
                    value=h2s,
                    threshold=100,
                    risk_contribution=h2s_risk * 0.4,
                    severity="high" if h2s > 100 else "low",
                    description=f"H2S level at {h2s:.1f} ppm",
                ),
                RiskFactor(
                    factor_name="Oxygen",
                    factor_type="Atmospheric",
                    value=oxygen,
                    threshold=20.95,
                    risk_contribution=oxygen_risk * 0.2,
                    severity="medium" if oxygen < 19.5 or oxygen > 23.5 else "low",
                    description=f"Oxygen level at {oxygen:.1f}%",
                ),
            ]
            
            assessment = RiskAssessment(
                timestamp=reading.timestamp,
                location_id=reading.location_id,
                sensor_reading_id=str(reading.id),
                risk_score=risk_score,
                entry_decision=entry_decision,
                risk_factors=risk_factors,
                contributing_factors=[
                    f"Methane: {methane:.1f} ppm",
                    f"H2S: {h2s:.1f} ppm",
                    f"Oxygen: {oxygen:.1f}%",
                ],
                model_metrics=ModelMetrics(
                    model_version="1.0.0",
                    model_type="gradient_boosting",
                    feature_count=6,
                    processing_time_ms=round(random.uniform(10, 50), 2),
                    memory_usage_mb=45.2,
                    confidence_score=round(random.uniform(0.85, 0.98), 3),
                    uncertainty_score=round(random.uniform(0.02, 0.15), 3),
                    feature_importance={
                        "methane": 0.35,
                        "hydrogen_sulfide": 0.35,
                        "oxygen": 0.15,
                        "temperature": 0.10,
                        "humidity": 0.05,
                    },
                    anomaly_detected=random.random() < 0.05,
                ),
                overall_confidence=round(random.uniform(0.88, 0.99), 3),
                emergency_override=False,
                hazards=[],
                recommendations=[
                    "Ensure proper ventilation" if methane > 3000 else "Monitor methane levels",
                    "Check H2S sensors daily" if h2s > 50 else "H2S levels nominal",
                    "Verify oxygen enrichment" if oxygen < 19.5 else "Oxygen levels acceptable",
                ],
                status=status,
            )
            await assessment.insert()
        
        print(f"✅ Inserted 20 risk assessments")
        
        # Generate emergency events
        print("\n⚠️  Generating emergency events...")
        
        events = [
            EmergencyEvent(
                timestamp=base_time - timedelta(hours=2),
                location_id="site-001",
                event_type="HIGH_METHANE_DETECTION",
                severity="CRITICAL",
                message="Methane level exceeded 15000 ppm",
                triggered_by="sensor-001",
                corrective_actions=["EVACUATE", "VENTILATE"],
                status="RESOLVED",
            ),
            EmergencyEvent(
                timestamp=base_time - timedelta(hours=1),
                location_id="site-001",
                event_type="LOW_OXYGEN",
                severity="HIGH",
                message="Oxygen level dropped below 19.5%",
                triggered_by="sensor-002",
                corrective_actions=["SUSPEND_ENTRY", "EMERGENCY_VENTILATION"],
                status="RESOLVED",
            ),
            EmergencyEvent(
                timestamp=base_time - timedelta(minutes=30),
                location_id="site-001",
                event_type="HIGH_H2S_DETECTION",
                severity="CRITICAL",
                message="Hydrogen Sulfide level exceeded 100 ppm",
                triggered_by="sensor-003",
                corrective_actions=["EVACUATE", "SOUND_ALARM"],
                status="ACTIVE",
            ),
        ]
        
        for event in events:
            await event.insert()
        
        print(f"✅ Inserted 3 emergency events")
        
        # Print summary
        print("\n" + "=" * 70)
        print("✨ MONGODB ATLAS SEEDING COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        print(f"\n📍 Location: site-001")
        print(f"📊 Sensor Readings: 20")
        print(f"🎯 Risk Assessments: 20")
        print(f"⚠️  Emergency Events: 3")
        print(f"\n🌐 Database: {settings.DATABASE_NAME}")
        print(f"🔗 Cluster: robo.5mi2dp3.mongodb.net")
        print("\n✅ Next: Start the backend!")
        print("   cd backend && python main.py")
        print("=" * 70)
        
        client.close()
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        print("\n⚠️  Troubleshooting:")
        print("   1. Check your internet connection")
        print("   2. Verify MongoDB Atlas cluster is running")
        print("   3. Check IP whitelist in MongoDB Atlas:")
        print("      - Go to: https://cloud.mongodb.com/")
        print("      - Click your cluster > Network Access")
        print("      - Add your IP address (or 0.0.0.0/0 for testing)")
        print("   4. Verify connection string in .env file")
        print("   5. Try: mongosh <connection-string>")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    success = asyncio.run(seed_atlas())
    sys.exit(0 if success else 1)

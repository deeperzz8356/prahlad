"""
MongoDB seed script for populating the database with realistic mock data.

This script initializes the MongoDB database with sample data for:
- Locations
- Sensor readings
- Risk assessments
- Emergency events

Usage:
    python scripts/seed_mongodb.py

Requirements:
    - MongoDB running locally on localhost:27017
    - All backend dependencies installed
"""

import asyncio
from datetime import datetime, timedelta, timezone
import random
from typing import List

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

# Add backend to path
import sys
from pathlib import Path

backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

from app.core.config import Settings
from app.models.risk_assessment import (
    RiskAssessment,
    EntryDecision,
    RiskFactor,
    ModelMetrics,
)
from app.models.sensor_data import SensorReading
from app.models.emergency_rules import EmergencyEvent, EmergencyRules


# Sample locations
LOCATIONS = [
    {
        "location_id": "site-001",
        "name": "Chemical Plant Tank A",
        "description": "Large underground storage tank for chemical processing",
        "coordinates": {"latitude": 40.7128, "longitude": -74.0060},
        "risk_level": "HIGH",
    },
    {
        "location_id": "site-002",
        "name": "Sewage Treatment Facility",
        "description": "Underground chamber for waste processing",
        "coordinates": {"latitude": 40.7580, "longitude": -73.9855},
        "risk_level": "CRITICAL",
    },
    {
        "location_id": "site-003",
        "name": "Oil Refinery Pit",
        "description": "Deep pit in oil refinery for maintenance",
        "coordinates": {"latitude": 40.6892, "longitude": -74.0445},
        "risk_level": "CRITICAL",
    },
]


def generate_sensor_readings() -> List[dict]:
    """Generate realistic sensor readings with temporal variation."""
    readings = []
    base_time = datetime.now(timezone.utc)

    for i in range(20):  # Create 20 readings over the last hour
        timestamp = base_time - timedelta(minutes=i * 3)

        # Safe readings with some variation
        methane = random.uniform(1000, 3000)
        h2s = random.uniform(10, 50)
        co = random.uniform(10, 30)  # Carbon monoxide
        oxygen = random.uniform(20, 21)
        temp = random.uniform(20, 25)
        humidity = random.uniform(50, 70)
        pressure = random.uniform(980, 1020)  # Atmospheric pressure
        water = random.uniform(5, 20)

        # Occasional high readings (simulating alarms)
        if random.random() < 0.1:  # 10% chance of concerning reading
            methane = random.uniform(8000, 15000)
            h2s = random.uniform(100, 200)
            co = random.uniform(100, 200)

        readings.append(
            {
                "timestamp": timestamp,
                "location_id": random.choice([loc["location_id"] for loc in LOCATIONS]),
                "methane_ppm": round(methane, 2),
                "hydrogen_sulfide_ppm": round(h2s, 2),
                "carbon_monoxide_ppm": round(co, 2),
                "oxygen_percent": round(oxygen, 2),
                "temperature_celsius": round(temp, 2),
                "humidity_percent": round(humidity, 2),
                "pressure_hpa": round(pressure, 2),
                "water_level_cm": round(water, 2),
                "device_id": f"sensor-{random.randint(1, 5):03d}",
                "signal_strength": random.randint(60, 100),
                "battery_level": random.randint(50, 100),
            }
        )

    return readings


def generate_risk_assessments(sensor_readings: List[dict]) -> List[dict]:
    """Generate risk assessments based on sensor readings."""
    assessments = []

    for reading in sensor_readings:
        # Simple risk scoring algorithm
        methane = reading["methane_ppm"]
        h2s = reading["hydrogen_sulfide_ppm"]
        oxygen = reading["oxygen_percent"]

        risk_score = 0

        # Methane risk
        if methane < 5000:
            methane_risk = (methane / 5000) * 30
        elif methane < 15000:
            methane_risk = 30 + ((methane - 5000) / 10000) * 40
        else:
            methane_risk = 100

        # H2S risk
        if h2s < 100:
            h2s_risk = (h2s / 100) * 25
        elif h2s < 300:
            h2s_risk = 25 + ((h2s - 100) / 200) * 50
        else:
            h2s_risk = 100

        # Oxygen risk
        if oxygen < 19.5 or oxygen > 23.5:
            oxygen_risk = 20
        else:
            oxygen_risk = 0

        risk_score = min(100, (methane_risk * 0.4 + h2s_risk * 0.4 + oxygen_risk * 0.2))
        risk_score = int(risk_score)

        # Determine entry decision
        if risk_score <= 30:
            entry_decision = EntryDecision.ALLOWED
            status = "SAFE"
        elif risk_score <= 70:
            entry_decision = EntryDecision.CAUTION
            status = "WARNING"
        else:
            entry_decision = EntryDecision.DENIED
            status = "CRITICAL"

        # Create risk factors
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

        processing_time = round(random.uniform(10, 50), 2)

        assessment = {
            "timestamp": reading["timestamp"],
            "location_id": reading["location_id"],
            "sensor_reading_id": str(reading.get("_id", "")),
            "risk_score": risk_score,
            "entry_decision": entry_decision,
            "risk_factors": risk_factors,
            "contributing_factors": [
                f"Methane: {methane:.1f} ppm",
                f"H2S: {h2s:.1f} ppm",
                f"Oxygen: {oxygen:.1f}%",
            ],
            "model_metrics": ModelMetrics(
                model_version="1.0.0",
                model_type="gradient_boosting",
                feature_count=6,
                processing_time_ms=processing_time,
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
            ).model_dump(),
            "processing_time_ms": processing_time,
            "overall_confidence": round(random.uniform(0.88, 0.99), 3),
            "emergency_override": False,
        }

        assessments.append(assessment)

    return assessments


def generate_emergency_events() -> List[dict]:
    """Generate sample emergency events."""
    base_time = datetime.now(timezone.utc)
    events = [
        {
            "timestamp": base_time - timedelta(hours=2),
            "location_id": "site-001",
            "device_id": "sensor-001",
            "triggered_by": "Methane Level Exceeded",
            "violations": [
                "Methane (15200 ppm) exceeds threshold (5000 ppm)",
            ],
            "sensor_reading": {
                "methane_ppm": 15200.0,
                "hydrogen_sulfide_ppm": 45.0,
                "oxygen_percent": 20.8,
                "temperature_celsius": 22.5,
            },
            "rules_id": "default-rules-001",
            "rules_version": 1,
            "alert_activated": True,
            "resolved": True,
            "resolved_at": base_time - timedelta(hours=1, minutes=30),
        },
        {
            "timestamp": base_time - timedelta(hours=1),
            "location_id": "site-002",
            "device_id": "sensor-002",
            "triggered_by": "Low Oxygen Level",
            "violations": [
                "Oxygen (18.5%) below minimum threshold (19.5%)",
            ],
            "sensor_reading": {
                "methane_ppm": 2500.0,
                "hydrogen_sulfide_ppm": 30.0,
                "oxygen_percent": 18.5,
                "temperature_celsius": 21.0,
            },
            "rules_id": "default-rules-002",
            "rules_version": 1,
            "alert_activated": True,
            "resolved": True,
            "resolved_at": base_time - timedelta(minutes=30),
        },
        {
            "timestamp": base_time - timedelta(minutes=30),
            "location_id": "site-003",
            "device_id": "sensor-003",
            "triggered_by": "High H2S Detection",
            "violations": [
                "H₂S (125 ppm) exceeds threshold (100 ppm)",
            ],
            "sensor_reading": {
                "methane_ppm": 3000.0,
                "hydrogen_sulfide_ppm": 125.0,
                "oxygen_percent": 20.5,
                "temperature_celsius": 23.0,
            },
            "rules_id": "default-rules-003",
            "rules_version": 1,
            "alert_activated": True,
            "resolved": False,
        },
    ]
    return events


async def seed_database():
    """Main seed function to populate MongoDB."""
    try:
        settings = Settings()

        # Connect to local MongoDB
        print("[*] Connecting to MongoDB at", settings.MONGODB_URL)
        client = AsyncIOMotorClient(settings.MONGODB_URL)
        db = client[settings.DATABASE_NAME]

        # Initialize Beanie
        await init_beanie(
            database=db,
            document_models=[
                SensorReading,
                RiskAssessment,
                EmergencyEvent,
                EmergencyRules,
            ],
        )
        print("[OK] Connected to MongoDB and initialized Beanie")

        # Clear existing data
        print("\n[*] Clearing existing collections...")
        await SensorReading.delete_all()
        await RiskAssessment.delete_all()
        await EmergencyEvent.delete_all()
        print("[OK] Cleared existing data")

        # Generate and insert sensor readings
        print("\n[*] Generating sensor readings...")
        sensor_readings_data = generate_sensor_readings()
        print(f"   Creating {len(sensor_readings_data)} sensor readings...")

        sensor_readings = []
        for data in sensor_readings_data:
            reading = SensorReading(**data)
            await reading.insert()
            sensor_readings.append(reading)

        print(f"[OK] Inserted {len(sensor_readings)} sensor readings")

        # Generate and insert risk assessments
        print("\n[*] Generating risk assessments...")
        assessments_data = generate_risk_assessments(
            [reading.model_dump() for reading in sensor_readings]
        )
        print(f"   Creating {len(assessments_data)} risk assessments...")

        for data in assessments_data:
            assessment = RiskAssessment(**data)
            await assessment.insert()

        print(f"[OK] Inserted {len(assessments_data)} risk assessments")

        # Generate and insert emergency events
        print("\n[!] Generating emergency events...")
        events_data = generate_emergency_events()
        print(f"   Creating {len(events_data)} emergency events...")

        for data in events_data:
            event = EmergencyEvent(**data)
            await event.insert()

        print(f"[OK] Inserted {len(events_data)} emergency events")

        # Print summary
        print("\n" + "=" * 60)
        print("[SUCCESS] DATABASE SEEDING COMPLETED SUCCESSFULLY")
        print("=" * 60)
        print(f"\n[*] Locations: {len(LOCATIONS)}")
        print(f"[*] Sensor Readings: {len(sensor_readings)}")
        print(f"[*] Risk Assessments: {len(assessments_data)}")
        print(f"[*] Emergency Events: {len(events_data)}")
        print(f"\n[*] Connected to: {settings.MONGODB_URL}/{settings.DATABASE_NAME}")
        print("\n[OK] Ready to use! Start the backend with: python main.py")
        print("=" * 60)

        # Close connection
        client.close()

    except Exception as e:
        print(f"\n[ERROR] Error seeding database: {e}")
        import traceback

        traceback.print_exc()
        raise


if __name__ == "__main__":
    asyncio.run(seed_database())

"""
Mock data provider for development and fallback when database is unavailable.

This module provides realistic mock data that matches the database schema,
allowing the frontend to display and test the dashboard without MongoDB.
"""

from datetime import datetime, timedelta
import random
from typing import List, Dict, Any

from app.models.risk_assessment import (
    RiskAssessment,
    EntryDecision,
    RiskFactor,
    ModelMetrics,
)
from app.models.sensor_data import SensorReading
from app.models.emergency_rules import EmergencyEvent


class MockDataProvider:
    """Provides realistic mock data for testing and development."""

    @staticmethod
    def get_mock_sensor_readings(location_id: str = "site-001", count: int = 20) -> List[SensorReading]:
        """Generate mock sensor readings."""
        readings = []
        base_time = datetime.utcnow()

        for i in range(count):
            timestamp = base_time - timedelta(minutes=i * 3)

            # Realistic sensor data
            methane = random.uniform(1000, 3500)
            h2s = random.uniform(15, 60)
            oxygen = random.uniform(19.8, 21.2)
            temp = random.uniform(18, 26)
            humidity = random.uniform(40, 80)
            water = random.uniform(8, 25)

            # 10% chance of high reading (simulating alert)
            if random.random() < 0.1:
                methane = random.uniform(8000, 16000)
                h2s = random.uniform(80, 150)

            reading = SensorReading(
                timestamp=timestamp,
                location_id=location_id,
                methane_ppm=round(methane, 2),
                hydrogen_sulfide_ppm=round(h2s, 2),
                oxygen_percent=round(oxygen, 2),
                carbon_monoxide_ppm=round(random.uniform(0, 10), 2),
                temperature_celsius=round(temp, 2),
                humidity_percent=round(humidity, 2),
                water_level_cm=round(water, 2),
                device_id=f"sensor-{random.randint(1, 5):03d}",
                signal_strength=random.randint(60, 100),
                battery_level=random.randint(50, 100),
            )
            readings.append(reading)

        return readings

    @staticmethod
    def get_mock_assessment(location_id: str = "site-001") -> Dict[str, Any]:
        """Generate a single mock risk assessment."""
        base_time = datetime.utcnow()

        # Random sensor values
        methane = random.uniform(1500, 3500)
        h2s = random.uniform(20, 70)
        oxygen = random.uniform(19.8, 21.2)

        # 10% chance of high reading
        if random.random() < 0.1:
            methane = random.uniform(8000, 16000)
            h2s = random.uniform(80, 150)
            oxygen = random.uniform(18.5, 19.5)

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

        oxygen_risk = 20 if (oxygen < 19.5 or oxygen > 23.5) else 0

        risk_score = int(min(100, methane_risk * 0.4 + h2s_risk * 0.4 + oxygen_risk * 0.2))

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

        return {
            "assessment_id": f"mock-{int(datetime.utcnow().timestamp())}",
            "timestamp": base_time.isoformat(),
            "location_id": location_id,
            "sensor_reading_id": f"sensor-{random.randint(1000, 9999)}",
            "risk_score": risk_score,
            "risk_level": "CRITICAL" if risk_score > 70 else "MEDIUM" if risk_score > 30 else "LOW",
            "entry_decision": entry_decision.value,
            "status": status,
            "risk_factors": [rf.dict() for rf in risk_factors],
            "contributing_factors": [
                f"Methane: {methane:.1f} ppm",
                f"H2S: {h2s:.1f} ppm",
                f"Oxygen: {oxygen:.1f}%",
            ],
            "model_metrics": {
                "model_version": "1.0.0",
                "model_type": "gradient_boosting",
                "feature_count": 6,
                "processing_time_ms": round(random.uniform(10, 50), 2),
                "memory_usage_mb": 45.2,
                "confidence_score": round(random.uniform(0.85, 0.98), 3),
                "uncertainty_score": round(random.uniform(0.02, 0.15), 3),
                "feature_importance": {
                    "methane": 0.35,
                    "hydrogen_sulfide": 0.35,
                    "oxygen": 0.15,
                    "temperature": 0.10,
                    "humidity": 0.05,
                },
                "anomaly_detected": random.random() < 0.05,
            },
            "overall_confidence": round(random.uniform(0.88, 0.99), 3),
            "confidence": round(random.uniform(0.88, 0.99), 3),  # Alias for frontend
            "recommendations": [
                "Ensure proper ventilation" if methane > 3000 else "Monitor methane levels",
                "Check H2S sensors daily" if h2s > 50 else "H2S levels nominal",
                "Verify oxygen enrichment" if oxygen < 19.5 else "Oxygen levels acceptable",
            ],
            "sensor_reading": {
                "methane_ppm": round(methane, 2),
                "hydrogen_sulfide_ppm": round(h2s, 2),
                "oxygen_percent": round(oxygen, 2),
                "temperature_celsius": round(random.uniform(18, 26), 2),
                "humidity_percent": round(random.uniform(40, 80), 2),
                "water_level_cm": round(random.uniform(8, 25), 2),
            },
        }

    @staticmethod
    def get_mock_historical_data(location_id: str = "site-001", days: int = 7) -> Dict[str, Any]:
        """Generate mock historical data for charts."""
        base_time = datetime.utcnow()
        data_points = []

        for i in range(24 * days):  # Hourly data points
            timestamp = base_time - timedelta(hours=i)
            methane = random.uniform(1000, 4000)
            h2s = random.uniform(20, 80)
            risk = int(min(100, (methane / 5000) * 40 + (h2s / 100) * 40))

            data_points.append({
                "timestamp": timestamp.isoformat(),
                "methane_ppm": round(methane, 2),
                "hydrogen_sulfide_ppm": round(h2s, 2),
                "risk_score": risk,
            })

        return {
            "location_id": location_id,
            "period_days": days,
            "total_readings": len(data_points),
            "data": data_points,
            "statistics": {
                "methane_avg": round(sum(p["methane_ppm"] for p in data_points) / len(data_points), 2),
                "methane_max": max(p["methane_ppm"] for p in data_points),
                "methane_min": min(p["methane_ppm"] for p in data_points),
                "h2s_avg": round(sum(p["hydrogen_sulfide_ppm"] for p in data_points) / len(data_points), 2),
                "h2s_max": max(p["hydrogen_sulfide_ppm"] for p in data_points),
                "h2s_min": min(p["hydrogen_sulfide_ppm"] for p in data_points),
                "risk_avg": round(sum(p["risk_score"] for p in data_points) / len(data_points), 2),
                "risk_max": max(p["risk_score"] for p in data_points),
                "risk_min": min(p["risk_score"] for p in data_points),
            },
        }

    @staticmethod
    def get_mock_emergency_events(location_id: str = "site-001") -> List[Dict[str, Any]]:
        """Generate mock emergency events."""
        base_time = datetime.utcnow()

        return [
            {
                "event_id": "evt-001",
                "timestamp": (base_time - timedelta(hours=2)).isoformat(),
                "location_id": location_id,
                "event_type": "HIGH_METHANE_DETECTION",
                "severity": "CRITICAL",
                "message": "Methane level exceeded 15000 ppm threshold",
                "triggered_by": "sensor-001",
                "corrective_actions": ["EVACUATE", "VENTILATE"],
                "status": "RESOLVED",
            },
            {
                "event_id": "evt-002",
                "timestamp": (base_time - timedelta(hours=1)).isoformat(),
                "location_id": location_id,
                "event_type": "LOW_OXYGEN",
                "severity": "HIGH",
                "message": "Oxygen level dropped below 19.5% minimum",
                "triggered_by": "sensor-002",
                "corrective_actions": ["SUSPEND_ENTRY", "EMERGENCY_VENTILATION"],
                "status": "RESOLVED",
            },
            {
                "event_id": "evt-003",
                "timestamp": (base_time - timedelta(minutes=30)).isoformat(),
                "location_id": location_id,
                "event_type": "HIGH_H2S_DETECTION",
                "severity": "CRITICAL",
                "message": "Hydrogen Sulfide level exceeded 100 ppm limit",
                "triggered_by": "sensor-003",
                "corrective_actions": ["EVACUATE", "SOUND_ALARM"],
                "status": "ACTIVE",
            },
        ]

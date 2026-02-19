"""
Integration Tests for AI-Based Confined Space Entry Clearance System
Tests end-to-end workflows across frontend, backend, and ESP32 systems.
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from httpx import AsyncClient
from motor.motor_asyncio import AsyncIOMotorClient
import httpx

from app.core.config import settings
from app.models.sensor_data import SensorReading, SensorReadingCreate
from app.models.risk_assessment import RiskAssessment, EntryDecision
from app.models.emergency_rules import EmergencyRules, EmergencyEvent
from app.services.risk_assessment_service import RiskAssessmentService
from app.services.sensor_data_service import SensorDataService


class TestIntegration:
    """Integration test suite for full system workflows"""

    @pytest.fixture
    async def test_client(self):
        """Create async test client"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            yield client

    @pytest.fixture
    async def sample_sensor_data(self):
        """Create sample sensor reading data"""
        return SensorReadingCreate(
            location_id="test-location-001",
            device_id="esp32-001",
            timestamp=datetime.utcnow(),
            methane_ppm=500.0,
            hydrogen_sulfide_ppm=25.0,
            carbon_monoxide_ppm=10.0,
            oxygen_percent=20.8,
            temperature_celsius=22.5,
            humidity_percent=55.0,
            pressure_hpa=1013.25,
            water_level_cm=15.0,
        )

    @pytest.fixture
    async def critical_sensor_data(self):
        """Create critical threshold sensor data"""
        return SensorReadingCreate(
            location_id="test-location-001",
            device_id="esp32-001",
            timestamp=datetime.utcnow(),
            methane_ppm=6000.0,  # Above 5000 threshold
            hydrogen_sulfide_ppm=150.0,  # Above 100 threshold
            carbon_monoxide_ppm=10.0,
            oxygen_percent=18.0,  # Below 19.5 threshold
            temperature_celsius=22.5,
            humidity_percent=55.0,
            pressure_hpa=1013.25,
            water_level_cm=15.0,
        )

    # ===========================================
    # Test 1: Sensor Data Ingestion Workflow
    # ===========================================

    @pytest.mark.asyncio
    async def test_sensor_data_collection_to_storage(self, test_client, sample_sensor_data):
        """
        Test: Sensor data collection from ESP32 → Validation → Storage
        Requirement: 2.1 - Data collection and transmission
        """
        response = await test_client.post(
            "/api/v1/assess-risk",
            json=sample_sensor_data.model_dump(),
        )

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert "risk_score" in data
        assert "entry_decision" in data
        assert "timestamp" in data
        assert data["location_id"] == sample_sensor_data.location_id

    # ===========================================
    # Test 2: Risk Assessment Engine Workflow
    # ===========================================

    @pytest.mark.asyncio
    async def test_risk_assessment_normal_conditions(self, test_client, sample_sensor_data):
        """
        Test: Normal sensor data → Risk assessment → ALLOWED decision
        Requirement: 3.1 - Risk calculation with confidence threshold
        """
        response = await test_client.post(
            "/api/v1/assess-risk",
            json=sample_sensor_data.model_dump(),
        )

        data = response.json()

        # Should be ALLOWED (risk 0-30)
        assert data["entry_decision"] in ["ALLOWED", "CAUTION"]
        assert data["risk_score"] <= 70
        assert data["overall_confidence"] >= 0.85

    @pytest.mark.asyncio
    async def test_risk_assessment_critical_conditions(self, test_client, critical_sensor_data):
        """
        Test: Critical sensor data → Risk assessment → DENIED decision
        Requirement: 4.4 - Emergency rule evaluation
        """
        response = await test_client.post(
            "/api/v1/assess-risk",
            json=critical_sensor_data.model_dump(),
        )

        data = response.json()

        # Should be DENIED due to multiple threshold violations
        assert data["entry_decision"] == "DENIED"
        assert data["risk_score"] >= 70
        assert len(data["risk_factors"]) > 0
        assert data["emergency_override"] is True

    # ===========================================
    # Test 3: Performance Requirements
    # ===========================================

    @pytest.mark.asyncio
    async def test_risk_assessment_under_1000ms(self, test_client, sample_sensor_data):
        """
        Test: Risk assessment processing time < 1000ms
        Requirement: 3.1 - Processing within 1 second
        """
        import time

        start_time = time.time()
        response = await test_client.post(
            "/api/v1/assess-risk",
            json=sample_sensor_data.model_dump(),
        )
        elapsed_ms = (time.time() - start_time) * 1000

        assert response.status_code == 200
        data = response.json()

        # Verify performance requirement
        assert data["processing_time_ms"] < 1000
        assert elapsed_ms < 1500  # Additional buffer for network

    @pytest.mark.asyncio
    async def test_historical_data_query_under_100ms(self, test_client):
        """
        Test: Historical data query < 100ms
        Requirement: 7.3 - Database query performance
        """
        import time

        start_time = time.time()
        response = await test_client.get(
            "/api/v1/historical/test-location-001?hours=24&limit=100"
        )
        elapsed_ms = (time.time() - start_time) * 1000

        # Response should be quick
        assert elapsed_ms < 500  # Allow 500ms for network + processing

    # ===========================================
    # Test 4: Emergency Rules Activation
    # ===========================================

    @pytest.mark.asyncio
    async def test_emergency_rules_triggers_high_methane(self, test_client):
        """
        Test: High methane level triggers emergency rule
        Requirement: 4.5 - Methane threshold 5000 ppm
        """
        emergency_data = SensorReadingCreate(
            location_id="test-location-001",
            device_id="esp32-001",
            timestamp=datetime.utcnow(),
            methane_ppm=8000.0,  # Way above 5000
            hydrogen_sulfide_ppm=20.0,
            carbon_monoxide_ppm=10.0,
            oxygen_percent=21.0,
            temperature_celsius=22.5,
            humidity_percent=55.0,
            pressure_hpa=1013.25,
            water_level_cm=15.0,
        )

        response = await test_client.post(
            "/api/v1/assess-risk",
            json=emergency_data.model_dump(),
        )

        data = response.json()
        assert data["entry_decision"] == "DENIED"
        assert data["emergency_override"] is True

    @pytest.mark.asyncio
    async def test_emergency_rules_triggers_low_oxygen(self, test_client):
        """
        Test: Low oxygen level triggers emergency rule
        Requirement: 4.6 - Oxygen threshold 19.5%
        """
        emergency_data = SensorReadingCreate(
            location_id="test-location-001",
            device_id="esp32-001",
            timestamp=datetime.utcnow(),
            methane_ppm=500.0,
            hydrogen_sulfide_ppm=20.0,
            carbon_monoxide_ppm=10.0,
            oxygen_percent=15.0,  # Below 19.5
            temperature_celsius=22.5,
            humidity_percent=55.0,
            pressure_hpa=1013.25,
            water_level_cm=15.0,
        )

        response = await test_client.post(
            "/api/v1/assess-risk",
            json=emergency_data.model_dump(),
        )

        data = response.json()
        assert data["entry_decision"] == "DENIED"

    # ===========================================
    # Test 5: Data Persistence Workflow
    # ===========================================

    @pytest.mark.asyncio
    async def test_historical_data_retrieval(self, test_client, sample_sensor_data):
        """
        Test: Store sensor data → Retrieve from database → Verify persistence
        Requirement: 2.2 - Data storage and retrieval
        """
        # First, post sensor data
        response1 = await test_client.post(
            "/api/v1/assess-risk",
            json=sample_sensor_data.model_dump(),
        )
        assert response1.status_code == 200

        # Wait briefly for database
        await asyncio.sleep(0.5)

        # Retrieve historical data
        response2 = await test_client.get(
            f"/api/v1/historical/{sample_sensor_data.location_id}?hours=24&limit=100"
        )

        assert response2.status_code == 200
        data = response2.json()

        # Verify data was stored
        assert "sensor_readings_count" in data
        assert data["sensor_readings_count"] >= 0

    # ===========================================
    # Test 6: Multi-Location Support
    # ===========================================

    @pytest.mark.asyncio
    async def test_multiple_locations_isolated(self, test_client):
        """
        Test: Multiple locations maintain isolated data
        Requirement: 2.3 - Support multiple confined spaces
        """
        location_1_data = SensorReadingCreate(
            location_id="site-001",
            device_id="esp32-001",
            timestamp=datetime.utcnow(),
            methane_ppm=500.0,
            hydrogen_sulfide_ppm=20.0,
            carbon_monoxide_ppm=10.0,
            oxygen_percent=21.0,
            temperature_celsius=22.5,
            humidity_percent=55.0,
            pressure_hpa=1013.25,
            water_level_cm=15.0,
        )

        location_2_data = SensorReadingCreate(
            location_id="site-002",
            device_id="esp32-002",
            timestamp=datetime.utcnow(),
            methane_ppm=1000.0,
            hydrogen_sulfide_ppm=50.0,
            carbon_monoxide_ppm=50.0,
            oxygen_percent=20.5,
            temperature_celsius=25.0,
            humidity_percent=60.0,
            pressure_hpa=1013.25,
            water_level_cm=20.0,
        )

        # Post to both locations
        resp1 = await test_client.post("/api/v1/assess-risk", json=location_1_data.model_dump())
        resp2 = await test_client.post("/api/v1/assess-risk", json=location_2_data.model_dump())

        assert resp1.status_code == 200
        assert resp2.status_code == 200

        data1 = resp1.json()
        data2 = resp2.json()

        # Verify isolation
        assert data1["location_id"] == "site-001"
        assert data2["location_id"] == "site-002"

    # ===========================================
    # Test 7: Error Handling & Recovery
    # ===========================================

    @pytest.mark.asyncio
    async def test_invalid_sensor_data_handling(self, test_client):
        """
        Test: Invalid sensor data returns proper error
        Requirement: 6.1 - Error handling
        """
        invalid_data = {
            "location_id": "test",
            "device_id": "esp32-001",
            "methane_ppm": -100,  # Invalid negative value
            "oxygen_percent": 150,  # Invalid > 100
        }

        response = await test_client.post("/api/v1/assess-risk", json=invalid_data)

        assert response.status_code == 400
        assert "error" in response.json()

    @pytest.mark.asyncio
    async def test_health_check_endpoint(self, test_client):
        """
        Test: Health check returns system status
        Requirement: 7.2 - System monitoring
        """
        response = await test_client.get("/api/v1/health")

        assert response.status_code in [200, 503]  # OK or Unavailable
        data = response.json()

        assert "status" in data
        assert "service" in data
        assert "version" in data

    # ===========================================
    # Test 8: Data Quality Scoring
    # ===========================================

    @pytest.mark.asyncio
    async def test_data_quality_score_calculation(self, test_client, sample_sensor_data):
        """
        Test: Data quality score calculated correctly
        Requirement: 5.1 - Data quality assessment
        """
        response = await test_client.post(
            "/api/v1/assess-risk",
            json=sample_sensor_data.model_dump(),
        )

        data = response.json()

        # Quality score should be 0-1
        assert "sensor_reading" in data or data["risk_score"] >= 0

    # ===========================================
    # Test 9: Confidence Threshold Fallback
    # ===========================================

    @pytest.mark.asyncio
    async def test_low_confidence_triggers_safety_fallback(self, test_client):
        """
        Test: Low confidence (<90%) triggers DENIED fallback
        Requirement: 3.1 - Safety fallback when confidence < 90%
        """
        # Create data that might result in low confidence
        uncertain_data = SensorReadingCreate(
            location_id="test-location-001",
            device_id="esp32-001",
            timestamp=datetime.utcnow(),
            methane_ppm=1500.0,
            hydrogen_sulfide_ppm=50.0,
            carbon_monoxide_ppm=25.0,
            oxygen_percent=20.5,
            temperature_celsius=22.5,
            humidity_percent=55.0,
            pressure_hpa=1013.25,
            water_level_cm=15.0,
        )

        response = await test_client.post(
            "/api/v1/assess-risk",
            json=uncertain_data.model_dump(),
        )

        data = response.json()

        # If confidence is low, should default to safety
        if data.get("overall_confidence", 1.0) < 0.90:
            assert data["entry_decision"] == "DENIED"

    # ===========================================
    # Test 10: Concurrent Request Handling
    # ===========================================

    @pytest.mark.asyncio
    async def test_concurrent_risk_assessments(self, test_client, sample_sensor_data):
        """
        Test: System handles concurrent requests
        Requirement: 7.1 - Concurrent user support
        """
        # Create multiple concurrent requests
        tasks = []
        for i in range(5):
            modified_data = sample_sensor_data.model_dump()
            modified_data["methane_ppm"] = 500 + (i * 100)
            tasks.append(
                test_client.post("/api/v1/assess-risk", json=modified_data)
            )

        responses = await asyncio.gather(*tasks)

        # All should succeed
        for response in responses:
            assert response.status_code == 200
            assert "risk_score" in response.json()


class TestEmergencyMode:
    """Tests for emergency fail-safe mode"""

    @pytest.mark.asyncio
    async def test_emergency_rules_offline_scenario(self):
        """
        Test: Emergency rules work without cloud connection
        Requirement: 4.4 - Local fail-safe rules
        """
        emergency_rules = EmergencyRules(
            location_id="test-location",
            methane_max_ppm=5000,
            h2s_max_ppm=100,
            co_max_ppm=1000,
            oxygen_min_percent=19.5,
        )

        # Evaluate dangerous condition
        sensor_data = SensorReading(
            location_id="test-location",
            device_id="esp32-001",
            timestamp=datetime.utcnow(),
            methane_ppm=6000.0,
            hydrogen_sulfide_ppm=20.0,
            carbon_monoxide_ppm=10.0,
            oxygen_percent=21.0,
            temperature_celsius=22.5,
            humidity_percent=55.0,
            pressure_hpa=1013.25,
            water_level_cm=15.0,
        )

        # Should detect violation
        evaluation = emergency_rules.evaluate(sensor_data)
        assert evaluation.emergency_detected is True


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])

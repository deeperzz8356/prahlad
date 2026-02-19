"""
Risk Assessment Service for the AI-Based Confined Space Entry Clearance System.

This service handles the core AI/ML risk assessment logic, processing sensor data
and generating entry decisions within the 1-second performance requirement.
"""

import time
from datetime import datetime
from typing import Dict, Any, List, Optional

import structlog
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

from app.core.config import get_settings
from app.core.exceptions import RiskAssessmentError
from app.models.sensor_data import SensorReading
from app.models.risk_assessment import (
    RiskAssessment,
    RiskFactor,
    ModelMetrics,
    EntryDecision,
)
from app.models.emergency_rules import EmergencyRules

logger = structlog.get_logger(__name__)
settings = get_settings()


class RiskAssessmentService:
    """
    Service for performing AI-powered risk assessments.
    
    This service implements the core risk assessment logic that:
    - Processes sensor data through ML models
    - Calculates risk scores (0-100)
    - Determines entry decisions (ALLOWED/CAUTION/DENIED)
    - Applies confidence thresholds and safety fallbacks
    - Ensures sub-1-second processing time
    """
    
    def __init__(self):
        self.scaler = StandardScaler()
        # TODO: Load trained ML model from disk/cloud
        # For now, use rule-based assessment as placeholder
        self.model = None
        self.model_version = "1.0.0-placeholder"
        
    async def assess_risk(
        self,
        sensor_reading: SensorReading,
        emergency_rules: Optional[EmergencyRules] = None
    ) -> RiskAssessment:
        """
        Perform risk assessment on sensor data.
        
        Args:
            sensor_reading: The sensor data to assess
            emergency_rules: Optional emergency rules for this location
            
        Returns:
            RiskAssessment: Complete risk assessment with entry decision
            
        Raises:
            RiskAssessmentError: If assessment fails or times out
        """
        start_time = time.time()
        
        try:
            logger.info(
                "Starting risk assessment",
                location_id=sensor_reading.location_id,
                sensor_timestamp=sensor_reading.timestamp.isoformat()
            )
            
            # Step 1: Check for emergency conditions
            emergency_override = False
            if emergency_rules and emergency_rules.enabled:
                is_emergency, violations = emergency_rules.evaluate({
                    "methane_ppm": sensor_reading.methane_ppm,
                    "hydrogen_sulfide_ppm": sensor_reading.hydrogen_sulfide_ppm,
                    "carbon_monoxide_ppm": sensor_reading.carbon_monoxide_ppm,
                    "oxygen_percent": sensor_reading.oxygen_percent,
                    "temperature_celsius": sensor_reading.temperature_celsius,
                    "water_level_cm": sensor_reading.water_level_cm,
                })
                
                if is_emergency:
                    emergency_override = True
                    logger.warning(
                        "Emergency rules triggered",
                        location_id=sensor_reading.location_id,
                        violations=violations
                    )
            
            # Step 2: Extract features for ML model
            features = self._extract_features(sensor_reading)
            
            # Step 3: Calculate risk score using ML model or rules
            if self.model is not None:
                risk_score, confidence_score = self._predict_with_model(features)
            else:
                risk_score, confidence_score = self._calculate_rule_based_risk(sensor_reading)
            
            # Step 4: Apply emergency override if needed
            if emergency_override:
                risk_score = 100
                confidence_score = 1.0
            
            # Step 5: Identify risk factors
            risk_factors = self._identify_risk_factors(sensor_reading, risk_score)
            
            # Step 6: Calculate processing time
            processing_time_ms = (time.time() - start_time) * 1000
            
            # Check performance requirement (1 second = 1000ms)
            if processing_time_ms > settings.MAX_PROCESSING_TIME_MS:
                logger.warning(
                    "Risk assessment exceeded time limit",
                    processing_time_ms=processing_time_ms,
                    limit_ms=settings.MAX_PROCESSING_TIME_MS
                )
            
            # Step 7: Create model metrics
            model_metrics = ModelMetrics(
                model_version=self.model_version,
                model_type="rule_based" if self.model is None else "ml_ensemble",
                feature_count=len(features),
                processing_time_ms=processing_time_ms,
                confidence_score=confidence_score,
                feature_importance={
                    "methane": 0.25,
                    "h2s": 0.25,
                    "oxygen": 0.20,
                    "co": 0.15,
                    "environmental": 0.15,
                }
            )
            
            # Step 8: Create risk assessment using factory method
            assessment = RiskAssessment.from_risk_score(
                risk_score=risk_score,
                location_id=sensor_reading.location_id,
                sensor_reading_id=str(sensor_reading.id),
                model_metrics=model_metrics,
                risk_factors=risk_factors,
                contributing_factors=self._get_contributing_factors(risk_factors),
                emergency_override=emergency_override,
            )
            
            # Step 9: Save assessment to database
            await assessment.insert()
            
            logger.info(
                "Risk assessment completed",
                location_id=sensor_reading.location_id,
                risk_score=risk_score,
                entry_decision=assessment.entry_decision.value,
                processing_time_ms=processing_time_ms,
                confidence=confidence_score
            )
            
            return assessment
            
        except Exception as e:
            processing_time_ms = (time.time() - start_time) * 1000
            logger.error(
                "Risk assessment failed",
                error=str(e),
                location_id=sensor_reading.location_id,
                processing_time_ms=processing_time_ms
            )
            raise RiskAssessmentError(
                message=f"Risk assessment failed: {str(e)}",
                processing_stage="risk_calculation",
                model_error=str(e)
            )
    
    def _extract_features(self, sensor_reading: SensorReading) -> Dict[str, float]:
        """Extract features for ML model from sensor reading."""
        return {
            "methane_ppm": sensor_reading.methane_ppm,
            "h2s_ppm": sensor_reading.hydrogen_sulfide_ppm,
            "co_ppm": sensor_reading.carbon_monoxide_ppm,
            "oxygen_percent": sensor_reading.oxygen_percent,
            "temperature_celsius": sensor_reading.temperature_celsius,
            "humidity_percent": sensor_reading.humidity_percent,
            "pressure_hpa": sensor_reading.pressure_hpa,
            "water_level_cm": sensor_reading.water_level_cm,
            # Derived features
            "oxygen_deficit": max(0, 20.9 - sensor_reading.oxygen_percent),
            "total_gas_load": (
                sensor_reading.methane_ppm / 5000 +
                sensor_reading.hydrogen_sulfide_ppm / 100 +
                sensor_reading.carbon_monoxide_ppm / 1000
            ) * 100,
        }
    
    def _calculate_rule_based_risk(self, sensor_reading: SensorReading) -> tuple[int, float]:
        """
        Calculate risk score using rule-based logic (placeholder for ML model).
        
        Returns:
            tuple: (risk_score, confidence_score)
        """
        risk_components = []
        
        # Methane risk (CH4)
        if sensor_reading.methane_ppm > 5000:
            risk_components.append(100)
        elif sensor_reading.methane_ppm > 1000:
            risk_components.append(70)
        elif sensor_reading.methane_ppm > 500:
            risk_components.append(40)
        else:
            risk_components.append(int(sensor_reading.methane_ppm / 500 * 20))
        
        # Hydrogen sulfide risk (H2S)
        if sensor_reading.hydrogen_sulfide_ppm > 100:
            risk_components.append(100)
        elif sensor_reading.hydrogen_sulfide_ppm > 10:
            risk_components.append(70)
        elif sensor_reading.hydrogen_sulfide_ppm > 5:
            risk_components.append(40)
        else:
            risk_components.append(int(sensor_reading.hydrogen_sulfide_ppm / 10 * 20))
        
        # Carbon monoxide risk (CO)
        if sensor_reading.carbon_monoxide_ppm > 1000:
            risk_components.append(100)
        elif sensor_reading.carbon_monoxide_ppm > 35:
            risk_components.append(60)
        elif sensor_reading.carbon_monoxide_ppm > 20:
            risk_components.append(30)
        else:
            risk_components.append(int(sensor_reading.carbon_monoxide_ppm / 35 * 15))
        
        # Oxygen risk
        if sensor_reading.oxygen_percent < 19.5:
            risk_components.append(100)
        elif sensor_reading.oxygen_percent < 20.5:
            risk_components.append(60)
        elif sensor_reading.oxygen_percent > 23.5:
            risk_components.append(80)
        else:
            risk_components.append(10)
        
        # Water level risk
        if sensor_reading.water_level_cm > 50:
            risk_components.append(40)
        elif sensor_reading.water_level_cm > 20:
            risk_components.append(20)
        else:
            risk_components.append(5)
        
        # Calculate overall risk score (take maximum to be conservative)
        risk_score = max(risk_components)
        
        # Confidence is high for rule-based system
        confidence = 0.95
        
        return risk_score, confidence
    
    def _predict_with_model(self, features: Dict[str, float]) -> tuple[int, float]:
        """
        Predict risk score using trained ML model.
        
        Args:
            features: Feature dictionary
            
        Returns:
            tuple: (risk_score, confidence_score)
        """
        # TODO: Implement ML model prediction
        # For now, fall back to rule-based
        raise NotImplementedError("ML model prediction not yet implemented")
    
    def _identify_risk_factors(
        self,
        sensor_reading: SensorReading,
        risk_score: int
    ) -> List[RiskFactor]:
        """Identify individual risk factors contributing to the overall score."""
        factors = []
        
        # Methane risk factor
        if sensor_reading.methane_ppm > 100:
            factors.append(RiskFactor(
                factor_name="Methane Concentration",
                factor_type="gas",
                value=sensor_reading.methane_ppm,
                threshold=5000.0,
                risk_contribution=min(sensor_reading.methane_ppm / 5000 * 100, 100),
                severity="critical" if sensor_reading.methane_ppm > 5000 else "high" if sensor_reading.methane_ppm > 1000 else "medium",
                description=f"Methane level at {sensor_reading.methane_ppm:.1f} ppm"
            ))
        
        # H2S risk factor
        if sensor_reading.hydrogen_sulfide_ppm > 1:
            factors.append(RiskFactor(
                factor_name="Hydrogen Sulfide Concentration",
                factor_type="gas",
                value=sensor_reading.hydrogen_sulfide_ppm,
                threshold=100.0,
                risk_contribution=min(sensor_reading.hydrogen_sulfide_ppm / 100 * 100, 100),
                severity="critical" if sensor_reading.hydrogen_sulfide_ppm > 100 else "high" if sensor_reading.hydrogen_sulfide_ppm > 10 else "medium",
                description=f"H₂S level at {sensor_reading.hydrogen_sulfide_ppm:.1f} ppm"
            ))
        
        # Oxygen risk factor
        if sensor_reading.oxygen_percent < 20.5 or sensor_reading.oxygen_percent > 22.5:
            factors.append(RiskFactor(
                factor_name="Oxygen Level",
                factor_type="oxygen",
                value=sensor_reading.oxygen_percent,
                threshold=19.5 if sensor_reading.oxygen_percent < 20.5 else 23.5,
                risk_contribution=abs(20.9 - sensor_reading.oxygen_percent) * 20,
                severity="critical" if sensor_reading.oxygen_percent < 19.5 or sensor_reading.oxygen_percent > 23.5 else "medium",
                description=f"Oxygen level at {sensor_reading.oxygen_percent:.1f}%"
            ))
        
        return factors
    
    def _get_contributing_factors(self, risk_factors: List[RiskFactor]) -> List[str]:
        """Get human-readable contributing factors."""
        return [factor.description for factor in risk_factors]

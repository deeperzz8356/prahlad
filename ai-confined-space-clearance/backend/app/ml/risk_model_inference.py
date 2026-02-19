"""
Risk Model Inference Service.

This module handles loading and using the trained risk assessment model
for real-time predictions in production.
"""

import os
import pickle
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
import time

import numpy as np
import structlog

from app.models.sensor_data import SensorReading
from app.models.risk_assessment import ModelMetrics

logger = structlog.get_logger(__name__)


class RiskModelInference:
    """
    Inference service for the trained risk assessment model.
    
    This class handles:
    - Loading trained models from disk
    - Feature extraction from sensor readings
    - Real-time risk score prediction
    - Performance monitoring
    """
    
    def __init__(self, model_dir: str = "models"):
        """
        Initialize the inference service.
        
        Args:
            model_dir: Directory containing trained models
        """
        self.model_dir = Path(model_dir)
        self.model = None
        self.scaler = None
        self.metadata = None
        self.feature_names = []
        
    def load_model(self, model_name: str = "risk_model") -> bool:
        """
        Load the trained model from disk.
        
        Args:
            model_name: Base name of the model files
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        try:
            # Load the latest model
            model_path = self.model_dir / f"{model_name}_latest.pkl"
            scaler_path = self.model_dir / f"{model_name}_scaler_latest.pkl"
            metadata_path = self.model_dir / f"{model_name}_metadata_latest.json"
            
            if not model_path.exists():
                logger.error("Model file not found", path=str(model_path))
                return False
            
            # Load model
            with open(model_path, 'rb') as f:
                self.model = pickle.load(f)
            logger.info("Model loaded", path=str(model_path))
            
            # Load scaler
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            logger.info("Scaler loaded", path=str(scaler_path))
            
            # Load metadata
            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)
            self.feature_names = self.metadata.get('feature_names', [])
            logger.info("Metadata loaded", version=self.metadata.get('model_version'))
            
            return True
            
        except Exception as e:
            logger.error("Failed to load model", error=str(e))
            return False
    
    def extract_features(self, sensor_reading: SensorReading) -> np.ndarray:
        """
        Extract features from sensor reading for model input.
        
        Args:
            sensor_reading: Sensor data to extract features from
            
        Returns:
            Feature array ready for model prediction
        """
        # Base features
        methane = sensor_reading.methane_ppm
        h2s = sensor_reading.hydrogen_sulfide_ppm
        co = sensor_reading.carbon_monoxide_ppm
        oxygen = sensor_reading.oxygen_percent
        temp = sensor_reading.temperature_celsius
        water = sensor_reading.water_level_cm
        
        # Derived features (must match training)
        total_toxic_gas = methane + h2s * 100 + co * 10
        oxygen_deviation = abs(oxygen - 20.9)
        temp_deviation = abs(temp - 22)
        
        # Create feature array
        features = np.array([[
            methane,
            h2s,
            co,
            oxygen,
            temp,
            water,
            total_toxic_gas,
            oxygen_deviation,
            temp_deviation
        ]])
        
        return features
    
    def predict_risk_score(
        self,
        sensor_reading: SensorReading
    ) -> tuple[int, ModelMetrics]:
        """
        Predict risk score for a sensor reading.
        
        Args:
            sensor_reading: Sensor data to assess
            
        Returns:
            Tuple of (risk_score, model_metrics)
        """
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        start_time = time.time()
        
        try:
            # Extract features
            features = self.extract_features(sensor_reading)
            
            # Scale features
            features_scaled = self.scaler.transform(features)
            
            # Predict
            prediction = self.model.predict(features_scaled)[0]
            
            # Clip to valid range
            risk_score = int(np.clip(prediction, 0, 100))
            
            # Calculate processing time
            processing_time_ms = (time.time() - start_time) * 1000
            
            # Calculate confidence score (based on prediction variance for ensemble)
            confidence_score = self._calculate_confidence(features_scaled, prediction)
            
            # Get feature importance
            feature_importance = self._get_feature_importance()
            
            # Create model metrics
            model_metrics = ModelMetrics(
                model_version=self.metadata.get('model_version', '2.0.0'),
                model_type=self.metadata.get('model_type', 'ensemble_regressor'),
                feature_count=len(self.feature_names),
                processing_time_ms=processing_time_ms,
                confidence_score=confidence_score,
                feature_importance=feature_importance,
                anomaly_detected=False
            )
            
            logger.info(
                "Risk prediction completed",
                risk_score=risk_score,
                confidence=confidence_score,
                processing_time_ms=processing_time_ms
            )
            
            return risk_score, model_metrics
            
        except Exception as e:
            logger.error("Prediction failed", error=str(e))
            raise
    
    def _calculate_confidence(
        self,
        features: np.ndarray,
        prediction: float
    ) -> float:
        """
        Calculate confidence score for the prediction.
        
        For ensemble models, we can look at variance between estimators.
        For now, use a simple heuristic based on training metrics.
        
        Args:
            features: Scaled feature array
            prediction: Model prediction
            
        Returns:
            Confidence score (0.0-1.0)
        """
        # Base confidence from training metrics
        if self.metadata and 'metrics' in self.metadata:
            test_r2 = self.metadata['metrics'].get('test_r2', 0.8)
            base_confidence = test_r2
        else:
            base_confidence = 0.8
        
        # Adjust based on prediction extremes
        # More confident about clear safe/danger zones
        if prediction <= 20 or prediction >= 80:
            confidence_adjustment = 1.1
        elif 40 <= prediction <= 60:
            confidence_adjustment = 0.9  # Less confident in middle range
        else:
            confidence_adjustment = 1.0
        
        confidence = min(base_confidence * confidence_adjustment, 1.0)
        
        return round(confidence, 3)
    
    def _get_feature_importance(self) -> Dict[str, float]:
        """
        Get feature importance from model.
        
        Returns:
            Dictionary mapping feature names to importance scores
        """
        if self.metadata and 'metrics' in self.metadata:
            return self.metadata['metrics'].get('feature_importance', {})
        
        return {}
    
    def batch_predict(
        self,
        sensor_readings: List[SensorReading]
    ) -> List[tuple[int, ModelMetrics]]:
        """
        Predict risk scores for multiple sensor readings.
        
        Args:
            sensor_readings: List of sensor readings to assess
            
        Returns:
            List of (risk_score, model_metrics) tuples
        """
        results = []
        
        for reading in sensor_readings:
            risk_score, metrics = self.predict_risk_score(reading)
            results.append((risk_score, metrics))
        
        return results
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the loaded model.
        
        Returns:
            Dictionary with model information
        """
        if self.metadata is None:
            return {"status": "no_model_loaded"}
        
        return {
            "status": "loaded",
            "version": self.metadata.get('model_version'),
            "model_type": self.metadata.get('model_type'),
            "train_date": self.metadata.get('train_date'),
            "features": self.feature_names,
            "metrics": self.metadata.get('metrics', {})
        }


# Global inference service instance
_inference_service: Optional[RiskModelInference] = None


def get_inference_service() -> RiskModelInference:
    """
    Get or create the global inference service instance.
    
    Returns:
        RiskModelInference instance
    """
    global _inference_service
    
    if _inference_service is None:
        _inference_service = RiskModelInference(model_dir="models")
        
        # Try to load model automatically
        try:
            if _inference_service.load_model():
                logger.info("Risk model loaded successfully")
            else:
                logger.warning("Risk model not found, using fallback")
        except Exception as e:
            logger.error("Failed to load risk model", error=str(e))
    
    return _inference_service


def predict_risk_score_from_reading(
    sensor_reading: SensorReading
) -> tuple[int, ModelMetrics]:
    """
    Convenience function to predict risk score from a sensor reading.
    
    Args:
        sensor_reading: Sensor data to assess
        
    Returns:
        Tuple of (risk_score, model_metrics)
    """
    service = get_inference_service()
    return service.predict_risk_score(sensor_reading)

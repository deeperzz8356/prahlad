"""
Machine Learning module for risk assessment.

This module provides:
- Model training (train_risk_model.py)
- Model inference (risk_model_inference.py)
- Risk score prediction from sensor data
"""

from .risk_model_inference import (
    RiskModelInference,
    get_inference_service,
    predict_risk_score_from_reading
)

__all__ = [
    'RiskModelInference',
    'get_inference_service',
    'predict_risk_score_from_reading'
]
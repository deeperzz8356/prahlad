"""
ML Model Training Script for Confined Space Entry Risk Assessment.

This script trains a machine learning model to predict entry risk index (0-100)
based on sensor readings from confined spaces. The model considers multiple
environmental factors including gas levels, temperature, and other hazards.
"""

import os
import sys
import pickle
import json
from datetime import datetime
from pathlib import Path
from typing import Tuple, Dict, Any, List

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor,
    VotingRegressor
)
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score
)
import structlog

logger = structlog.get_logger(__name__)


class RiskIndexTrainer:
    """
    Trainer class for confined space entry risk index prediction model.
    
    The model predicts a risk score (0-100) based on:
    - Gas levels (methane, H2S, CO)
    - Oxygen percentage
    - Temperature
    - Water level
    - Other environmental factors
    """
    
    def __init__(self, model_dir: str = "models"):
        """
        Initialize the trainer.
        
        Args:
            model_dir: Directory to save trained models
        """
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(exist_ok=True)
        
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = []
        self.training_metadata = {}
        
    def load_data(self, data_path: str = None) -> pd.DataFrame:
        """
        Load training data from file or generate synthetic data.
        
        Args:
            data_path: Path to CSV file with training data
            
        Returns:
            DataFrame with features and risk_score target
        """
        if data_path and os.path.exists(data_path):
            logger.info("Loading data from file", path=data_path)
            df = pd.read_csv(data_path)
        else:
            logger.info("Generating synthetic training data")
            df = self._generate_synthetic_data(n_samples=5000)
        
        logger.info("Data loaded", shape=df.shape)
        return df
    
    def _generate_synthetic_data(self, n_samples: int = 5000) -> pd.DataFrame:
        """
        Generate synthetic training data based on safety thresholds.
        
        This creates realistic sensor readings with calculated risk scores
        based on known safety limits for confined spaces.
        
        Args:
            n_samples: Number of samples to generate
            
        Returns:
            DataFrame with synthetic sensor data and risk scores
        """
        np.random.seed(42)
        
        # Define safety thresholds (OSHA/NIOSH standards)
        SAFE_RANGES = {
            'methane_ppm': (0, 5000),  # LEL is 50,000 ppm, 10% = dangerous
            'hydrogen_sulfide_ppm': (0, 10),  # NIOSH: 10 ppm ceiling
            'carbon_monoxide_ppm': (0, 35),  # OSHA: 50 ppm limit
            'oxygen_percent': (19.5, 23.5),  # OSHA: 19.5-23.5%
            'temperature_celsius': (10, 35),  # Comfortable working range
            'water_level_cm': (0, 50),  # Below dangerous flooding level
        }
        
        DANGER_MULTIPLIERS = {
            'methane_ppm': 0.002,  # High risk above 5000 ppm
            'hydrogen_sulfide_ppm': 3.0,  # Very toxic
            'carbon_monoxide_ppm': 1.0,
            'oxygen_percent': 5.0,  # Oxygen deficiency is critical
            'temperature_celsius': 0.5,
            'water_level_cm': 0.3,
        }
        
        data = []
        
        for _ in range(n_samples):
            # Generate random sensor readings with varying risk levels
            risk_category = np.random.choice(['safe', 'caution', 'danger'], p=[0.6, 0.25, 0.15])
            
            if risk_category == 'safe':
                # Generate safe readings
                methane = np.random.uniform(0, 3000)
                h2s = np.random.uniform(0, 5)
                co = np.random.uniform(0, 20)
                oxygen = np.random.uniform(19.8, 21.0)
                temp = np.random.uniform(15, 30)
                water = np.random.uniform(0, 20)
                
            elif risk_category == 'caution':
                # Generate caution-level readings
                methane = np.random.uniform(2000, 8000)
                h2s = np.random.uniform(5, 15)
                co = np.random.uniform(20, 50)
                oxygen = np.random.uniform(18.5, 19.5)
                temp = np.random.uniform(30, 40)
                water = np.random.uniform(20, 60)
                
            else:  # danger
                # Generate dangerous readings
                methane = np.random.uniform(5000, 15000)
                h2s = np.random.uniform(10, 50)
                co = np.random.uniform(35, 100)
                oxygen = np.random.uniform(16, 19)
                temp = np.random.uniform(35, 50)
                water = np.random.uniform(50, 150)
            
            # Calculate risk score based on multiple factors
            risk_score = self._calculate_risk_score({
                'methane_ppm': methane,
                'hydrogen_sulfide_ppm': h2s,
                'carbon_monoxide_ppm': co,
                'oxygen_percent': oxygen,
                'temperature_celsius': temp,
                'water_level_cm': water,
            }, SAFE_RANGES, DANGER_MULTIPLIERS)
            
            # Add some noise to make it realistic
            risk_score += np.random.normal(0, 5)
            risk_score = np.clip(risk_score, 0, 100)
            
            data.append({
                'methane_ppm': methane,
                'hydrogen_sulfide_ppm': h2s,
                'carbon_monoxide_ppm': co,
                'oxygen_percent': oxygen,
                'temperature_celsius': temp,
                'water_level_cm': water,
                'risk_score': risk_score
            })
        
        df = pd.DataFrame(data)
        logger.info("Generated synthetic data", samples=len(df))
        return df
    
    def _calculate_risk_score(
        self,
        readings: Dict[str, float],
        safe_ranges: Dict[str, Tuple[float, float]],
        danger_multipliers: Dict[str, float]
    ) -> float:
        """
        Calculate risk score based on sensor readings and safety thresholds.
        
        Args:
            readings: Sensor reading values
            safe_ranges: Safe range for each parameter
            danger_multipliers: Risk multiplier for each parameter
            
        Returns:
            Risk score (0-100)
        """
        total_risk = 0
        
        # Methane risk
        if readings['methane_ppm'] > 5000:
            total_risk += (readings['methane_ppm'] - 5000) * danger_multipliers['methane_ppm']
        
        # H2S risk (very toxic)
        if readings['hydrogen_sulfide_ppm'] > 10:
            total_risk += (readings['hydrogen_sulfide_ppm'] - 10) * danger_multipliers['hydrogen_sulfide_ppm']
        
        # CO risk
        if readings['carbon_monoxide_ppm'] > 35:
            total_risk += (readings['carbon_monoxide_ppm'] - 35) * danger_multipliers['carbon_monoxide_ppm']
        
        # Oxygen deficiency risk (critical)
        if readings['oxygen_percent'] < 19.5:
            total_risk += (19.5 - readings['oxygen_percent']) * danger_multipliers['oxygen_percent']
        elif readings['oxygen_percent'] > 23.5:
            total_risk += (readings['oxygen_percent'] - 23.5) * danger_multipliers['oxygen_percent']
        
        # Temperature risk
        if readings['temperature_celsius'] > 35:
            total_risk += (readings['temperature_celsius'] - 35) * danger_multipliers['temperature_celsius']
        elif readings['temperature_celsius'] < 10:
            total_risk += (10 - readings['temperature_celsius']) * danger_multipliers['temperature_celsius']
        
        # Water level risk
        if readings['water_level_cm'] > 50:
            total_risk += (readings['water_level_cm'] - 50) * danger_multipliers['water_level_cm']
        
        return min(total_risk, 100)
    
    def prepare_features(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepare features and target from DataFrame.
        
        Args:
            df: DataFrame with sensor data and risk_score
            
        Returns:
            Tuple of (features, target)
        """
        # Define feature columns
        feature_cols = [
            'methane_ppm',
            'hydrogen_sulfide_ppm',
            'carbon_monoxide_ppm',
            'oxygen_percent',
            'temperature_celsius',
            'water_level_cm'
        ]
        
        # Add derived features
        df['total_toxic_gas'] = (
            df['methane_ppm'] +
            df['hydrogen_sulfide_ppm'] * 100 +  # Weight H2S heavily
            df['carbon_monoxide_ppm'] * 10
        )
        
        df['oxygen_deviation'] = np.abs(df['oxygen_percent'] - 20.9)
        df['temp_deviation'] = np.abs(df['temperature_celsius'] - 22)
        
        feature_cols.extend([
            'total_toxic_gas',
            'oxygen_deviation',
            'temp_deviation'
        ])
        
        self.feature_names = feature_cols
        
        X = df[feature_cols].values
        y = df['risk_score'].values
        
        logger.info("Features prepared", n_features=X.shape[1], n_samples=X.shape[0])
        return X, y
    
    def train(
        self,
        X: np.ndarray,
        y: np.ndarray,
        test_size: float = 0.2,
        tune_hyperparameters: bool = True
    ) -> Dict[str, Any]:
        """
        Train the risk prediction model.
        
        Args:
            X: Feature matrix
            y: Target risk scores
            test_size: Proportion of data for testing
            tune_hyperparameters: Whether to perform hyperparameter tuning
            
        Returns:
            Dictionary with training metrics
        """
        logger.info("Starting model training")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train ensemble model
        if tune_hyperparameters:
            logger.info("Tuning hyperparameters...")
            self.model = self._train_with_tuning(X_train_scaled, y_train)
        else:
            self.model = self._train_default(X_train_scaled, y_train)
        
        # Evaluate on test set
        train_pred = self.model.predict(X_train_scaled)
        test_pred = self.model.predict(X_test_scaled)
        
        # Calculate metrics
        metrics = {
            'train_rmse': np.sqrt(mean_squared_error(y_train, train_pred)),
            'test_rmse': np.sqrt(mean_squared_error(y_test, test_pred)),
            'train_mae': mean_absolute_error(y_train, train_pred),
            'test_mae': mean_absolute_error(y_test, test_pred),
            'train_r2': r2_score(y_train, train_pred),
            'test_r2': r2_score(y_test, test_pred),
            'n_train': len(X_train),
            'n_test': len(X_test),
            'n_features': X_train.shape[1]
        }
        
        # Cross-validation
        cv_scores = cross_val_score(
            self.model, X_train_scaled, y_train,
            cv=5, scoring='neg_mean_squared_error'
        )
        metrics['cv_rmse_mean'] = np.sqrt(-cv_scores.mean())
        metrics['cv_rmse_std'] = np.sqrt(cv_scores.std())
        
        # Feature importance
        if hasattr(self.model, 'feature_importances_'):
            feature_importance = self.model.feature_importances_
        else:
            # For voting regressor, average importances
            feature_importance = np.mean([
                est.feature_importances_ for name, est in self.model.estimators
            ], axis=0)
        
        importance_dict = {
            name: float(imp)
            for name, imp in zip(self.feature_names, feature_importance)
        }
        metrics['feature_importance'] = importance_dict
        
        # Store metadata
        self.training_metadata = {
            'train_date': datetime.utcnow().isoformat(),
            'model_version': '2.0.0',
            'model_type': 'ensemble_regressor',
            'metrics': metrics,
            'feature_names': self.feature_names
        }
        
        logger.info("Training completed", **metrics)
        
        return metrics
    
    def _train_default(self, X_train: np.ndarray, y_train: np.ndarray):
        """Train model with default hyperparameters."""
        logger.info("Training with default parameters")
        
        # Create ensemble of models
        rf = RandomForestRegressor(
            n_estimators=200,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
        
        gb = GradientBoostingRegressor(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.1,
            subsample=0.8,
            random_state=42
        )
        
        # Voting ensemble
        model = VotingRegressor([
            ('rf', rf),
            ('gb', gb)
        ])
        
        model.fit(X_train, y_train)
        return model
    
    def _train_with_tuning(self, X_train: np.ndarray, y_train: np.ndarray):
        """Train model with hyperparameter tuning."""
        logger.info("Training with hyperparameter tuning")
        
        # Simplified tuning for faster execution
        rf = RandomForestRegressor(random_state=42, n_jobs=-1)
        
        param_grid = {
            'n_estimators': [100, 200],
            'max_depth': [10, 15],
            'min_samples_split': [5, 10]
        }
        
        grid_search = GridSearchCV(
            rf, param_grid,
            cv=3,
            scoring='neg_mean_squared_error',
            n_jobs=-1,
            verbose=1
        )
        
        grid_search.fit(X_train, y_train)
        
        logger.info("Best parameters", params=grid_search.best_params_)
        
        # Train final ensemble with best RF parameters
        best_rf = grid_search.best_estimator_
        
        gb = GradientBoostingRegressor(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.1,
            random_state=42
        )
        gb.fit(X_train, y_train)
        
        model = VotingRegressor([
            ('rf', best_rf),
            ('gb', gb)
        ])
        
        model.fit(X_train, y_train)
        return model
    
    def save_model(self, model_name: str = "risk_model"):
        """
        Save trained model and metadata to disk.
        
        Args:
            model_name: Base name for saved files
        """
        if self.model is None:
            raise ValueError("No model to save. Train model first.")
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        
        # Save model
        model_path = self.model_dir / f"{model_name}_{timestamp}.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(self.model, f)
        logger.info("Model saved", path=str(model_path))
        
        # Save scaler
        scaler_path = self.model_dir / f"{model_name}_scaler_{timestamp}.pkl"
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        logger.info("Scaler saved", path=str(scaler_path))
        
        # Save metadata
        metadata_path = self.model_dir / f"{model_name}_metadata_{timestamp}.json"
        with open(metadata_path, 'w') as f:
            json.dump(self.training_metadata, f, indent=2)
        logger.info("Metadata saved", path=str(metadata_path))
        
        # Save latest symlinks
        latest_model = self.model_dir / f"{model_name}_latest.pkl"
        latest_scaler = self.model_dir / f"{model_name}_scaler_latest.pkl"
        latest_metadata = self.model_dir / f"{model_name}_metadata_latest.json"
        
        # Copy files (Windows-compatible)
        import shutil
        shutil.copy2(model_path, latest_model)
        shutil.copy2(scaler_path, latest_scaler)
        shutil.copy2(metadata_path, latest_metadata)
        
        logger.info("Latest model files updated")
        
        return {
            'model_path': str(model_path),
            'scaler_path': str(scaler_path),
            'metadata_path': str(metadata_path)
        }
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Predict risk scores for new data.
        
        Args:
            X: Feature matrix
            
        Returns:
            Predicted risk scores
        """
        if self.model is None:
            raise ValueError("No model loaded. Train or load model first.")
        
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled)
        
        # Clip to valid range
        predictions = np.clip(predictions, 0, 100)
        
        return predictions


def main():
    """Main training pipeline."""
    print("=" * 60)
    print("Confined Space Entry Risk Index Model Training")
    print("=" * 60)
    
    # Initialize trainer
    trainer = RiskIndexTrainer(model_dir="models")
    
    # Load or generate data
    df = trainer.load_data()
    
    # Prepare features
    X, y = trainer.prepare_features(df)
    
    # Train model
    print("\nTraining model...")
    metrics = trainer.train(X, y, tune_hyperparameters=False)
    
    # Print results
    print("\n" + "=" * 60)
    print("Training Results:")
    print("=" * 60)
    print(f"Test RMSE: {metrics['test_rmse']:.2f}")
    print(f"Test MAE: {metrics['test_mae']:.2f}")
    print(f"Test R²: {metrics['test_r2']:.4f}")
    print(f"CV RMSE: {metrics['cv_rmse_mean']:.2f} ± {metrics['cv_rmse_std']:.2f}")
    
    print("\nFeature Importance:")
    for feature, importance in sorted(
        metrics['feature_importance'].items(),
        key=lambda x: x[1],
        reverse=True
    ):
        print(f"  {feature}: {importance:.4f}")
    
    # Save model
    print("\nSaving model...")
    paths = trainer.save_model("risk_model")
    print(f"Model saved to: {paths['model_path']}")
    
    # Test predictions
    print("\n" + "=" * 60)
    print("Testing predictions on sample data:")
    print("=" * 60)
    
    test_cases = [
        {
            'name': 'Safe conditions',
            'readings': [1000, 2, 10, 20.9, 22, 5]  # All normal
        },
        {
            'name': 'Caution: High methane',
            'readings': [7000, 5, 15, 20.5, 25, 30]
        },
        {
            'name': 'Danger: Low oxygen',
            'readings': [3000, 8, 20, 18.0, 24, 20]
        },
        {
            'name': 'Danger: High H2S',
            'readings': [2000, 25, 15, 20.0, 23, 15]
        }
    ]
    
    for case in test_cases:
        # Add derived features
        readings = case['readings']
        total_toxic = readings[0] + readings[1] * 100 + readings[2] * 10
        o2_dev = abs(readings[3] - 20.9)
        temp_dev = abs(readings[4] - 22)
        
        X_test = np.array([[*readings, total_toxic, o2_dev, temp_dev]])
        prediction = trainer.predict(X_test)[0]
        
        print(f"\n{case['name']}:")
        print(f"  Methane: {readings[0]} ppm")
        print(f"  H2S: {readings[1]} ppm")
        print(f"  CO: {readings[2]} ppm")
        print(f"  O2: {readings[3]}%")
        print(f"  Temp: {readings[4]}°C")
        print(f"  Water: {readings[5]} cm")
        print(f"  → Predicted Risk Score: {prediction:.1f}")
        
        if prediction <= 30:
            print(f"  → Decision: ALLOWED (Green)")
        elif prediction <= 70:
            print(f"  → Decision: CAUTION (Yellow)")
        else:
            print(f"  → Decision: DENIED (Red)")
    
    print("\n" + "=" * 60)
    print("Training complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()

"""
ML training engine for IFM Analyzer.
Orchestrates model training, evaluation, and persistence.
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
from datetime import datetime
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import pickle

from .feature_engineering import TransactionFeatureExtractor

logger = logging.getLogger(__name__)


class ModelTrainer:
    """
    Trains machine learning models on transaction input/output pairs.
    Supports XGBoost and ensemble models for predicting database outputs from transaction inputs.
    """

    def __init__(self, config):
        """
        Initialize the model trainer

        Args:
            config: Configuration object
        """
        logger.info("Initializing ModelTrainer")

        self.config = config

        # Paths
        self.data_dir = Path(config.training.data_path)
        self.model_path = Path(config.training.model_output)
        self.model_path.mkdir(parents=True, exist_ok=True)

        # Model configuration
        self.model_type = config.model.type

        # Training parameters
        self.batch_size = config.get('training.batch_size', 32)
        self.validation_split = config.training.validation_split
        self.test_split = config.training.test_split

        # Models
        self.model = None
        self.feature_extractor = None

        logger.info(f"Model trainer initialized with type: {self.model_type}")

    def train_from_captured_data(self) -> Dict[str, Any]:
        """
        Train model using all captured transaction data.
        Returns training metrics and statistics.
        """
        logger.info("="*70)
        logger.info("STARTING MODEL TRAINING")
        logger.info("="*70)

        training_start = datetime.now()
        metrics = {}

        try:
            # Step 1: Load transaction data
            logger.info("Step 1/6: Loading transaction data...")
            transactions = self._load_all_transactions()

            if not transactions:
                logger.warning("No transaction data found for training")
                return {
                    'status': 'failed',
                    'error': 'No transaction data available',
                    'transactions_loaded': 0
                }

            logger.info(f"Loaded {len(transactions)} transactions")

            # Step 2: Filter and validate transactions
            logger.info("Step 2/6: Filtering valid transactions...")
            valid_transactions = self._filter_valid_transactions(transactions)
            logger.info(f"Valid transactions: {len(valid_transactions)}")

            min_transactions = self.config.training.validation.get('min_transactions', 10)
            if len(valid_transactions) < min_transactions:
                logger.warning(f"Insufficient valid transactions for training: {len(valid_transactions)}")
                return {
                    'status': 'failed',
                    'error': f'Insufficient valid transactions (need at least {min_transactions})',
                    'transactions_loaded': len(transactions),
                    'valid_transactions': len(valid_transactions)
                }

            # Step 3: Feature engineering
            logger.info("Step 3/6: Extracting features...")
            X, y = self._extract_features(valid_transactions)

            if X.shape[0] == 0:
                logger.error("Feature extraction produced no samples")
                return {
                    'status': 'failed',
                    'error': 'Feature extraction failed',
                    'transactions_loaded': len(transactions)
                }

            logger.info(f"Feature matrix: X={X.shape}, y={y.shape}")

            # Step 4: Split data
            logger.info("Step 4/6: Splitting data into train/validation/test...")
            X_train, X_temp, y_train, y_temp = train_test_split(
                X, y,
                test_size=(self.validation_split + self.test_split),
                random_state=42
            )

            # Split temp into validation and test
            val_ratio = self.validation_split / (self.validation_split + self.test_split)
            X_val, X_test, y_val, y_test = train_test_split(
                X_temp, y_temp,
                test_size=(1 - val_ratio),
                random_state=42
            )

            logger.info(f"Train: {X_train.shape[0]}, Val: {X_val.shape[0]}, Test: {X_test.shape[0]}")

            # Step 5: Train model
            logger.info("Step 5/6: Training model...")
            train_metrics = self._train_model(X_train, y_train, X_val, y_val)
            logger.info(f"Training completed: {train_metrics}")

            # Step 6: Evaluate on test set
            logger.info("Step 6/6: Evaluating model on test set...")
            test_metrics = self._evaluate_model(X_test, y_test)
            logger.info(f"Test metrics: {test_metrics}")

            # Save model
            logger.info("Saving trained model...")
            model_info = self._save_model()

            # Prepare final metrics
            training_duration = (datetime.now() - training_start).total_seconds()

            metrics = {
                'status': 'success',
                'training_duration_seconds': training_duration,
                'transactions_loaded': len(transactions),
                'valid_transactions': len(valid_transactions),
                'train_samples': X_train.shape[0],
                'validation_samples': X_val.shape[0],
                'test_samples': X_test.shape[0],
                'feature_dimensions': X.shape[1],
                'target_dimensions': y.shape[1] if len(y.shape) > 1 else 1,
                'train_metrics': train_metrics,
                'test_metrics': test_metrics,
                'model_type': self.model_type,
                'model_path': str(self.model_path),
                'model_file': model_info['model_file'],
                'feature_extractor_file': model_info['feature_file'],
                'timestamp': datetime.now().isoformat()
            }

            logger.info("="*70)
            logger.info("TRAINING COMPLETE")
            logger.info("="*70)
            logger.info(f"Status: {metrics['status']}")
            logger.info(f"Duration: {training_duration:.1f}s")
            logger.info(f"Samples: Train={X_train.shape[0]}, Val={X_val.shape[0]}, Test={X_test.shape[0]}")
            logger.info(f"Test R²: {test_metrics.get('r2_score', 0):.4f}")
            logger.info(f"Test MAE: {test_metrics.get('mae', 0):.4f}")
            logger.info("="*70)

            return metrics

        except Exception as e:
            logger.error(f"Error during training: {e}", exc_info=True)
            return {
                'status': 'failed',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _load_all_transactions(self) -> List[Dict[str, Any]]:
        """Load all transaction data from saved JSON files"""
        logger.debug(f"Loading transactions from {self.data_dir}")

        all_transactions = []

        if not self.data_dir.exists():
            logger.warning(f"Data directory does not exist: {self.data_dir}")
            return []

        # Find all JSON files
        json_files = list(self.data_dir.glob("transactions_*.json"))
        logger.debug(f"Found {len(json_files)} transaction files")

        for json_file in json_files:
            try:
                with open(json_file, 'r') as f:
                    transactions = json.load(f)

                if isinstance(transactions, list):
                    all_transactions.extend(transactions)
                    logger.debug(f"Loaded {len(transactions)} transactions from {json_file.name}")
                else:
                    logger.warning(f"Unexpected data format in {json_file.name}")

            except Exception as e:
                logger.error(f"Error loading {json_file}: {e}")
                continue

        logger.info(f"Loaded {len(all_transactions)} total transactions from {len(json_files)} files")
        return all_transactions

    def _filter_valid_transactions(self, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter out invalid or incomplete transactions"""
        from collections import Counter

        valid = []
        status_counter = Counter()
        skip_reasons = Counter()

        for transaction in transactions:
            # Count status codes
            status = transaction.get('response_status', 'missing')
            status_counter[status] += 1

            # Check required fields
            if 'input_payload' not in transaction:
                skip_reasons['missing_input_payload'] += 1
                logger.debug(f"Skipping transaction {transaction.get('transaction_id')}: missing input_payload")
                continue

            # Accept any status code that indicates we got a response
            if not isinstance(status, int) or status < 100 or status >= 600:
                skip_reasons['invalid_status'] += 1
                logger.debug(f"Skipping transaction {transaction.get('transaction_id')}: invalid status {status}")
                continue

            valid.append(transaction)

        # Log status code distribution
        logger.info("="*50)
        logger.info("TRANSACTION STATUS DISTRIBUTION")
        logger.info("="*50)
        for status, count in status_counter.most_common(10):
            pct = (count / len(transactions) * 100) if transactions else 0
            logger.info(f"  Status {status}: {count:,} ({pct:.1f}%)")

        if skip_reasons:
            logger.info("\nSkip reasons:")
            for reason, count in skip_reasons.items():
                logger.info(f"  {reason}: {count:,}")

        logger.info("="*50)
        logger.info(f"Filtered {len(valid)}/{len(transactions)} valid transactions")

        return valid

    def _extract_features(self, transactions: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
        """Extract features from transactions"""
        logger.debug("Extracting features from transactions")

        self.feature_extractor = TransactionFeatureExtractor()

        # Fit and transform
        X, y = self.feature_extractor.fit_transform(transactions)

        logger.info(f"Feature extraction complete: X={X.shape}, y={y.shape}")

        return X, y

    def _train_model(self, X_train: np.ndarray, y_train: np.ndarray,
                     X_val: np.ndarray, y_val: np.ndarray) -> Dict[str, float]:
        """Train the ML model"""
        logger.info(f"Training {self.model_type} model...")

        if self.model_type == 'xgboost':
            return self._train_xgboost(X_train, y_train, X_val, y_val)
        elif self.model_type == 'random_forest':
            return self._train_random_forest(X_train, y_train, X_val, y_val)
        else:
            logger.warning(f"Unknown model type: {self.model_type}, defaulting to XGBoost")
            return self._train_xgboost(X_train, y_train, X_val, y_val)

    def _train_xgboost(self, X_train: np.ndarray, y_train: np.ndarray,
                       X_val: np.ndarray, y_val: np.ndarray) -> Dict[str, float]:
        """Train XGBoost model"""
        try:
            import xgboost as xgb
        except ImportError:
            logger.error("XGBoost not installed. Install with: pip install xgboost")
            raise

        logger.info("Training XGBoost model...")

        # Get parameters from config
        xgb_config = self.config.model.xgboost

        # Determine if this is multi-output regression
        is_multi_output = len(y_train.shape) > 1 and y_train.shape[1] > 1

        if is_multi_output:
            logger.info(f"Training multi-output model with {y_train.shape[1]} targets")
            from sklearn.multioutput import MultiOutputRegressor

            base_model = xgb.XGBRegressor(
                n_estimators=xgb_config['n_estimators'],
                max_depth=xgb_config['max_depth'],
                learning_rate=xgb_config['learning_rate'],
                objective=xgb_config['objective'],
                random_state=xgb_config['random_state'],
                n_jobs=-1
            )

            self.model = MultiOutputRegressor(base_model)
        else:
            logger.info("Training single-output model")
            self.model = xgb.XGBRegressor(
                n_estimators=xgb_config['n_estimators'],
                max_depth=xgb_config['max_depth'],
                learning_rate=xgb_config['learning_rate'],
                objective=xgb_config['objective'],
                random_state=xgb_config['random_state'],
                n_jobs=-1
            )

        # Train
        logger.debug("Fitting model to training data...")
        self.model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)] if not is_multi_output else None,
            verbose=False
        )

        # Evaluate on validation set
        logger.debug("Evaluating on validation set...")
        y_val_pred = self.model.predict(X_val)

        metrics = self._compute_metrics(y_val, y_val_pred)

        logger.info(f"Validation metrics: MAE={metrics['mae']:.4f}, RMSE={metrics['rmse']:.4f}, R²={metrics['r2_score']:.4f}")

        return metrics

    def _train_random_forest(self, X_train: np.ndarray, y_train: np.ndarray,
                            X_val: np.ndarray, y_val: np.ndarray) -> Dict[str, float]:
        """Train Random Forest model"""
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.multioutput import MultiOutputRegressor

        logger.info("Training Random Forest model...")

        # Get parameters from config
        rf_config = self.config.model.random_forest

        # Determine if this is multi-output regression
        is_multi_output = len(y_train.shape) > 1 and y_train.shape[1] > 1

        if is_multi_output:
            logger.info(f"Training multi-output model with {y_train.shape[1]} targets")
            base_model = RandomForestRegressor(
                n_estimators=rf_config['n_estimators'],
                max_depth=rf_config['max_depth'],
                min_samples_split=rf_config['min_samples_split'],
                min_samples_leaf=rf_config['min_samples_leaf'],
                random_state=rf_config['random_state'],
                n_jobs=-1
            )
            self.model = MultiOutputRegressor(base_model)
        else:
            self.model = RandomForestRegressor(
                n_estimators=rf_config['n_estimators'],
                max_depth=rf_config['max_depth'],
                min_samples_split=rf_config['min_samples_split'],
                min_samples_leaf=rf_config['min_samples_leaf'],
                random_state=rf_config['random_state'],
                n_jobs=-1
            )

        # Train
        logger.debug("Fitting model to training data...")
        self.model.fit(X_train, y_train)

        # Evaluate on validation set
        logger.debug("Evaluating on validation set...")
        y_val_pred = self.model.predict(X_val)

        metrics = self._compute_metrics(y_val, y_val_pred)

        logger.info(f"Validation metrics: MAE={metrics['mae']:.4f}, RMSE={metrics['rmse']:.4f}, R²={metrics['r2_score']:.4f}")

        return metrics

    def _evaluate_model(self, X_test: np.ndarray, y_test: np.ndarray) -> Dict[str, float]:
        """Evaluate model on test set"""
        logger.debug("Evaluating model on test set...")

        y_test_pred = self.model.predict(X_test)

        metrics = self._compute_metrics(y_test, y_test_pred)

        logger.info(f"Test metrics: MAE={metrics['mae']:.4f}, RMSE={metrics['rmse']:.4f}, R²={metrics['r2_score']:.4f}")

        return metrics

    def _compute_metrics(self, y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        """Compute evaluation metrics"""
        metrics = {
            'mse': float(mean_squared_error(y_true, y_pred)),
            'mae': float(mean_absolute_error(y_true, y_pred)),
            'rmse': float(np.sqrt(mean_squared_error(y_true, y_pred)))
        }

        try:
            metrics['r2_score'] = float(r2_score(y_true, y_pred))
        except:
            metrics['r2_score'] = 0.0

        return metrics

    def _save_model(self) -> Dict[str, str]:
        """Save trained model and feature extractor"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save model
        model_file = self.model_path / f"model_{timestamp}.pkl"
        with open(model_file, 'wb') as f:
            pickle.dump(self.model, f)
        logger.info(f"Model saved to {model_file}")

        # Save feature extractor
        feature_file = self.model_path / f"feature_extractor_{timestamp}.pkl"
        if self.feature_extractor:
            self.feature_extractor.save_to_file(str(feature_file))
            logger.info(f"Feature extractor saved to {feature_file}")

        # Save latest model (copy)
        latest_model_file = self.model_path / "model_latest.pkl"
        latest_feature_file = self.model_path / "feature_extractor_latest.pkl"

        with open(model_file, 'rb') as src, open(latest_model_file, 'wb') as dst:
            dst.write(src.read())

        if self.feature_extractor:
            with open(feature_file, 'rb') as src, open(latest_feature_file, 'wb') as dst:
                dst.write(src.read())

        logger.info("Latest model files updated")

        # Cleanup old models if configured
        self._cleanup_old_models()

        return {
            'model_file': str(model_file),
            'feature_file': str(feature_file)
        }

    def _cleanup_old_models(self):
        """Remove old model files based on versioning config"""
        if not self.config.model.versioning.get('auto_cleanup', True):
            return

        keep_n = self.config.model.versioning.get('keep_last_n_models', 10)

        # Get all model files (excluding latest)
        model_files = sorted(
            [f for f in self.model_path.glob("model_*.pkl") if 'latest' not in f.name],
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )

        # Remove old files
        for old_file in model_files[keep_n:]:
            try:
                old_file.unlink()
                logger.debug(f"Removed old model file: {old_file}")

                # Also remove corresponding feature extractor
                fe_file = old_file.parent / f"feature_extractor_{old_file.stem.split('_', 1)[1]}.pkl"
                if fe_file.exists():
                    fe_file.unlink()
                    logger.debug(f"Removed old feature extractor: {fe_file}")

            except Exception as e:
                logger.warning(f"Failed to remove old file {old_file}: {e}")

    def load_latest_model(self) -> bool:
        """Load the latest trained model"""
        model_file = self.model_path / "model_latest.pkl"
        feature_file = self.model_path / "feature_extractor_latest.pkl"

        if not model_file.exists():
            logger.warning("No trained model found")
            return False

        try:
            # Load model
            with open(model_file, 'rb') as f:
                self.model = pickle.load(f)
            logger.info(f"Model loaded from {model_file}")

            # Load feature extractor
            if feature_file.exists():
                self.feature_extractor = TransactionFeatureExtractor()
                self.feature_extractor.load_from_file(str(feature_file))
                logger.info(f"Feature extractor loaded from {feature_file}")

            return True

        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return False

    def predict(self, transactions: List[Dict[str, Any]]) -> np.ndarray:
        """
        Make predictions on new transactions.
        Requires model to be loaded first.
        """
        if self.model is None:
            logger.error("No model loaded for prediction")
            raise ValueError("Model not loaded. Call load_latest_model() first.")

        if self.feature_extractor is None:
            logger.error("No feature extractor loaded")
            raise ValueError("Feature extractor not loaded")

        # Extract features
        X, _ = self.feature_extractor.transform(transactions)

        # Predict
        predictions = self.model.predict(X)

        return predictions

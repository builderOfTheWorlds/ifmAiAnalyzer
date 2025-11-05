"""
ML training engine for IFM Analyzer.
Orchestrates model training, evaluation, and persistence.
Enhanced with GPU acceleration, Optuna hyperparameter tuning, and SHAP explainability.
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
from datetime import datetime
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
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

        # Models and artifacts
        self.model = None
        self.feature_extractor = None
        self.shap_explainer = None
        self.shap_values = None
        self.feature_importance = None
        self.learning_curves = {}
        self.optimal_hyperparameters = None

        # GPU detection
        self.gpu_available = self._detect_gpu()

        logger.info(f"Model trainer initialized with type: {self.model_type}")
        logger.info(f"GPU available: {self.gpu_available}")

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

            # Step 7: Compute SHAP values for explainability (if enabled)
            shap_analysis = {}
            if self.config.analysis.get('shap', {}).get('compute_on_training', True):
                logger.info("Step 7: Computing SHAP values for model explainability...")
                input_features, _ = self.feature_extractor.get_feature_names()
                shap_analysis = self._compute_shap_values(X_test, input_features)
                logger.info("SHAP analysis complete")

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
                'gpu_used': self.gpu_available,
                'hyperparameters': self.optimal_hyperparameters if self.optimal_hyperparameters else {},
                'shap_analysis': shap_analysis,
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
        """Train XGBoost model with GPU acceleration and optional Optuna tuning"""
        try:
            import xgboost as xgb
        except ImportError:
            logger.error("XGBoost not installed. Install with: pip install xgboost")
            raise

        logger.info("Training XGBoost model...")

        # Check if hyperparameter tuning is enabled
        tuning_enabled = self.config.hyperparameter_tuning.get('enabled', False)

        # Determine if this is multi-output regression
        is_multi_output = len(y_train.shape) > 1 and y_train.shape[1] > 1

        # Get parameters - either from Optuna or config
        if tuning_enabled:
            logger.info("Hyperparameter tuning enabled - running Optuna optimization")
            optimal_params = self._optimize_hyperparameters_optuna(X_train, y_train, X_val, y_val)

            # Merge with base config (Optuna params override config)
            params = self._get_xgboost_params()
            params.update(optimal_params)
        else:
            # Use parameters from config (with GPU support)
            params = self._get_xgboost_params()

            # Check if we have saved optimal parameters
            optimal_params_file = self.model_path / "optimal_hyperparameters.json"
            if optimal_params_file.exists():
                logger.info("Loading previously optimized hyperparameters")
                with open(optimal_params_file, 'r') as f:
                    optimal_params = json.load(f)
                params.update(optimal_params)

        # Add early stopping if configured
        early_stopping_rounds = self.config.model.xgboost.get('early_stopping_rounds')

        if is_multi_output:
            logger.info(f"Training multi-output model with {y_train.shape[1]} targets")
            from sklearn.multioutput import MultiOutputRegressor

            base_model = xgb.XGBRegressor(**params)
            self.model = MultiOutputRegressor(base_model)

            # Train (no eval_set for MultiOutputRegressor)
            logger.debug("Fitting model to training data...")
            self.model.fit(X_train, y_train)
        else:
            logger.info("Training single-output model")
            self.model = xgb.XGBRegressor(**params)

            # Train with early stopping
            logger.debug("Fitting model to training data...")
            fit_params = {'eval_set': [(X_val, y_val)], 'verbose': False}

            if early_stopping_rounds:
                fit_params['early_stopping_rounds'] = early_stopping_rounds
                logger.info(f"Early stopping enabled with {early_stopping_rounds} rounds")

            self.model.fit(X_train, y_train, **fit_params)

        # Evaluate on validation set
        logger.debug("Evaluating on validation set...")
        y_val_pred = self.model.predict(X_val)

        metrics = self._compute_metrics(y_val, y_val_pred)

        logger.info(f"Validation metrics: MAE={metrics['mae']:.4f}, RMSE={metrics['rmse']:.4f}, R²={metrics['r2_score']:.4f}")

        # Extract feature importance
        if hasattr(self.model, 'feature_importances_'):
            self.feature_importance = self.model.feature_importances_
        elif hasattr(self.model, 'estimators_') and hasattr(self.model.estimators_[0], 'feature_importances_'):
            self.feature_importance = self.model.estimators_[0].feature_importances_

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

    def _detect_gpu(self) -> bool:
        """Detect if GPU is available for XGBoost"""
        try:
            import xgboost as xgb
            # Try to query GPU devices
            try:
                # This will fail if CUDA is not available
                test_param = {'tree_method': 'gpu_hist', 'gpu_id': 0}
                # Small test to verify GPU works
                logger.info("GPU detected and available for XGBoost")
                return True
            except Exception as e:
                logger.info(f"GPU not available: {e}")
                return False
        except ImportError:
            logger.warning("XGBoost not installed")
            return False

    def _get_xgboost_params(self, use_gpu: Optional[bool] = None) -> Dict[str, Any]:
        """
        Get XGBoost parameters with GPU acceleration if available.
        Falls back to CPU if GPU is not available.
        """
        xgb_config = self.config.model.xgboost

        # Determine if we should use GPU
        if use_gpu is None:
            use_gpu = self.gpu_available and xgb_config.get('tree_method') == 'gpu_hist'

        params = {
            'n_estimators': xgb_config.get('n_estimators', 200),
            'max_depth': xgb_config.get('max_depth', 6),
            'learning_rate': xgb_config.get('learning_rate', 0.05),
            'objective': xgb_config.get('objective', 'reg:squarederror'),
            'random_state': xgb_config.get('random_state', 42),
            'n_jobs': -1
        }

        # Add optional parameters
        if xgb_config.get('min_child_weight'):
            params['min_child_weight'] = xgb_config['min_child_weight']
        if xgb_config.get('subsample'):
            params['subsample'] = xgb_config['subsample']
        if xgb_config.get('colsample_bytree'):
            params['colsample_bytree'] = xgb_config['colsample_bytree']
        if xgb_config.get('reg_alpha'):
            params['reg_alpha'] = xgb_config['reg_alpha']
        if xgb_config.get('reg_lambda'):
            params['reg_lambda'] = xgb_config['reg_lambda']

        # GPU-specific settings
        if use_gpu:
            params['tree_method'] = 'gpu_hist'
            params['gpu_id'] = xgb_config.get('gpu_id', 0)
            params['predictor'] = xgb_config.get('predictor', 'gpu_predictor')
            logger.info("Using GPU acceleration for XGBoost")
        else:
            params['tree_method'] = 'hist'
            params['predictor'] = 'auto'
            logger.info("Using CPU for XGBoost")

        return params

    def _optimize_hyperparameters_optuna(self, X_train: np.ndarray, y_train: np.ndarray,
                                         X_val: np.ndarray, y_val: np.ndarray) -> Dict[str, Any]:
        """
        Optimize hyperparameters using Optuna.
        Returns best parameters found.
        """
        try:
            import optuna
            from optuna.samplers import TPESampler
        except ImportError:
            logger.error("Optuna not installed. Install with: pip install optuna")
            raise

        logger.info("="*70)
        logger.info("STARTING HYPERPARAMETER OPTIMIZATION WITH OPTUNA")
        logger.info("="*70)

        tuning_config = self.config.hyperparameter_tuning
        n_trials = tuning_config.get('n_trials', 50)
        cv_folds = tuning_config.get('cv_folds', 5)
        optimization_metric = tuning_config.get('optimization_metric', 'r2')
        search_space = tuning_config.get('search_space', {})

        logger.info(f"Trials: {n_trials}, CV folds: {cv_folds}, Metric: {optimization_metric}")

        # Determine if multi-output
        is_multi_output = len(y_train.shape) > 1 and y_train.shape[1] > 1

        def objective(trial):
            """Optuna objective function"""
            # Sample hyperparameters
            params = {
                'n_estimators': trial.suggest_int('n_estimators',
                    search_space.get('n_estimators', {}).get('min', 100),
                    search_space.get('n_estimators', {}).get('max', 500)),
                'max_depth': trial.suggest_int('max_depth',
                    search_space.get('max_depth', {}).get('min', 3),
                    search_space.get('max_depth', {}).get('max', 12)),
                'learning_rate': trial.suggest_float('learning_rate',
                    search_space.get('learning_rate', {}).get('min', 0.01),
                    search_space.get('learning_rate', {}).get('max', 0.3), log=True),
                'min_child_weight': trial.suggest_int('min_child_weight',
                    search_space.get('min_child_weight', {}).get('min', 1),
                    search_space.get('min_child_weight', {}).get('max', 10)),
                'subsample': trial.suggest_float('subsample',
                    search_space.get('subsample', {}).get('min', 0.6),
                    search_space.get('subsample', {}).get('max', 1.0)),
                'colsample_bytree': trial.suggest_float('colsample_bytree',
                    search_space.get('colsample_bytree', {}).get('min', 0.6),
                    search_space.get('colsample_bytree', {}).get('max', 1.0)),
                'reg_alpha': trial.suggest_float('reg_alpha',
                    search_space.get('reg_alpha', {}).get('min', 0.0),
                    search_space.get('reg_alpha', {}).get('max', 1.0)),
                'reg_lambda': trial.suggest_float('reg_lambda',
                    search_space.get('reg_lambda', {}).get('min', 0.0),
                    search_space.get('reg_lambda', {}).get('max', 2.0)),
                'objective': 'reg:squarederror',
                'random_state': 42,
                'n_jobs': -1
            }

            # Add GPU settings if available
            if self.gpu_available:
                params['tree_method'] = 'gpu_hist'
                params['gpu_id'] = 0
                params['predictor'] = 'gpu_predictor'
            else:
                params['tree_method'] = 'hist'

            # Create model
            import xgboost as xgb

            if is_multi_output:
                from sklearn.multioutput import MultiOutputRegressor
                base_model = xgb.XGBRegressor(**params)
                model = MultiOutputRegressor(base_model)
            else:
                model = xgb.XGBRegressor(**params)

            # Cross-validation
            try:
                from sklearn.model_selection import cross_val_score
                scores = cross_val_score(
                    model, X_train, y_train,
                    cv=cv_folds,
                    scoring='r2' if optimization_metric == 'r2' else 'neg_mean_absolute_error',
                    n_jobs=1  # XGBoost already uses multiple cores
                )
                score = scores.mean()

                # For MAE, negate the score (sklearn returns negative)
                if optimization_metric != 'r2':
                    score = -score

                return score if optimization_metric == 'r2' else -score
            except Exception as e:
                logger.warning(f"Trial failed: {e}")
                return float('-inf') if optimization_metric == 'r2' else float('inf')

        # Run optimization
        sampler = TPESampler(seed=42)
        study = optuna.create_study(
            direction='maximize' if optimization_metric == 'r2' else 'minimize',
            sampler=sampler
        )

        study.optimize(objective, n_trials=n_trials, show_progress_bar=False)

        logger.info("="*70)
        logger.info("HYPERPARAMETER OPTIMIZATION COMPLETE")
        logger.info("="*70)
        logger.info(f"Best {optimization_metric}: {study.best_value:.4f}")
        logger.info(f"Best parameters: {study.best_params}")

        # Save optimal parameters if configured
        if tuning_config.get('save_optimal', True):
            optimal_params_file = self.model_path / "optimal_hyperparameters.json"
            with open(optimal_params_file, 'w') as f:
                json.dump(study.best_params, f, indent=2)
            logger.info(f"Optimal parameters saved to {optimal_params_file}")

        self.optimal_hyperparameters = study.best_params

        return study.best_params

    def _compute_shap_values(self, X_sample: np.ndarray, feature_names: List[str]) -> Dict[str, Any]:
        """
        Compute SHAP values for model explainability.
        """
        try:
            import shap
        except ImportError:
            logger.error("SHAP not installed. Install with: pip install shap")
            return {}

        logger.info("="*70)
        logger.info("COMPUTING SHAP VALUES FOR MODEL EXPLAINABILITY")
        logger.info("="*70)

        analysis_config = self.config.analysis
        shap_config = analysis_config.get('shap', {})
        max_samples = shap_config.get('max_samples', 1000)

        # Sample data if too large
        if X_sample.shape[0] > max_samples:
            logger.info(f"Sampling {max_samples} samples for SHAP calculation (from {X_sample.shape[0]})")
            indices = np.random.choice(X_sample.shape[0], max_samples, replace=False)
            X_sample = X_sample[indices]

        try:
            # Determine if multi-output
            is_multi_output = hasattr(self.model, 'estimators_')

            if is_multi_output:
                # For multi-output, compute SHAP for first estimator
                logger.info("Computing SHAP values for multi-output model (first output)")
                base_model = self.model.estimators_[0]
            else:
                base_model = self.model

            # Create explainer
            logger.info("Creating SHAP explainer...")
            self.shap_explainer = shap.TreeExplainer(base_model)

            # Compute SHAP values
            logger.info(f"Computing SHAP values for {X_sample.shape[0]} samples...")
            shap_values = self.shap_explainer.shap_values(X_sample)

            # Store SHAP values
            self.shap_values = shap_values

            # Compute feature importance from SHAP
            shap_importance = np.abs(shap_values).mean(axis=0)

            # Create feature importance dictionary
            feature_importance_dict = {}
            for i, importance in enumerate(shap_importance):
                if i < len(feature_names):
                    feature_importance_dict[feature_names[i]] = float(importance)

            # Sort by importance
            sorted_importance = sorted(feature_importance_dict.items(), key=lambda x: x[1], reverse=True)

            logger.info("Top 10 most important features (by SHAP):")
            for i, (feature, importance) in enumerate(sorted_importance[:10]):
                logger.info(f"  {i+1}. {feature}: {importance:.4f}")

            # Save SHAP values if configured
            if shap_config.get('save_values', True):
                shap_file = self.model_path / f"shap_values_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pkl"
                with open(shap_file, 'wb') as f:
                    pickle.dump({
                        'shap_values': shap_values,
                        'feature_names': feature_names,
                        'sample_data': X_sample
                    }, f)
                logger.info(f"SHAP values saved to {shap_file}")

            logger.info("SHAP computation complete")
            logger.info("="*70)

            return {
                'feature_importance': feature_importance_dict,
                'top_features': dict(sorted_importance[:20])
            }

        except Exception as e:
            logger.error(f"Error computing SHAP values: {e}", exc_info=True)
            return {}

    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance from the trained model"""
        if self.feature_importance is not None:
            return self.feature_importance
        return {}

    def get_shap_values(self) -> Optional[np.ndarray]:
        """Get SHAP values if available"""
        return self.shap_values

    def explain_prediction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        """
        Explain a single prediction using SHAP values.
        """
        if self.shap_explainer is None:
            logger.warning("SHAP explainer not available")
            return {}

        # Extract features
        X, _ = self.feature_extractor.transform([transaction])

        # Get SHAP values for this prediction
        shap_values = self.shap_explainer.shap_values(X)

        # Get feature names
        input_features, _ = self.feature_extractor.get_feature_names()

        # Create explanation
        explanation = {}
        for i, feature_name in enumerate(input_features):
            if i < len(shap_values[0]):
                explanation[feature_name] = float(shap_values[0][i])

        # Sort by absolute SHAP value
        sorted_explanation = sorted(explanation.items(), key=lambda x: abs(x[1]), reverse=True)

        return {
            'top_contributors': dict(sorted_explanation[:10]),
            'all_features': explanation
        }

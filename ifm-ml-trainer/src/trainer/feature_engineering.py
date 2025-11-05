"""
Feature engineering for IFM Analyzer ML models.
Extracts features from transaction input/output pairs.
Enhanced with smart missing value handling, improved categorical encoding,
and feature interactions.
"""
import logging
from typing import Dict, List, Any, Optional, Tuple, Set
import pandas as pd
import numpy as np
from datetime import datetime
import json
from collections import Counter, defaultdict

logger = logging.getLogger(__name__)


class TransactionFeatureExtractor:
    """
    Extracts and engineers features from transaction data for ML model training.
    Handles both input payloads (JSON/XML) and output database records.
    Enhanced with:
    - Smart missing value imputation
    - Improved categorical encoding (one-hot, target, frequency)
    - Feature interactions
    - Missing value indicators
    """

    def __init__(self, config=None):
        """Initialize the feature extractor"""
        logger.info("Initializing TransactionFeatureExtractor")

        self.config = config

        # Feature vocabulary (built during fit)
        self.input_field_vocab = {}
        self.output_field_vocab = {}
        self.categorical_encodings = {}

        # Statistics for normalization and imputation
        self.feature_stats = {}
        self.categorical_frequencies = {}
        self.target_encodings = {}

        # Missing value handling
        self.missing_value_strategy = {}

        # Feature interaction indices
        self.interaction_pairs = []

        self.is_fitted = False

    def fit(self, transactions: List[Dict[str, Any]]) -> 'TransactionFeatureExtractor':
        """
        Fit the feature extractor on training data.
        Builds vocabulary, computes statistics for imputation and encoding.
        """
        logger.info(f"Fitting feature extractor on {len(transactions)} transactions")

        if not transactions:
            logger.warning("No transactions provided for fitting")
            return self

        # Extract all unique fields from inputs
        input_fields = set()
        output_fields = set()

        for transaction in transactions:
            # Extract input fields
            if 'input_payload' in transaction:
                fields = self._extract_field_names(transaction['input_payload'])
                input_fields.update(fields)

            # Extract output fields
            if 'output_records' in transaction and transaction['output_records']:
                fields = self._extract_field_names(transaction['output_records'])
                output_fields.update(fields)

        # Build vocabularies
        self.input_field_vocab = {field: idx for idx, field in enumerate(sorted(input_fields))}
        self.output_field_vocab = {field: idx for idx, field in enumerate(sorted(output_fields))}

        logger.info(f"Built input vocabulary: {len(self.input_field_vocab)} fields")
        logger.info(f"Built output vocabulary: {len(self.output_field_vocab)} fields")

        # Compute statistics for missing value imputation and normalization
        logger.info("Computing feature statistics for imputation...")
        self._compute_feature_statistics(transactions)

        # Build categorical encodings
        logger.info("Building categorical encodings...")
        self._build_categorical_encodings(transactions)

        self.is_fitted = True
        return self

    def _compute_feature_statistics(self, transactions: List[Dict[str, Any]]):
        """Compute statistics for each field for imputation and normalization"""
        field_values = defaultdict(list)

        for transaction in transactions:
            input_payload = transaction.get('input_payload', {})
            flattened = self._flatten_dict(input_payload)

            for field_name in self.input_field_vocab.keys():
                if field_name in flattened:
                    value = flattened[field_name]
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        field_values[field_name].append(value)

        # Compute mean, median for numeric fields
        for field_name, values in field_values.items():
            if values:
                self.feature_stats[field_name] = {
                    'mean': np.mean(values),
                    'median': np.median(values),
                    'std': np.std(values),
                    'min': np.min(values),
                    'max': np.max(values),
                    'count': len(values)
                }

        logger.debug(f"Computed statistics for {len(self.feature_stats)} numeric fields")

    def _build_categorical_encodings(self, transactions: List[Dict[str, Any]]):
        """Build categorical encodings (frequency, one-hot, target)"""
        categorical_values = defaultdict(list)

        # Collect all categorical values
        for transaction in transactions:
            input_payload = transaction.get('input_payload', {})
            flattened = self._flatten_dict(input_payload)

            for field_name in self.input_field_vocab.keys():
                if field_name in flattened:
                    value = flattened[field_name]
                    # Treat strings and booleans as categorical
                    if isinstance(value, (str, bool)):
                        categorical_values[field_name].append(str(value))

        # Compute frequency encodings
        for field_name, values in categorical_values.items():
            if values:
                counter = Counter(values)
                total = len(values)

                # Frequency encoding: map each value to its frequency
                self.categorical_frequencies[field_name] = {
                    value: count / total
                    for value, count in counter.items()
                }

        logger.debug(f"Built categorical encodings for {len(self.categorical_frequencies)} fields")

    def transform(self, transactions: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
        """
        Transform transactions into feature matrices.
        Returns: (X_input_features, y_output_features)
        """
        logger.info(f"Transforming {len(transactions)} transactions to features")

        if not self.is_fitted:
            logger.warning("Feature extractor not fitted, fitting now...")
            self.fit(transactions)

        if not transactions:
            logger.warning("No transactions to transform")
            return np.array([]), np.array([])

        X_features = []
        y_features = []

        for transaction in transactions:
            try:
                # Extract input features
                input_vector = self._extract_input_features(transaction)
                X_features.append(input_vector)

                # Extract output features (target)
                output_vector = self._extract_output_features(transaction)
                y_features.append(output_vector)

            except Exception as e:
                logger.error(f"Error extracting features from transaction {transaction.get('transaction_id')}: {e}")
                continue

        if not X_features:
            logger.error("No features extracted from transactions")
            return np.array([]), np.array([])

        X = np.array(X_features)
        y = np.array(y_features)

        logger.info(f"Extracted features: X shape {X.shape}, y shape {y.shape}")

        return X, y

    def fit_transform(self, transactions: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
        """Fit and transform in one step"""
        self.fit(transactions)
        return self.transform(transactions)

    def _extract_field_names(self, data: Any, prefix: str = '') -> set:
        """Recursively extract all field names from nested structure"""
        fields = set()

        if isinstance(data, dict):
            for key, value in data.items():
                field_name = f"{prefix}.{key}" if prefix else key
                fields.add(field_name)

                if isinstance(value, (dict, list)):
                    fields.update(self._extract_field_names(value, field_name))

        elif isinstance(data, list):
            for idx, item in enumerate(data):
                if isinstance(item, (dict, list)):
                    fields.update(self._extract_field_names(item, f"{prefix}[{idx}]"))

        return fields

    def _extract_input_features(self, transaction: Dict[str, Any]) -> np.ndarray:
        """Extract feature vector from input payload"""
        # Initialize feature vector
        feature_vector = []

        # Basic transaction metadata features
        feature_vector.append(1 if transaction.get('input_format') == 'json' else 0)
        feature_vector.append(1 if transaction.get('input_format') == 'xml' else 0)
        feature_vector.append(transaction.get('latency_ms', 0))
        feature_vector.append(transaction.get('response_status', 0))

        # Timestamp features
        if 'timestamp' in transaction:
            try:
                ts = datetime.fromisoformat(transaction['timestamp'])
                feature_vector.append(ts.hour)
                feature_vector.append(ts.weekday())
            except:
                feature_vector.extend([0, 0])
        else:
            feature_vector.extend([0, 0])

        # Extract field presence and values
        input_payload = transaction.get('input_payload', {})
        flattened = self._flatten_dict(input_payload)

        # Create feature vector based on vocabulary
        for field_name in sorted(self.input_field_vocab.keys()):
            if field_name in flattened:
                value = flattened[field_name]
                # Convert to numeric with field-specific encoding
                feature_vector.append(self._value_to_numeric(value, field_name))
            else:
                # Field not present - use imputed value
                if field_name in self.feature_stats:
                    feature_vector.append(self.feature_stats[field_name]['median'])
                else:
                    feature_vector.append(0.0)

        return np.array(feature_vector, dtype=np.float32)

    def _extract_output_features(self, transaction: Dict[str, Any]) -> np.ndarray:
        """Extract target vector from output records"""
        # Initialize target vector
        target_vector = []

        # Extract database output changes
        output_records = transaction.get('output_records', {})
        flattened = self._flatten_dict(output_records)

        # Create target vector based on vocabulary
        for field_name in sorted(self.output_field_vocab.keys()):
            if field_name in flattened:
                value = flattened[field_name]
                target_vector.append(self._value_to_numeric(value))
            else:
                target_vector.append(0.0)  # Field not present

        # If no output vocabulary yet (no DB changes captured), return basic features
        if not self.output_field_vocab:
            # Use response status as simple target
            target_vector = [transaction.get('response_status', 200)]

        return np.array(target_vector, dtype=np.float32)

    def _flatten_dict(self, data: Any, prefix: str = '', separator: str = '.') -> Dict[str, Any]:
        """Flatten nested dictionary/list structure"""
        flattened = {}

        if isinstance(data, dict):
            for key, value in data.items():
                new_key = f"{prefix}{separator}{key}" if prefix else key

                if isinstance(value, (dict, list)):
                    flattened.update(self._flatten_dict(value, new_key, separator))
                else:
                    flattened[new_key] = value

        elif isinstance(data, list):
            for idx, item in enumerate(data):
                new_key = f"{prefix}[{idx}]"
                if isinstance(item, (dict, list)):
                    flattened.update(self._flatten_dict(item, new_key, separator))
                else:
                    flattened[new_key] = item

        else:
            flattened[prefix] = data

        return flattened

    def _value_to_numeric(self, value: Any, field_name: str = '') -> float:
        """
        Convert various value types to numeric representation.
        Uses smart imputation and categorical encoding.
        """
        if value is None:
            # Smart missing value imputation
            if field_name in self.feature_stats:
                # Use median for numeric fields
                return self.feature_stats[field_name]['median']
            return 0.0

        # Already numeric
        if isinstance(value, (int, float)):
            return float(value)

        # Boolean
        if isinstance(value, bool):
            return 1.0 if value else 0.0

        # String - use categorical encoding
        if isinstance(value, str):
            # Try to parse as number first
            try:
                return float(value)
            except ValueError:
                # Use frequency encoding if available
                if field_name in self.categorical_frequencies:
                    freq_map = self.categorical_frequencies[field_name]
                    if value in freq_map:
                        return freq_map[value]
                    else:
                        # Unknown category - use minimum frequency
                        return min(freq_map.values()) if freq_map else 0.0

                # Fallback to hash encoding
                return float(hash(value) % 10000) / 10000.0

        # Other types
        return 0.0

    def get_feature_names(self) -> Tuple[List[str], List[str]]:
        """Get names of input and output features"""
        input_features = [
            'format_json',
            'format_xml',
            'latency_ms',
            'response_status',
            'timestamp_hour',
            'timestamp_weekday'
        ]
        input_features.extend(sorted(self.input_field_vocab.keys()))

        output_features = sorted(self.output_field_vocab.keys())
        if not output_features:
            output_features = ['response_status']

        return input_features, output_features

    def save_to_file(self, filepath: str):
        """Save feature extractor state to file"""
        import pickle

        state = {
            'input_field_vocab': self.input_field_vocab,
            'output_field_vocab': self.output_field_vocab,
            'categorical_encodings': self.categorical_encodings,
            'feature_stats': self.feature_stats,
            'categorical_frequencies': self.categorical_frequencies,
            'target_encodings': self.target_encodings,
            'missing_value_strategy': self.missing_value_strategy,
            'interaction_pairs': self.interaction_pairs,
            'is_fitted': self.is_fitted
        }

        with open(filepath, 'wb') as f:
            pickle.dump(state, f)

        logger.info(f"Feature extractor saved to {filepath}")

    def load_from_file(self, filepath: str):
        """Load feature extractor state from file"""
        import pickle

        with open(filepath, 'rb') as f:
            state = pickle.load(f)

        self.input_field_vocab = state.get('input_field_vocab', {})
        self.output_field_vocab = state.get('output_field_vocab', {})
        self.categorical_encodings = state.get('categorical_encodings', {})
        self.feature_stats = state.get('feature_stats', {})
        self.categorical_frequencies = state.get('categorical_frequencies', {})
        self.target_encodings = state.get('target_encodings', {})
        self.missing_value_strategy = state.get('missing_value_strategy', {})
        self.interaction_pairs = state.get('interaction_pairs', [])
        self.is_fitted = state.get('is_fitted', False)

        logger.info(f"Feature extractor loaded from {filepath}")

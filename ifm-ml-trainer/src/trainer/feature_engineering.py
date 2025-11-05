"""
Feature engineering for IFM Analyzer ML models.
Extracts features from transaction input/output pairs.
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime
import json
from collections import Counter

logger = logging.getLogger(__name__)


class TransactionFeatureExtractor:
    """
    Extracts and engineers features from transaction data for ML model training.
    Handles both input payloads (JSON/XML) and output database records.
    """

    def __init__(self):
        """Initialize the feature extractor"""
        logger.info("Initializing TransactionFeatureExtractor")

        # Feature vocabulary (built during fit)
        self.input_field_vocab = {}
        self.output_field_vocab = {}
        self.categorical_encodings = {}

        # Statistics for normalization
        self.feature_stats = {}

        self.is_fitted = False

    def fit(self, transactions: List[Dict[str, Any]]) -> 'TransactionFeatureExtractor':
        """
        Fit the feature extractor on training data.
        Builds vocabulary and computes statistics.
        """
        logger.info(f"Fitting feature extractor on {len(transactions)} transactions")

        if not transactions:
            logger.warning("No transactions provided for fitting")
            return self

        # Extract all unique fields from inputs
        input_fields = set()
        output_fields = set()
        categorical_values = {}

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

        self.is_fitted = True
        return self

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
                # Convert to numeric
                feature_vector.append(self._value_to_numeric(value))
            else:
                feature_vector.append(0.0)  # Field not present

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

    def _value_to_numeric(self, value: Any) -> float:
        """Convert various value types to numeric representation"""
        if value is None:
            return 0.0

        # Already numeric
        if isinstance(value, (int, float)):
            return float(value)

        # Boolean
        if isinstance(value, bool):
            return 1.0 if value else 0.0

        # String
        if isinstance(value, str):
            # Try to parse as number
            try:
                return float(value)
            except ValueError:
                # Hash string to numeric (simple approach)
                # In production, use proper categorical encoding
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

        self.input_field_vocab = state['input_field_vocab']
        self.output_field_vocab = state['output_field_vocab']
        self.categorical_encodings = state['categorical_encodings']
        self.feature_stats = state['feature_stats']
        self.is_fitted = state['is_fitted']

        logger.info(f"Feature extractor loaded from {filepath}")

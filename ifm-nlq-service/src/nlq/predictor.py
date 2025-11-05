"""
Prediction wrapper for IFM Analyzer.
Provides human-readable predictions with field mappings.
Communicates with ML Trainer service for predictions.
"""
import logging
import requests
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class IFMPredictor:
    """
    Wrapper that communicates with ML Trainer service for predictions.
    Handles request formatting and response processing.
    """

    def __init__(self, config):
        """
        Initialize the predictor.

        Args:
            config: Configuration object
        """
        logger.info("Initializing IFMPredictor")

        self.config = config
        self.is_loaded = False
        
        # Get ML Trainer service URL
        self.ml_trainer_url = config.services.ml_trainer.url
        self.ml_trainer_timeout = config.services.ml_trainer.timeout
        
        logger.info(f"ML Trainer URL: {self.ml_trainer_url}")

    def load_model(self) -> bool:
        """
        Check if ML Trainer service is available and has a trained model.

        Returns:
            True if successful
        """
        logger.info("Checking ML Trainer service availability...")

        try:
            # Check if ML Trainer service has a model available
            response = requests.get(
                f"{self.ml_trainer_url}/models/latest",
                timeout=self.ml_trainer_timeout
            )
            
            if response.status_code == 200:
                model_info = response.json()
                logger.info(f"ML Trainer has model available: {model_info.get('model_id', 'unknown')}")
                self.is_loaded = True
                return True
            elif response.status_code == 404:
                logger.warning("ML Trainer service has no trained model available")
                self.is_loaded = False
                return False
            else:
                logger.error(f"Unexpected response from ML Trainer: {response.status_code}")
                self.is_loaded = False
                return False

        except requests.exceptions.ConnectionError as e:
            logger.error(f"Cannot connect to ML Trainer service at {self.ml_trainer_url}: {e}")
            self.is_loaded = False
            return False
            
        except requests.exceptions.Timeout as e:
            logger.error(f"Timeout connecting to ML Trainer service: {e}")
            self.is_loaded = False
            return False
            
        except Exception as e:
            logger.error(f"Error checking ML Trainer service: {e}", exc_info=True)
            self.is_loaded = False
            return False

    def predict(self, payload: Dict[str, Any], target_field: Optional[str] = None, input_fields: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make a prediction based on a full input payload by calling ML Trainer service.

        Args:
            payload: Full input payload (including the 'generic' wrapper)
            target_field: Optional specific field to predict
            input_fields: The original fields provided by the user for confidence calculation

        Returns:
            Dict with prediction results
        """
        if not self.is_loaded:
            return {
                'success': False,
                'error': 'ML Trainer service not available or no model loaded',
                'predictions': {},
                'confidence': 0.0
            }

        try:
            logger.debug(f"Sending prediction request to ML Trainer with payload")

            # Format transaction for ML Trainer
            transaction = self._format_transaction(payload)
            
            # Log the transaction for debugging
            import json
            logger.info(f"Sending transaction to ML Trainer: {json.dumps(transaction, indent=2)}")
            
            # Make request to ML Trainer /predict endpoint
            response = requests.post(
                f"{self.ml_trainer_url}/predict",
                json={"transactions": [transaction]},  # Wrap in list as required
                timeout=self.ml_trainer_timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                logger.debug(f"Received prediction response from ML Trainer")
                return self._transform_ml_response(result, input_fields or {}, target_field)
                
            elif response.status_code == 503:
                return {
                    'success': False,
                    'error': 'ML Trainer service has no trained model available',
                    'predictions': {},
                    'confidence': 0.0
                }
            else:
                error_detail = response.text
                logger.error(f"ML Trainer prediction failed with status {response.status_code}: {error_detail}")
                return {
                    'success': False,
                    'error': f'ML Trainer service error: {response.status_code}',
                    'predictions': {},
                    'confidence': 0.0
                }

        except requests.exceptions.RequestException as e:
            logger.error(f"Error communicating with ML Trainer service: {e}")
            return {
                'success': False,
                'error': f'Cannot connect to ML Trainer service: {e}',
                'predictions': {},
                'confidence': 0.0
            }
        except Exception as e:
            logger.error(f"Error making prediction: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'predictions': {},
                'confidence': 0.0
            }

    def _format_transaction(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format the payload into a transaction structure expected by ML Trainer.
        """
        return {
            'input_payload': payload,
            'input_format': 'json',
            'timestamp': datetime.now().isoformat(),
            'response_status': 200, # Assume success for prediction context
            'latency_ms': 0
        }

    def _transform_ml_response(
        self, 
        ml_response: Dict[str, Any], 
        input_fields: Dict[str, Any],
        target_field: Optional[str]
    ) -> Dict[str, Any]:
        """
        Transform ML Trainer response into our predictor format.
        
        Args:
            ml_response: Response from ML Trainer /predict endpoint
            input_fields: Original input fields
            target_field: Target field if specified
            
        Returns:
            Formatted prediction result
        """
        try:
            # ML Trainer returns: {"predictions": [[...]], "model_id": "...", "timestamp": "..."}
            predictions_list = ml_response.get('predictions', [[]])[0]  # Get first (and only) prediction
            model_id = ml_response.get('model_id', 'unknown')
            timestamp = ml_response.get('timestamp')
            
            # Get field names to map predictions
            fields_info = self.get_available_fields()
            output_fields = fields_info.get('output_fields', [])
            
            # Map prediction values to field names
            predictions_dict = {}
            for idx, field_name in enumerate(output_fields):
                if idx < len(predictions_list):
                    predictions_dict[field_name] = self._format_value(predictions_list[idx])
            
            # Filter to target field if specified
            if target_field:
                if target_field in predictions_dict:
                    predictions_dict = {target_field: predictions_dict[target_field]}
                else:
                    logger.warning(f"Target field '{target_field}' not found in predictions")
            
            # Calculate confidence based on input field coverage
            confidence = self._calculate_confidence(input_fields, predictions_dict, fields_info)
            
            return {
                'success': True,
                'predictions': predictions_dict,
                'confidence': confidence,
                'model_id': model_id,
                'timestamp': timestamp,
                'raw_predictions': predictions_list
            }
            
        except Exception as e:
            logger.error(f"Error transforming ML response: {e}", exc_info=True)
            return {
                'success': False,
                'error': f'Failed to process ML Trainer response: {str(e)}',
                'predictions': {},
                'confidence': 0.0
            }

    def _format_value(self, value: float) -> Any:
        """Format a predicted value for display"""
        # Handle None/null
        if value is None:
            return None
            
        # If very close to 0, it's likely a missing/null field
        if abs(value) < 1e-6:
            return None

        # If very close to integer, return as int
        if abs(value - round(value)) < 1e-6:
            return int(round(value))

        # If it looks like a boolean (0 or 1)
        if abs(value) < 1e-6 or abs(value - 1.0) < 1e-6:
            return bool(round(value))

        # Otherwise return as float
        return round(value, 4)


    def _calculate_confidence(
        self, 
        input_fields: Dict[str, Any], 
        predictions: Dict[str, Any],
        fields_info: Dict[str, List[str]]
    ) -> float:
        """
        Calculate confidence score for predictions.
        Based on input field recognition and prediction availability.
        
        Args:
            input_fields: Input fields provided
            predictions: Generated predictions
            fields_info: Available fields info from model
            
        Returns:
            Confidence score (0.0 to 1.0)
        """
        try:
            known_fields = set(fields_info.get('input_fields', []))
            provided_fields = set(input_fields.keys())

            if len(provided_fields) == 0:
                return 0.0

            # Calculate overlap
            recognized = known_fields.intersection(provided_fields)
            recognition_ratio = len(recognized) / len(provided_fields)

            # Confidence is based on:
            # - How many input fields were recognized (70%)
            # - Whether we have predictions (30%)
            has_predictions = len(predictions) > 0

            confidence = (recognition_ratio * 0.7) + (0.3 if has_predictions else 0.0)

            return min(1.0, max(0.0, confidence))
            
        except Exception as e:
            logger.error(f"Error calculating confidence: {e}")
            return 0.5  # Default to medium confidence on error

    def get_available_fields(self) -> Dict[str, List[str]]:
        """
        Get lists of available input and output fields from ML Trainer service.

        Returns:
            Dict with 'input_fields' and 'output_fields' lists
        """
        try:
            # Try to get model info which includes field information
            response = requests.get(
                f"{self.ml_trainer_url}/models/latest",
                timeout=5
            )
            
            if response.status_code == 200:
                model_info = response.json()
                
                # Extract fields from model metadata if available
                metadata = model_info.get('metadata', {})
                
                # Check if fields are in metadata
                if 'input_fields' in metadata and 'output_fields' in metadata:
                    return {
                        'input_fields': metadata['input_fields'],
                        'output_fields': metadata['output_fields']
                    }
                
                # Otherwise return empty lists
                logger.warning("Model metadata does not contain field information")
                return {
                    'input_fields': [],
                    'output_fields': []
                }
                
        except Exception as e:
            logger.debug(f"Could not get fields from ML Trainer: {e}")

        return {
            'input_fields': [],
            'output_fields': []
        }

    def explain_prediction(self, fields: Dict[str, Any], target_field: Optional[str] = None) -> Dict[str, Any]:
        """
        Request prediction explanation from ML Trainer service.
        Note: This requires ML Trainer to implement an /explain endpoint.

        Args:
            fields: Input fields
            target_field: Field to explain

        Returns:
            Dict with explanation data
        """
        # For now, return not implemented
        # This would require adding an /explain endpoint to ML Trainer
        logger.warning("Explanation feature not yet implemented with ML Trainer service")
        return {
            'success': False,
            'error': 'Explanation feature requires ML Trainer service /explain endpoint (not yet implemented)',
            'explanation': None
        }

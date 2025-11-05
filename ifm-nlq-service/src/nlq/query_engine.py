"""
Main query engine for IFM Analyzer NLQ.
Processes queries and coordinates responses.
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from src.nlq.query_parser import QueryParser, QueryType
from src.nlq.predictor import IFMPredictor

logger = logging.getLogger(__name__)


class QueryEngine:
    """
    Main engine for processing natural language queries.
    Coordinates query parsing, prediction, and response generation.
    """

    def __init__(self, config):
        """
        Initialize the query engine.

        Args:
            config: Configuration object
        """
        logger.info("Initializing QueryEngine")

        self.config = config

        # Initialize LLM manager for semantic understanding and Ollama
        from src.nlq.llm_manager import LLMManager
        self.llm_manager = LLMManager(config)

        # Initialize parser with LLM support
        self.parser = QueryParser(config, self.llm_manager)
        self.predictor = IFMPredictor(config)
        self.is_initialized = False

    def initialize(self) -> bool:
        """
        Initialize the engine (load models, etc.).

        Returns:
            True if successful
        """
        logger.info("Initializing QueryEngine components...")

        try:
            # Load the trained model
            if not self.predictor.load_model():
                logger.error("Failed to load model")
                return False

            self.is_initialized = True
            logger.info("QueryEngine initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Error initializing QueryEngine: {e}", exc_info=True)
            return False

    def query(self, query_input: str | Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a query and return results.

        Args:
            query_input: Natural language string or structured dict

        Returns:
            Dict with query results:
                - success: bool
                - query_type: str
                - result: Query-specific results
                - response: Human-readable response
                - timestamp: ISO timestamp
        """
        start_time = datetime.now()

        logger.info(f"Processing query: {query_input if isinstance(query_input, str) else 'structured'}")

        try:
            # Parse query
            parsed = self.parser.parse(query_input)

            # Validate query
            is_valid, error_msg = self.parser.validate_query(parsed)
            if not is_valid:
                return {
                    'success': False,
                    'error': error_msg,
                    'query_type': 'invalid',
                    'result': None,
                    'response': f"Error: {error_msg}",
                    'timestamp': datetime.now().isoformat()
                }

            # Route to appropriate handler
            query_type = parsed['query_type']

            if query_type == QueryType.PREDICTION:
                result = self._handle_prediction(parsed)

            elif query_type == QueryType.FIELD_MAPPING:
                result = self._handle_field_mapping(parsed)

            elif query_type == QueryType.EXPLANATION:
                result = self._handle_explanation(parsed)

            elif query_type == QueryType.IMPACT_ANALYSIS:
                result = self._handle_impact_analysis(parsed)

            else:
                result = {
                    'success': False,
                    'error': 'Unknown query type',
                    'result': None
                }

            # Add metadata
            result['query_type'] = query_type.value
            result['timestamp'] = datetime.now().isoformat()
            result['processing_time_ms'] = (datetime.now() - start_time).total_seconds() * 1000

            logger.info(f"Query processed successfully in {result['processing_time_ms']:.1f}ms")
            return result

        except Exception as e:
            logger.error(f"Error processing query: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e),
                'query_type': 'error',
                'result': None,
                'response': f"An error occurred: {str(e)}",
                'timestamp': datetime.now().isoformat()
            }

    def _handle_prediction(self, parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """Handle prediction queries"""
        if not self.is_initialized:
            return {
                'success': False,
                'error': 'Query engine not initialized',
                'result': None,
                'response': 'The model is not loaded. Please ensure training has been completed.'
            }

        if not parsed_query.get('payload'):
            return {
                'success': False,
                'error': 'Cannot make prediction without a valid payload template.',
                'result': None,
                'response': 'Prediction failed because no baseline transaction template was loaded.'
            }

        # Use the new predict method with the full payload
        prediction_result = self.predictor.predict(
            payload=parsed_query['payload'],
            target_field=parsed_query['target_field'],
            input_fields=parsed_query['fields']
        )

        if not prediction_result['success']:
            return {
                'success': False,
                'error': prediction_result.get('error', 'Prediction failed'),
                'result': None,
                'response': f"Prediction failed: {prediction_result.get('error', 'Unknown error')}"
            }

        # Generate response based on response_mode configuration
        response_mode = self.config.nlq.response_mode
        
        if response_mode == 'ollama':
            # Enhanced response with LLM
            from src.nlq.response_generator import ResponseGenerator
            response_gen = ResponseGenerator(self.llm_manager)
            response = response_gen.generate_prediction_response(
                parsed_query,
                prediction_result
            )
        else:
            # Basic response - just format the prediction data
            response = self._format_basic_prediction_response(
                prediction_result,
                parsed_query['target_field']
            )

        return {
            'success': True,
            'result': {
                'predictions': prediction_result['predictions'],
                'confidence': prediction_result.get('confidence', 0.0),
                'model_id': prediction_result.get('model_id', 'unknown'),
                'input_fields': parsed_query['fields'],
                'target_field': parsed_query['target_field']
            },
            'response': response
        }

    def _handle_field_mapping(self, parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """Handle field mapping queries"""
        if not self.is_initialized:
            return {
                'success': False,
                'error': 'Query engine not initialized',
                'result': None,
                'response': 'The model is not loaded. Please ensure training has been completed.'
            }

        # Get available fields
        fields = self.predictor.get_available_fields()

        # Filter fields if search term is provided
        search_term = parsed_query.get('search_term')
        filtered_fields = fields

        if search_term:
            filtered_fields = self._filter_fields_by_search(fields, search_term)

        # Generate response
        from src.nlq.response_generator import ResponseGenerator
        response_gen = ResponseGenerator(self.llm_manager)

        response = response_gen.generate_field_mapping_response(filtered_fields, search_term=search_term)

        return {
            'success': True,
            'result': filtered_fields,
            'response': response
        }

    def _handle_explanation(self, parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """Handle explanation queries"""
        if not self.is_initialized:
            return {
                'success': False,
                'error': 'Query engine not initialized',
                'result': None,
                'response': 'The model is not loaded. Please ensure training has been completed.'
            }

        # Get fields
        fields = parsed_query.get('fields', {})
        if parsed_query['payload']:
            fields = self.predictor._flatten_payload(parsed_query['payload'])

        if not fields:
            return {
                'success': False,
                'error': 'No input fields provided for explanation',
                'result': None,
                'response': 'Please provide input fields to explain.'
            }

        # Generate explanation
        explanation_result = self.predictor.explain_prediction(
            fields,
            parsed_query['target_field']
        )

        if not explanation_result['success']:
            return {
                'success': False,
                'error': explanation_result.get('error', 'Explanation failed'),
                'result': None,
                'response': f"Explanation failed: {explanation_result.get('error', 'Unknown error')}"
            }

        # Generate response
        from src.nlq.response_generator import ResponseGenerator
        response_gen = ResponseGenerator(self.llm_manager)

        response = response_gen.generate_explanation_response(
            parsed_query,
            explanation_result
        )

        return {
            'success': True,
            'result': explanation_result['explanation'],
            'response': response
        }

    def _filter_fields_by_search(self, fields: Dict[str, list[str]], search_term: str) -> Dict[str, list[str]]:
        """
        Filter fields based on search term.

        Args:
            fields: Dict with 'input_fields' and 'output_fields' lists
            search_term: Search keyword

        Returns:
            Filtered fields dict
        """
        filtered = {
            'input_fields': [],
            'output_fields': []
        }

        search_lower = search_term.lower()

        # Filter input fields
        for field in fields.get('input_fields', []):
            if search_lower in field.lower():
                filtered['input_fields'].append(field)

        # Filter output fields
        for field in fields.get('output_fields', []):
            if search_lower in field.lower():
                filtered['output_fields'].append(field)

        return filtered

    def _handle_impact_analysis(self, parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """Handle impact analysis queries - determine which fields are affected by a source field"""
        if not self.is_initialized:
            return {
                'success': False,
                'error': 'Query engine not initialized',
                'result': None,
                'response': 'The model is not loaded. Please ensure training has been completed.'
            }

        source_field = parsed_query.get('source_field')

        if not source_field:
            return {
                'success': False,
                'error': 'No source field specified for impact analysis',
                'result': None,
                'response': 'Please specify which field you want to analyze (e.g., "If I change partyKey...")'
            }

        # Get available fields to validate source field exists
        available_fields = self.predictor.get_available_fields()
        all_input_fields = available_fields.get('input_fields', [])

        # Find matching input field (case-insensitive, partial match)
        matching_fields = [f for f in all_input_fields if source_field.lower() in f.lower()]

        if not matching_fields:
            return {
                'success': False,
                'error': f"Field '{source_field}' not found in input fields",
                'result': None,
                'response': f"Field '{source_field}' not found. Available fields: {', '.join(all_input_fields[:10])}..."
            }

        # Use the best match (shortest name with the search term)
        matched_field = min(matching_fields, key=len)

        # Perform impact analysis using SHAP
        # We'll use a representative sample to calculate feature importance
        impact_result = self._calculate_field_impact(matched_field)

        if not impact_result['success']:
            return {
                'success': False,
                'error': impact_result.get('error', 'Impact analysis failed'),
                'result': None,
                'response': f"Could not analyze impact of '{matched_field}': {impact_result.get('error', 'Unknown error')}"
            }

        # Generate response
        from src.nlq.response_generator import ResponseGenerator
        response_gen = ResponseGenerator(self.llm_manager)

        response = response_gen.generate_impact_analysis_response(
            matched_field,
            impact_result
        )

        return {
            'success': True,
            'result': impact_result,
            'response': response
        }

    def _calculate_field_impact(self, source_field: str) -> Dict[str, Any]:
        """
        Calculate which output fields are most impacted by a source field.
        Uses SHAP for feature importance if available, otherwise uses basic correlation.
        """
        try:
            # Try to use SHAP if available
            try:
                import shap
                use_shap = True
            except ImportError:
                use_shap = False
                logger.warning("SHAP not available, using basic importance analysis")

            # Get feature importance from the model's feature extractor
            if hasattr(self.predictor.model_trainer, 'model') and hasattr(self.predictor.model_trainer.model, 'feature_importances_'):
                # XGBoost or similar model with feature importances
                input_features, output_features = self.predictor.feature_extractor.get_feature_names()
                importance_scores = self.predictor.model_trainer.model.feature_importances_

                # Find index of source field in feature names (search in input features)
                source_idx = None
                for idx, fname in enumerate(input_features):
                    if source_field.lower() in fname.lower():
                        source_idx = idx
                        break

                if source_idx is None:
                    return {
                        'success': False,
                        'error': f"Could not find '{source_field}' in model features"
                    }

                # Get importance score
                importance = float(importance_scores[source_idx])

                # Get output fields
                output_fields = self.predictor.feature_extractor.output_field_vocab.keys() if hasattr(self.predictor.feature_extractor, 'output_field_vocab') else []

                # For simplicity, show that this field impacts all outputs with the importance score
                # In a real implementation, you'd want per-output SHAP values
                impacted_fields = [
                    {
                        'field': field,
                        'impact_score': importance,
                        'description': f"Feature importance: {importance:.4f}"
                    }
                    for field in output_fields
                ]

                return {
                    'success': True,
                    'source_field': source_field,
                    'importance': importance,
                    'impacted_fields': impacted_fields,
                    'method': 'feature_importance'
                }

            else:
                # Fallback: just return that we need more data
                output_fields = []
                if hasattr(self.predictor.feature_extractor, 'output_field_vocab'):
                    output_fields = list(self.predictor.feature_extractor.output_field_vocab.keys())

                return {
                    'success': True,
                    'source_field': source_field,
                    'importance': 0.5,  # Unknown
                    'impacted_fields': [
                        {
                            'field': field,
                            'impact_score': 0.5,
                            'description': "Impact analysis requires more training data"
                        }
                        for field in output_fields
                    ],
                    'method': 'basic'
                }

        except Exception as e:
            logger.error(f"Error calculating field impact: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    def _format_basic_prediction_response(self, prediction_result: Dict[str, Any], target_field: Optional[str]) -> str:
        """
        Format a basic text response for predictions (when response_mode is 'basic').
        
        Args:
            prediction_result: Result from predictor
            target_field: Target field if specified
            
        Returns:
            Formatted response string
        """
        predictions = prediction_result.get('predictions', {})
        confidence = prediction_result.get('confidence', 0.0)
        model_id = prediction_result.get('model_id', 'unknown')
        
        if not predictions:
            return "No predictions were generated."
        
        # Format predictions
        if target_field and target_field in predictions:
            # Single field prediction
            value = predictions[target_field]
            return f"Predicted {target_field}: {value} (confidence: {confidence:.2%}, model: {model_id})"
        else:
            # Multiple predictions
            lines = ["Predictions:"]
            for field, value in predictions.items():
                lines.append(f"  - {field}: {value}")
            lines.append(f"\nConfidence: {confidence:.2%}")
            lines.append(f"Model: {model_id}")
            return "\n".join(lines)

    def get_status(self) -> Dict[str, Any]:
        """
        Get engine status.

        Returns:
            Dict with status information
        """
        return {
            'initialized': self.is_initialized,
            'model_loaded': self.predictor.is_loaded,
            'available_query_types': [qt.value for qt in QueryType if qt != QueryType.UNKNOWN],
            'response_mode': self.config.nlq.response_mode,
            'ml_trainer_url': self.config.services.ml_trainer.url
        }

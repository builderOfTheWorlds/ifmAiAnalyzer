"""
Response generator for IFM Analyzer NLQ.
Formats query results into natural language responses.
"""
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class ResponseGenerator:
    """
    Generates natural language responses from query results.
    Can use Ollama for high-quality LLM-based responses or templates for speed.
    """

    def __init__(self, llm_manager=None):
        """
        Initialize the response generator

        Args:
            llm_manager: Optional LLM manager for Ollama-based generation
        """
        logger.debug("Initializing ResponseGenerator")
        self.llm_manager = llm_manager

        # Determine response mode
        self.response_mode = 'basic'
        if llm_manager:
            self.response_mode = getattr(llm_manager, 'response_mode', 'basic')

    def generate_prediction_response(self, parsed_query: Dict[str, Any],
                                     prediction_result: Dict[str, Any]) -> str:
        """
        Generate natural language response for prediction.

        Args:
            parsed_query: Parsed query dict
            prediction_result: Prediction results

        Returns:
            Formatted response string
        """
        predictions = prediction_result['predictions']
        confidence = prediction_result['confidence']
        target_field = parsed_query.get('target_field')

        lines = []

        # Header
        if target_field:
            lines.append(f"Prediction for '{target_field}':")
        else:
            lines.append(f"Predictions for transaction:")

        lines.append("")

        # Input summary
        input_fields = parsed_query.get('fields', {})
        if input_fields:
            lines.append("Based on inputs:")
            for field, value in list(input_fields.items())[:10]:
                lines.append(f"  • {field}: {value}")
            if len(input_fields) > 10:
                lines.append(f"  ... and {len(input_fields) - 10} more fields")
            lines.append("")

        # Predictions
        if target_field and target_field in predictions:
            # Single field prediction
            value = predictions[target_field]
            lines.append(f"Predicted value: {self._format_value(value)}")

        elif predictions:
            # Multiple predictions
            lines.append("Predicted outputs:")

            # Sort by field name
            sorted_predictions = sorted(predictions.items())

            # Show top predictions (non-null values first)
            non_null = [(k, v) for k, v in sorted_predictions if v is not None and v != 0]
            null_values = [(k, v) for k, v in sorted_predictions if v is None or v == 0]

            # Show non-null predictions
            for field, value in non_null[:20]:
                lines.append(f"  • {field}: {self._format_value(value)}")

            if len(non_null) > 20:
                lines.append(f"  ... and {len(non_null) - 20} more non-zero predictions")

            # Summarize null values
            if null_values:
                lines.append(f"  ({len(null_values)} fields predicted as null/zero)")

        else:
            lines.append("No predictions generated")

        lines.append("")

        # Confidence
        confidence_pct = confidence * 100
        confidence_label = self._get_confidence_label(confidence)
        lines.append(f"Confidence: {confidence_pct:.1f}% ({confidence_label})")

        basic_response = "\n".join(lines)

        # Optionally enhance with Ollama
        if self.response_mode == 'ollama' and self.llm_manager and self.llm_manager.ollama_available:
            try:
                prompt = f"Rewrite this transaction prediction result in a clear, professional manner:\n\n{basic_response}\n\nProvide a concise summary focusing on the key predictions and confidence level."
                ollama_response = self.llm_manager.generate_response(prompt, {
                    'query_type': 'prediction',
                    'result': prediction_result
                })
                if ollama_response:
                    return ollama_response
            except Exception as e:
                logger.warning(f"Ollama enhancement failed, using basic response: {e}")

        return basic_response

    def generate_field_mapping_response(self, fields: Dict[str, List[str]], search_term: str = None) -> str:
        """
        Generate response for field mapping query.

        Args:
            fields: Dict with 'input_fields' and 'output_fields'
            search_term: Optional search filter that was applied

        Returns:
            Formatted response string
        """
        lines = []

        input_fields = fields.get('input_fields', [])
        output_fields = fields.get('output_fields', [])

        # Header
        if search_term:
            lines.append(f"Fields matching '{search_term}':")
        else:
            lines.append("Available Fields:")
        lines.append("")

        # Input fields
        lines.append(f"Input Fields ({len(input_fields)} total):")
        if input_fields:
            for field in input_fields[:50]:
                lines.append(f"  • {field}")
            if len(input_fields) > 50:
                lines.append(f"  ... and {len(input_fields) - 50} more")
        else:
            if search_term:
                lines.append(f"  (no matches for '{search_term}')")
            else:
                lines.append("  (none)")

        lines.append("")

        # Output fields
        lines.append(f"Output Fields ({len(output_fields)} total):")
        if output_fields:
            for field in output_fields[:50]:
                lines.append(f"  • {field}")
            if len(output_fields) > 50:
                lines.append(f"  ... and {len(output_fields) - 50} more")
        else:
            if search_term:
                lines.append(f"  (no matches for '{search_term}')")
            else:
                lines.append("  (none)")

        return "\n".join(lines)

    def generate_explanation_response(self, parsed_query: Dict[str, Any],
                                      explanation_result: Dict[str, Any]) -> str:
        """
        Generate response for explanation query.

        Args:
            parsed_query: Parsed query dict
            explanation_result: Explanation results

        Returns:
            Formatted response string
        """
        explanation = explanation_result['explanation']
        target_field = explanation.get('target_field')
        top_features = explanation.get('top_features', [])

        lines = []

        # Header
        if target_field:
            lines.append(f"Explanation for '{target_field}' prediction:")
        else:
            lines.append("Prediction explanation:")

        lines.append("")

        # Top contributing features
        if top_features:
            lines.append("Top contributing factors:")
            lines.append("")

            for idx, feature_info in enumerate(top_features, 1):
                feature = feature_info['feature']
                direction = feature_info['direction']
                importance = feature_info['importance']

                # Format importance as percentage
                importance_pct = importance * 100 if importance < 10 else importance

                lines.append(f"{idx}. {feature}")
                lines.append(f"   Impact: {direction} prediction")
                lines.append(f"   Importance: {importance_pct:.2f}")
                lines.append("")

        else:
            lines.append("No feature importance data available")

        # Summary
        if explanation.get('summary'):
            lines.append(explanation['summary'])

        return "\n".join(lines)

    def generate_impact_analysis_response(self, source_field: str, impact_result: Dict[str, Any]) -> str:
        """
        Generate response for impact analysis query.

        Args:
            source_field: The field being analyzed
            impact_result: Impact analysis results

        Returns:
            Formatted response string
        """
        lines = []

        # Header
        lines.append(f"Impact Analysis for '{source_field}':")
        lines.append("")

        # Overall importance
        importance = impact_result.get('importance', 0)
        method = impact_result.get('method', 'unknown')

        if method == 'feature_importance':
            importance_pct = importance * 100
            lines.append(f"Overall Feature Importance: {importance_pct:.2f}%")
            lines.append("")

        # Impacted fields
        impacted_fields = impact_result.get('impacted_fields', [])

        if impacted_fields:
            lines.append(f"Output Fields Impacted ({len(impacted_fields)} total):")
            lines.append("")

            # Sort by impact score
            sorted_fields = sorted(impacted_fields, key=lambda x: x.get('impact_score', 0), reverse=True)

            # Show top impacted fields
            for idx, field_info in enumerate(sorted_fields[:20], 1):
                field_name = field_info['field']
                impact_score = field_info.get('impact_score', 0)
                description = field_info.get('description', '')

                # Format impact score
                if impact_score > 0:
                    impact_pct = impact_score * 100 if impact_score <= 1 else impact_score
                    lines.append(f"{idx}. {field_name}")
                    lines.append(f"   Impact Score: {impact_pct:.2f}%")
                    if description:
                        lines.append(f"   {description}")
                    lines.append("")

            if len(sorted_fields) > 20:
                lines.append(f"... and {len(sorted_fields) - 20} more fields")
                lines.append("")

        else:
            lines.append("No output fields found or impact data unavailable.")
            lines.append("")

        # Summary
        if method == 'basic':
            lines.append("Note: Detailed impact analysis requires more training data.")
            lines.append("Train the model with more transactions for accurate feature importance.")
        elif method == 'feature_importance':
            lines.append(f"The field '{source_field}' has an overall importance of {importance_pct:.2f}%")
            lines.append("in predicting output values.")

        return "\n".join(lines)

    def _format_value(self, value: Any) -> str:
        """Format a value for display"""
        if value is None:
            return "null"

        if isinstance(value, bool):
            return "true" if value else "false"

        if isinstance(value, (int, float)):
            if isinstance(value, float):
                # Format floats nicely
                if abs(value) < 0.01 and value != 0:
                    return f"{value:.6f}"
                else:
                    return f"{value:.4f}".rstrip('0').rstrip('.')
            return str(value)

        return str(value)

    def _get_confidence_label(self, confidence: float) -> str:
        """Get confidence label"""
        if confidence >= 0.9:
            return "Very High"
        elif confidence >= 0.7:
            return "High"
        elif confidence >= 0.5:
            return "Medium"
        elif confidence >= 0.3:
            return "Low"
        else:
            return "Very Low"

    def format_error(self, error_message: str) -> str:
        """Format an error message"""
        return f"Error: {error_message}"

    def format_success(self, message: str) -> str:
        """Format a success message"""
        return f"✓ {message}"

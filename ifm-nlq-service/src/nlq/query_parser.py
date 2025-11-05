"""
Natural language query parser for IFM Analyzer.
Parses user queries and extracts structured information.
"""
import re
import logging
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class QueryType(Enum):
    """Types of queries supported"""
    PREDICTION = "prediction"          # Predict output values
    FIELD_MAPPING = "field_mapping"    # List available fields
    EXPLANATION = "explanation"        # Explain a prediction
    IMPACT_ANALYSIS = "impact_analysis"  # Analyze field impact/importance
    UNKNOWN = "unknown"


class QueryParser:
    """
    Parses natural language queries and converts them to structured format.
    Supports both natural language and structured JSON input.
    Supports semantic classification via LLM manager.
    """

    def __init__(self, config=None, llm_manager=None):
        """
        Initialize the query parser

        Args:
            config: Configuration object
            llm_manager: Optional LLM manager for semantic classification
        """
        logger.info("Initializing QueryParser")

        self.config = config
        self.llm_manager = llm_manager
        self.classification_mode = 'regex'
        self.baseline_template = None
        self.field_path_map = {}

        if config and hasattr(config, 'nlq'):
            self.classification_mode = getattr(config.nlq, 'classification_mode', 'regex')
            self.baseline_template = getattr(config.nlq, 'baseline_template', None)

        if self.baseline_template:
            logger.info("Generating field path map from baseline template")
            self.field_path_map = self._generate_field_path_map(self.baseline_template)
        else:
            logger.warning("No baseline template found in config. Payload construction will be limited.")

        logger.info(f"Query parser classification mode: {self.classification_mode}")

        # Patterns for query type detection
        self.prediction_patterns = [
            r'what will.*be', r'predict', r'if.*then', r'what.*will.*happen', r'calculate', r'estimate'
        ]
        self.field_mapping_patterns = [
            r'what fields', r'list fields', r'show fields', r'available fields', r'what outputs', r'what inputs'
        ]
        self.explanation_patterns = [
            r'why', r'explain', r'how.*calculated', r'what caused', r'what affects'
        ]
        self.impact_analysis_patterns = [
            r'what.*impact', r'what.*affect', r'what.*influenced', r'what.*depend', r'if.*change',
            r'what.*happen.*if.*change', r'what.*happen.*when.*change', r'which.*impacted',
            r'which.*affected', r'feature importance', r'most important', r'impact.*of', r'importance.*of'
        ]

        # Patterns for field extraction
        self.field_value_pattern = r"(\w+)\s*[=:]\s*['\"]?([\w.-]+)['\"]?"

        # Query type descriptions for semantic classification
        self.query_type_descriptions = {
            'prediction': 'Predict transaction output values, calculate results, estimate outcomes, determine what will happen given input fields',
            'field_mapping': 'List available input and output fields, show field names, display data schema',
            'explanation': 'Explain why a prediction was made, describe how values were calculated, identify what caused a result',
            'impact_analysis': 'Analyze which fields are impacted by changes, determine feature importance, assess what fields affect outputs, identify dependencies between inputs and outputs'
        }

    def _generate_field_path_map(self, template: Dict[str, Any]) -> Dict[str, str]:
        """Recursively generate a map of field names to their full dot-notation path."""
        path_map = {}
        
        def recurse(data: Any, prefix: str = ''):
            if isinstance(data, dict):
                for key, value in data.items():
                    new_key = f"{prefix}.{key}" if prefix else key
                    path_map[key] = new_key
                    # Allow case-insensitive mapping
                    path_map[key.lower()] = new_key
                    if isinstance(value, (dict, list)):
                        recurse(value, new_key)
        
        recurse(template)
        return path_map

    def _set_nested_value(self, nested_dict: Dict[str, Any], path: str, value: Any):
        """Set a value in a nested dictionary using a dot-notation path."""
        keys = path.split('.')
        d = nested_dict
        for key in keys[:-1]:
            d = d.get(key, {})
        d[keys[-1]] = value

    def parse(self, query: str | Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse a query (natural language or structured).
        """
        logger.debug(f"Parsing query: {query}")
        if isinstance(query, dict):
            return self._parse_structured(query)
        return self._parse_natural_language(query)

    def _parse_structured(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Parse structured query dict"""
        parsed = {
            'raw_query': query,
            'query_type': QueryType.PREDICTION,
            'fields': {},
            'target_field': None,
            'payload': None,
            'explain': False
        }

        if 'type' in query:
            try:
                parsed['query_type'] = QueryType(query['type'])
            except ValueError:
                parsed['query_type'] = QueryType.UNKNOWN

        if 'payload' in query:
            parsed['payload'] = query['payload']
            parsed['fields'] = self._extract_fields_from_payload(query['payload'])
        
        elif self.baseline_template:
            import copy
            parsed['payload'] = copy.deepcopy(self.baseline_template)

        if 'fields' in query:
            parsed['fields'].update(query['fields'])
            if parsed['payload']:
                self._populate_template(parsed['payload'], parsed['fields'])

        if 'target' in query:
            parsed['target_field'] = query['target']
        if query.get('explain', False):
            parsed['explain'] = True

        logger.debug(f"Parsed structured query: {parsed['query_type']}")
        return parsed

    def _populate_template(self, template: Dict[str, Any], fields: Dict[str, Any]):
        """Populate the baseline template with extracted field values."""
        for field, value in fields.items():
            # Find the full path for the field
            path = self.field_path_map.get(field) or self.field_path_map.get(field.lower())
            if path:
                logger.debug(f"Mapping field '{field}' to path '{path}' with value '{value}'")
                self._set_nested_value(template, path, value)
            else:
                logger.warning(f"Could not find path for field '{field}'. It will be ignored.")

    def _parse_natural_language(self, query: str) -> Dict[str, Any]:
        """Parse natural language query string"""
        import copy
        query_lower = query.lower()

        parsed = {
            'raw_query': query,
            'query_type': QueryType.UNKNOWN,
            'fields': {},
            'target_field': None,
            'payload': copy.deepcopy(self.baseline_template) if self.baseline_template else None,
            'explain': False
        }

        parsed['query_type'] = self._detect_query_type(query_lower)

        if parsed['query_type'] == QueryType.PREDICTION:
            parsed['fields'] = self._extract_fields_from_text(query)
            parsed['target_field'] = self._extract_target_field(query_lower)
            if parsed['payload'] and parsed['fields']:
                self._populate_template(parsed['payload'], parsed['fields'])

        if parsed['query_type'] == QueryType.FIELD_MAPPING:
            parsed['search_term'] = self._extract_search_term(query_lower)

        if parsed['query_type'] == QueryType.IMPACT_ANALYSIS:
            parsed['source_field'] = self._extract_source_field(query_lower)

        if any(re.search(pattern, query_lower) for pattern in self.explanation_patterns):
            parsed['explain'] = True

        logger.debug(f"Parsed NL query: {parsed['query_type']}, fields={list(parsed['fields'].keys())}, source_field={parsed.get('source_field', None)}")
        
        # Log the final payload for debugging
        import json
        logger.info(f"Final constructed payload: {json.dumps(parsed.get('payload'), indent=2)}")
        
        return parsed

    def _detect_query_type(self, query_lower: str) -> QueryType:
        """
        Detect the type of query using configured classification mode.
        """
        regex_result = self._detect_query_type_regex(query_lower)
        if regex_result != QueryType.UNKNOWN and self.classification_mode != 'semantic':
            return regex_result

        if self.classification_mode in ['semantic', 'hybrid'] and self.llm_manager:
            semantic_result = self._detect_query_type_semantic(query_lower)
            if semantic_result != QueryType.UNKNOWN:
                logger.debug(f"Semantic classification: {semantic_result.value}")
                return semantic_result

        return regex_result

    def _detect_query_type_regex(self, query_lower: str) -> QueryType:
        """Detect query type using regex patterns"""
        if any(re.search(p, query_lower) for p in self.prediction_patterns):
            return QueryType.PREDICTION
        if any(re.search(p, query_lower) for p in self.impact_analysis_patterns):
            return QueryType.IMPACT_ANALYSIS
        if any(re.search(p, query_lower) for p in self.field_mapping_patterns):
            return QueryType.FIELD_MAPPING
        if any(re.search(p, query_lower) for p in self.explanation_patterns):
            return QueryType.EXPLANATION
        return QueryType.UNKNOWN

    def _detect_query_type_semantic(self, query_lower: str) -> QueryType:
        """Detect query type using semantic similarity"""
        if not self.llm_manager or not self.llm_manager.embeddings_available:
            return QueryType.UNKNOWN
        try:
            query_type_str, _ = self.llm_manager.classify_query_semantic(
                query_lower, self.query_type_descriptions
            )
            if query_type_str:
                return QueryType(query_type_str)
        except Exception as e:
            logger.error(f"Error in semantic classification: {e}")
        return QueryType.UNKNOWN

    def _extract_fields_from_text(self, query: str) -> Dict[str, str]:
        """Extract field=value pairs from natural language text"""
        fields = {}
        matches = re.findall(self.field_value_pattern, query)
        for field_name, value in matches:
            fields[field_name.strip()] = value.strip().strip('"').strip("'")
        return fields

    def _extract_target_field(self, query_lower: str) -> Optional[str]:
        """Extract the field being asked about (target field)"""
        patterns = [
            r'what will\s+(\w+)\s+be', r'predict\s+(\w+)', r'calculate\s+(\w+)', r'what.*will.*\s+(\w+)\s+be'
        ]
        for pattern in patterns:
            match = re.search(pattern, query_lower)
            if match:
                return match.group(1)
        return None

    def _extract_search_term(self, query_lower: str) -> Optional[str]:
        """Extract search term from field mapping queries"""
        patterns = [
            r'related to\s+(\w+)', r'about\s+(\w+)', r'containing\s+(\w+)',
            r'with\s+(\w+)', r'for\s+(\w+)', r'fields.*\s+(\w+)\s*\?'
        ]
        for pattern in patterns:
            match = re.search(pattern, query_lower)
            if match:
                return match.group(1)
        return None

    def _extract_source_field(self, query_lower: str) -> Optional[str]:
        """Extract source field from impact analysis queries"""
        patterns = [
            r'change\s+(?:the\s+)?(\w+)', r'changing\s+(?:the\s+)?(\w+)', r'impact\s+of\s+(?:the\s+)?(\w+)',
            r'when\s+(?:the\s+)?(\w+)\s+change', r'if\s+(?:the\s+)?(\w+)\s+is',
            r'(\w+)\s+affect', r'(\w+)\s+impact'
        ]
        for pattern in patterns:
            match = re.search(pattern, query_lower)
            if match:
                return match.group(1)
        return None

    def _extract_fields_from_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Extract flattened fields from nested payload"""
        fields = {}
        def flatten(data: Any, prefix: str = ''):
            if isinstance(data, dict):
                for key, value in data.items():
                    new_key = f"{prefix}.{key}" if prefix else key
                    if isinstance(value, (dict, list)):
                        flatten(value, new_key)
                    else:
                        fields[new_key] = value
            elif isinstance(data, list):
                for idx, item in enumerate(data):
                    new_key = f"{prefix}[{idx}]"
                    if isinstance(item, (dict, list)):
                        flatten(item, new_key)
                    else:
                        fields[new_key] = item
            else:
                fields[prefix] = data
        flatten(payload)
        return fields

    def validate_query(self, parsed_query: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate a parsed query.
        """
        query_type = parsed_query['query_type']
        if query_type == QueryType.UNKNOWN:
            return False, "Could not determine query type. Please rephrase your question."
        if query_type == QueryType.PREDICTION:
            if not parsed_query.get('fields') and not parsed_query.get('payload'):
                return False, "Prediction queries require input fields or a payload."
        return True, None

    def format_query_info(self, parsed_query: Dict[str, Any]) -> str:
        """Format parsed query info for display"""
        lines = [f"Query Type: {parsed_query['query_type'].value}"]
        if parsed_query.get('target_field'):
            lines.append(f"Target Field: {parsed_query['target_field']}")
        if parsed_query.get('fields'):
            lines.append(f"Input Fields: {len(parsed_query['fields'])}")
            for field, value in list(parsed_query['fields'].items())[:5]:
                lines.append(f"  - {field}: {value}")
            if len(parsed_query['fields']) > 5:
                lines.append(f"  ... and {len(parsed_query['fields']) - 5} more")
        if parsed_query.get('explain'):
            lines.append("Explanation: Requested")
        return "\\n".join(lines)

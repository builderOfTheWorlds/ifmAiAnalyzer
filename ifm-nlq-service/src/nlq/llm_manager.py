"""
LLM Manager for IFM Analyzer NLQ.
Manages integration with Ollama and Hugging Face models.
"""
import logging
import requests
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class LLMManager:
    """
    Manages LLM integrations for natural language processing.
    Supports both Ollama (for generation) and Sentence Transformers (for embeddings).
    """

    def __init__(self, config):
        """
        Initialize LLM manager.

        Args:
            config: Configuration object with NLQ settings
        """
        self.config = config
        self.ollama_enabled = False
        self.ollama_available = False
        self.embeddings_available = False
        self.embedding_model = None

        # Get NLQ config
        nlq_config = config.nlq if hasattr(config, 'nlq') else None

        if nlq_config:
            # Ollama settings
            ollama_config = nlq_config.ollama if hasattr(nlq_config, 'ollama') else None
            if ollama_config:
                self.ollama_enabled = getattr(ollama_config, 'enabled', True)
                self.ollama_host = getattr(ollama_config, 'host', 'http://localhost:11434')
                self.ollama_model = getattr(ollama_config, 'model', 'llama3.2:3b')
                self.ollama_timeout = getattr(ollama_config, 'timeout', 30)
                self.ollama_temperature = getattr(ollama_config, 'temperature', 0.7)
                self.ollama_max_tokens = getattr(ollama_config, 'max_tokens', 500)
            else:
                self.ollama_enabled = True
                self.ollama_host = 'http://localhost:11434'
                self.ollama_model = 'llama3.2:3b'
                self.ollama_timeout = 30
                self.ollama_temperature = 0.7
                self.ollama_max_tokens = 500

            # Embedding settings
            embedding_config = nlq_config.embedding if hasattr(nlq_config, 'embedding') else None
            if embedding_config:
                self.embedding_model_name = getattr(embedding_config, 'model', 'sentence-transformers/all-MiniLM-L6-v2')
                self.similarity_threshold = getattr(embedding_config, 'similarity_threshold', 0.7)
            else:
                self.embedding_model_name = 'sentence-transformers/all-MiniLM-L6-v2'
                self.similarity_threshold = 0.7

            # Mode settings
            self.response_mode = getattr(nlq_config, 'response_mode', 'ollama')
            self.classification_mode = getattr(nlq_config, 'classification_mode', 'hybrid')
        else:
            logger.warning("No NLQ config found, using defaults")
            self.ollama_enabled = True
            self.ollama_host = 'http://localhost:11434'
            self.ollama_model = 'llama3.2:3b'
            self.ollama_timeout = 30
            self.ollama_temperature = 0.7
            self.ollama_max_tokens = 500
            self.embedding_model_name = 'sentence-transformers/all-MiniLM-L6-v2'
            self.similarity_threshold = 0.7
            self.response_mode = 'ollama'
            self.classification_mode = 'hybrid'

        # Initialize
        self._check_ollama_availability()
        self._load_embedding_model()

        logger.info(f"LLM Manager initialized - Ollama: {self.ollama_available}, Embeddings: {self.embeddings_available}")

    def _check_ollama_availability(self):
        """Check if Ollama is available"""
        if not self.ollama_enabled:
            logger.info("Ollama is disabled in config")
            return

        try:
            response = requests.get(f"{self.ollama_host}/api/tags", timeout=2)
            if response.status_code == 200:
                self.ollama_available = True
                models = response.json().get('models', [])
                model_names = [m.get('name') for m in models]
                logger.info(f"Ollama available with models: {model_names}")

                # Check if our configured model is available
                if self.ollama_model not in model_names:
                    logger.warning(f"Configured model '{self.ollama_model}' not found in Ollama. Available: {model_names}")
                    logger.warning(f"Run: ollama pull {self.ollama_model}")
            else:
                logger.warning(f"Ollama responded with status {response.status_code}")
        except requests.exceptions.ConnectionError:
            logger.warning(f"Ollama not available at {self.ollama_host}. Start it with: ollama serve")
        except Exception as e:
            logger.warning(f"Error checking Ollama availability: {e}")

    def _load_embedding_model(self):
        """Load sentence transformer model for embeddings"""
        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np

            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.embedding_model = SentenceTransformer(self.embedding_model_name)
            self.embeddings_available = True
            logger.info("Embedding model loaded successfully")

        except ImportError:
            logger.warning("sentence-transformers not installed. Run: pip install sentence-transformers")
        except Exception as e:
            logger.warning(f"Error loading embedding model: {e}")

    def generate_response(self, prompt: str, context: Dict[str, Any] = None) -> str:
        """
        Generate a natural language response using the configured method.

        Args:
            prompt: The prompt to send to the LLM
            context: Additional context (query results, data, etc.)

        Returns:
            Generated response string
        """
        # Try Ollama if enabled and available
        if self.response_mode == 'ollama' and self.ollama_available:
            try:
                return self._generate_with_ollama(prompt, context)
            except Exception as e:
                logger.error(f"Ollama generation failed: {e}")
                logger.info("Falling back to basic response generation")

        # Fallback to basic template
        return self._generate_basic_response(prompt, context)

    def _generate_with_ollama(self, prompt: str, context: Dict[str, Any] = None) -> str:
        """Generate response using Ollama"""
        try:
            # Build the full prompt
            full_prompt = self._build_ollama_prompt(prompt, context)

            # Call Ollama API
            response = requests.post(
                f"{self.ollama_host}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": self.ollama_temperature,
                        "num_predict": self.ollama_max_tokens
                    }
                },
                timeout=self.ollama_timeout
            )

            if response.status_code == 200:
                result = response.json()
                generated_text = result.get('response', '').strip()
                logger.debug(f"Ollama generated {len(generated_text)} characters")
                return generated_text
            else:
                logger.error(f"Ollama API error: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Error calling Ollama: {e}", exc_info=True)
            return None

    def _build_ollama_prompt(self, prompt: str, context: Dict[str, Any] = None) -> str:
        """Build a prompt for Ollama with context"""
        lines = []

        # System context
        lines.append("You are an AI assistant for the IFM Analyzer system, which uses machine learning to predict transaction outputs.")
        lines.append("Provide clear, concise, and helpful responses about the system's predictions and analysis.")
        lines.append("")

        # Add context if provided
        if context:
            if 'query_type' in context:
                lines.append(f"Query Type: {context['query_type']}")

            if 'result' in context and context['result']:
                lines.append("Data:")
                lines.append(str(context['result']))

            lines.append("")

        # Add the actual prompt
        lines.append("Task:")
        lines.append(prompt)
        lines.append("")
        lines.append("Response:")

        return "\n".join(lines)

    def _generate_basic_response(self, prompt: str, context: Dict[str, Any] = None) -> str:
        """Generate a basic template response (fallback)"""
        # This is a simple fallback - just return a basic message
        if context and 'result' in context:
            return f"Query completed. {prompt}"
        return prompt

    def classify_query_semantic(self, query: str, query_type_descriptions: Dict[str, str]) -> Tuple[Optional[str], float]:
        """
        Classify a query using semantic similarity.

        Args:
            query: User query string
            query_type_descriptions: Dict mapping query types to their descriptions

        Returns:
            Tuple of (query_type, confidence_score)
        """
        if not self.embeddings_available:
            logger.warning("Embeddings not available, cannot classify semantically")
            return None, 0.0

        try:
            from sentence_transformers import util

            # Encode query
            query_embedding = self.embedding_model.encode(query, convert_to_tensor=True)

            # Encode query type descriptions
            type_embeddings = self.embedding_model.encode(
                list(query_type_descriptions.values()),
                convert_to_tensor=True
            )

            # Calculate similarities
            similarities = util.cos_sim(query_embedding, type_embeddings)[0]

            # Find best match
            best_idx = similarities.argmax().item()
            best_score = similarities[best_idx].item()

            query_types = list(query_type_descriptions.keys())
            best_type = query_types[best_idx]

            logger.debug(f"Semantic classification: {best_type} (confidence: {best_score:.3f})")

            # Only return if above threshold
            if best_score >= self.similarity_threshold:
                return best_type, best_score
            else:
                return None, best_score

        except Exception as e:
            logger.error(f"Error in semantic classification: {e}", exc_info=True)
            return None, 0.0

    def extract_field_from_query(self, query: str, available_fields: List[str]) -> Optional[str]:
        """
        Extract a field name from a query using semantic similarity.

        Args:
            query: User query
            available_fields: List of available field names

        Returns:
            Best matching field name or None
        """
        if not self.embeddings_available or not available_fields:
            return None

        try:
            from sentence_transformers import util

            # Encode query
            query_embedding = self.embedding_model.encode(query, convert_to_tensor=True)

            # Encode field names
            field_embeddings = self.embedding_model.encode(available_fields, convert_to_tensor=True)

            # Calculate similarities
            similarities = util.cos_sim(query_embedding, field_embeddings)[0]

            # Find best match
            best_idx = similarities.argmax().item()
            best_score = similarities[best_idx].item()

            if best_score >= self.similarity_threshold:
                return available_fields[best_idx]

            return None

        except Exception as e:
            logger.error(f"Error extracting field: {e}")
            return None

    def get_status(self) -> Dict[str, Any]:
        """Get status of LLM integrations"""
        return {
            'ollama': {
                'enabled': self.ollama_enabled,
                'available': self.ollama_available,
                'host': self.ollama_host,
                'model': self.ollama_model
            },
            'embeddings': {
                'available': self.embeddings_available,
                'model': self.embedding_model_name
            },
            'modes': {
                'response': self.response_mode,
                'classification': self.classification_mode
            }
        }

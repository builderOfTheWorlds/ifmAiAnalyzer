"""
Model registry for tracking and managing trained models.
"""
import logging
import json
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class ModelRegistry:
    """
    Manages model versions and metadata.
    Tracks training history, metrics, and model lineage.
    """

    def __init__(self, models_path: Path):
        """
        Initialize model registry.
        
        Args:
            models_path: Directory where models are stored
        """
        self.models_path = Path(models_path)
        self.registry_file = self.models_path / "model_registry.json"
        
        # Load existing registry or create new
        self.registry = self._load_registry()
    
    def _load_registry(self) -> Dict[str, Any]:
        """Load registry from file"""
        if self.registry_file.exists():
            try:
                with open(self.registry_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading registry: {e}")
                return {'models': [], 'latest': None}
        
        return {'models': [], 'latest': None}
    
    def _save_registry(self):
        """Save registry to file"""
        try:
            with open(self.registry_file, 'w') as f:
                json.dump(self.registry, f, indent=2)
            logger.debug("Registry saved")
        except Exception as e:
            logger.error(f"Error saving registry: {e}")
    
    def register_model(
        self,
        model_file: str,
        feature_file: str,
        metrics: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Register a newly trained model.
        
        Args:
            model_file: Path to model file
            feature_file: Path to feature extractor file
            metrics: Training metrics
            metadata: Additional metadata
        
        Returns:
            Model ID
        """
        model_id = f"model_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        model_entry = {
            'model_id': model_id,
            'model_file': model_file,
            'feature_file': feature_file,
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics,
            'metadata': metadata or {}
        }
        
        self.registry['models'].append(model_entry)
        self.registry['latest'] = model_id
        
        self._save_registry()
        
        logger.info(f"Registered model: {model_id}")
        
        return model_id
    
    def get_latest_model(self) -> Optional[Dict[str, Any]]:
        """Get the latest model entry"""
        if not self.registry['latest']:
            return None
        
        for model in self.registry['models']:
            if model['model_id'] == self.registry['latest']:
                return model
        
        return None
    
    def get_model_by_id(self, model_id: str) -> Optional[Dict[str, Any]]:
        """Get model entry by ID"""
        for model in self.registry['models']:
            if model['model_id'] == model_id:
                return model
        
        return None
    
    def list_models(
        self,
        limit: Optional[int] = None,
        sort_by: str = 'timestamp'
    ) -> List[Dict[str, Any]]:
        """
        List all registered models.
        
        Args:
            limit: Maximum number of models to return
            sort_by: Field to sort by ('timestamp', 'metrics.r2_score', etc.)
        
        Returns:
            List of model entries
        """
        models = self.registry['models'].copy()
        
        # Sort
        if sort_by == 'timestamp':
            models.sort(key=lambda x: x['timestamp'], reverse=True)
        elif sort_by.startswith('metrics.'):
            metric_key = sort_by.split('.', 1)[1]
            models.sort(
                key=lambda x: x.get('metrics', {}).get(metric_key, 0),
                reverse=True
            )
        
        # Limit
        if limit:
            models = models[:limit]
        
        return models
    
    def get_model_stats(self) -> Dict[str, Any]:
        """Get statistics about registered models"""
        if not self.registry['models']:
            return {
                'total_models': 0,
                'latest_model': None
            }
        
        models = self.registry['models']
        
        # Get best model by R² score
        best_model = max(
            models,
            key=lambda x: x.get('metrics', {}).get('r2_score', -float('inf')),
            default=None
        )
        
        return {
            'total_models': len(models),
            'latest_model': self.registry['latest'],
            'best_model_id': best_model['model_id'] if best_model else None,
            'best_r2_score': best_model.get('metrics', {}).get('r2_score') if best_model else None
        }
    
    def delete_model(self, model_id: str) -> bool:
        """
        Delete a model from registry.
        Note: This only removes from registry, not the actual files.
        
        Args:
            model_id: Model ID to delete
        
        Returns:
            True if deleted, False if not found
        """
        for i, model in enumerate(self.registry['models']):
            if model['model_id'] == model_id:
                self.registry['models'].pop(i)
                
                # Update latest if necessary
                if self.registry['latest'] == model_id:
                    if self.registry['models']:
                        self.registry['latest'] = self.registry['models'][-1]['model_id']
                    else:
                        self.registry['latest'] = None
                
                self._save_registry()
                logger.info(f"Deleted model from registry: {model_id}")
                return True
        
        logger.warning(f"Model not found in registry: {model_id}")
        return False

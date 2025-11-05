"""
Tests for IFM ML Trainer API
"""
import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.api.app import app

client = TestClient(app)


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "ifm-ml-trainer"
    assert "timestamp" in data


def test_list_models():
    """Test listing models"""
    response = client.get("/models")
    assert response.status_code == 200
    
    data = response.json()
    assert "models" in data
    assert "total" in data
    assert isinstance(data["models"], list)


def test_model_stats():
    """Test model statistics"""
    response = client.get("/models/stats")
    assert response.status_code == 200
    
    data = response.json()
    assert "total_models" in data


def test_training_status():
    """Test training status endpoint"""
    response = client.get("/training/status")
    assert response.status_code == 200
    
    data = response.json()
    assert "training_in_progress" in data
    assert isinstance(data["training_in_progress"], bool)


def test_trigger_training():
    """Test triggering training"""
    response = client.post(
        "/train",
        json={"force": False}
    )
    
    # Should either start training or skip
    assert response.status_code in [200, 409]
    
    data = response.json()
    assert "status" in data
    assert data["status"] in ["started", "skipped"]


def test_predict_without_model():
    """Test prediction without trained model"""
    response = client.post(
        "/predict",
        json={
            "transactions": [
                {
                    "transaction_id": "test_001",
                    "input_payload": {"amount": 100.0},
                    "input_format": "json",
                    "response_status": 200
                }
            ]
        }
    )
    
    # Should fail if no model available
    if response.status_code != 200:
        assert response.status_code == 503


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

"""
IFM Manager Dashboard Backend API
Provides service status, health checks, and basic management via Docker API
"""

from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
import docker
import logging
from datetime import datetime
import os
import json
from pathlib import Path
import requests

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Docker client
try:
    docker_client = docker.from_env()
except Exception as e:
    logger.error(f"Failed to connect to Docker: {e}")
    docker_client = None


# State file for tracking transaction sender runs
STATE_FILE = Path('/tmp/ifm_transaction_sender_state.json')

def get_transaction_sender_state():
    """Get the last run state of the transaction sender"""
    try:
        if STATE_FILE.exists():
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Error reading transaction sender state: {e}")
    return None

def update_transaction_sender_state(status, message, success_count=None, failed_count=None):
    """Update the transaction sender state"""
    try:
        state = {
            'last_run': datetime.utcnow().isoformat(),
            'status': status,
            'message': message,
            'success_count': success_count,
            'failed_count': failed_count
        }
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f)
        return state
    except Exception as e:
        logger.error(f"Error updating transaction sender state: {e}")
        return None

def get_container_status(container):
    """Extract container status information"""
    try:
        health = container.attrs.get('State', {}).get('Health', {})
        health_status = health.get('Status', 'none')
        
        status_info = {
            'name': container.name,
            'id': container.short_id,
            'status': container.status,
            'health': health_status,
            'image': container.image.tags[0] if container.image.tags else 'unknown',
            'created': container.attrs['Created'],
            'ports': container.attrs.get('NetworkSettings', {}).get('Ports', {}),
        }
        
        # Add transaction sender specific info
        if container.name == 'ifm_transaction_sender':
            trx_state = get_transaction_sender_state()
            if trx_state:
                status_info['last_run'] = trx_state
        
        return status_info
    except Exception as e:
        logger.error(f"Error getting container status: {e}")
        return None


@app.route('/', methods=['GET'])
def index():
    """Serve the dashboard web interface"""
    # In Docker, web directory is mounted at /app/web
    web_dir = '/app/web' if os.path.exists('/app/web') else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web')
    return send_from_directory(web_dir, 'index.html')


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()})


@app.route('/api/services', methods=['GET'])
def get_services():
    """Get all container statuses"""
    if not docker_client:
        return jsonify({'error': 'Docker client not available'}), 500
    
    try:
        containers = docker_client.containers.list(all=True)
        services = []
        
        for container in containers:
            # Filter for ifm_ containers
            if container.name.startswith('ifm_'):
                status = get_container_status(container)
                if status:
                    services.append(status)
        
        return jsonify({
            'services': services,
            'timestamp': datetime.utcnow().isoformat(),
            'total': len(services)
        })
    except Exception as e:
        logger.error(f"Error fetching services: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/services/<container_name>/logs', methods=['GET'])
def get_logs(container_name):
    """Get container logs"""
    if not docker_client:
        return jsonify({'error': 'Docker client not available'}), 500
    
    try:
        container = docker_client.containers.get(container_name)
        logs = container.logs(tail=100).decode('utf-8')
        
        return jsonify({
            'name': container_name,
            'logs': logs,
            'timestamp': datetime.utcnow().isoformat()
        })
    except docker.errors.NotFound:
        return jsonify({'error': 'Container not found'}), 404
    except Exception as e:
        logger.error(f"Error fetching logs: {e}")
        return jsonify({'error': str(e)}), 500


# ML Trainer proxy endpoints
ML_TRAINER_URL = os.getenv('ML_TRAINER_URL', 'http://ifm_ml_trainer:5688')
NLQ_SERVICE_URL = os.getenv('NLQ_SERVICE_URL', 'http://ifm_nlq_service:5689')

@app.route('/api/ml/health', methods=['GET'])
def ml_health():
    """Proxy health check to ML Trainer"""
    try:
        response = requests.get(f'{ML_TRAINER_URL}/health', timeout=5)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logger.error(f"ML Trainer health check failed: {e}")
        return jsonify({'error': str(e), 'status': 'unavailable'}), 503

@app.route('/api/ml/status', methods=['GET'])
def ml_status():
    """Proxy training status to ML Trainer"""
    try:
        response = requests.get(f'{ML_TRAINER_URL}/status', timeout=5)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logger.error(f"ML Trainer status check failed: {e}")
        return jsonify({'error': str(e)}), 503

@app.route('/api/ml/metrics', methods=['GET'])
def ml_metrics():
    """Proxy metrics to ML Trainer"""
    try:
        response = requests.get(f'{ML_TRAINER_URL}/metrics', timeout=5)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logger.error(f"ML Trainer metrics failed: {e}")
        return jsonify({'error': str(e)}), 503

@app.route('/api/ml/models/history', methods=['GET'])
def ml_history():
    """Proxy model history to ML Trainer"""
    try:
        response = requests.get(f'{ML_TRAINER_URL}/models/history', timeout=5)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logger.error(f"ML Trainer history failed: {e}")
        return jsonify({'error': str(e)}), 503

@app.route('/api/ml/train', methods=['POST'])
def ml_train():
    """Proxy training request to ML Trainer"""
    try:
        response = requests.post(f'{ML_TRAINER_URL}/train', json=request.get_json() or {}, timeout=10)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logger.error(f"ML Trainer training failed: {e}")
        return jsonify({'error': str(e)}), 503

@app.route('/api/nlq/query', methods=['POST'])
def nlq_query():
    """Proxy NLQ query to NLQ Service"""
    try:
        response = requests.post(f'{NLQ_SERVICE_URL}/query', json=request.get_json(), timeout=10)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logger.error(f"NLQ query failed: {e}")
        return jsonify({'error': str(e)}), 503

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5691, debug=True)

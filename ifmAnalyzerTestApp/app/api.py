"""
Flask API for IFM Analyzer Test Application
Receives transaction JSON and queues for async processing
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import yaml
from pathlib import Path

from app.logger import setup_logger
from app.tasks import process_transaction, health_check
from app.database import db_manager

logger = setup_logger(__name__)

# Load configuration
config_path = Path(__file__).parent.parent / "config" / "config.yaml"
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

app_config = config['app']

# Initialize Flask app
app = Flask(__name__)
CORS(app)

logger.info(f"Flask app initialized: {app_config['name']}")


@app.route('/ifmAnalyzerTestApp/receive/json', methods=['POST'])
def receive_json():
    """
    Main endpoint to receive transaction JSON.
    Validates JSON and queues for async processing.

    Request:
        POST /ifmAnalyzerTestApp/receive/json
        Content-Type: application/json
        Body: Transaction JSON payload

    Response:
        {
            "status": "queued",
            "task_id": "...",
            "message": "Transaction queued for processing"
        }
    """
    logger.info("Received POST request at /ifmAnalyzerTestApp/receive/json")

    try:
        # Validate JSON payload
        if not request.is_json:
            logger.warning("Request does not contain JSON")
            return jsonify({
                'status': 'error',
                'message': 'Content-Type must be application/json'
            }), 400

        transaction_data = request.get_json()
        logger.debug(f"Received transaction data: {transaction_data}")

        # Basic validation
        if not transaction_data:
            logger.warning("Empty JSON payload received")
            return jsonify({
                'status': 'error',
                'message': 'Empty JSON payload'
            }), 400

        if 'generic' not in transaction_data:
            logger.warning("Missing 'generic' key in JSON payload")
            return jsonify({
                'status': 'error',
                'message': "Missing 'generic' key in transaction data"
            }), 400

        logger.debug("JSON validation passed")

        # Queue transaction for async processing
        logger.info("Queueing transaction for async processing")
        task = process_transaction.delay(transaction_data)
        logger.info(f"Transaction queued with task_id: {task.id}")

        response = {
            'status': 'queued',
            'task_id': task.id,
            'message': 'Transaction queued for processing'
        }

        logger.debug(f"Response: {response}")

        return jsonify(response), 202

    except Exception as e:
        logger.error(f"Error receiving transaction: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': f'Error processing request: {str(e)}'
        }), 500


@app.route('/ifmAnalyzerTestApp/task/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """
    Get the status of a queued task.

    Request:
        GET /ifmAnalyzerTestApp/task/<task_id>

    Response:
        {
            "task_id": "...",
            "status": "PENDING|SUCCESS|FAILURE",
            "result": {...}
        }
    """
    logger.debug(f"Checking status for task_id: {task_id}")

    try:
        task = process_transaction.AsyncResult(task_id)

        response = {
            'task_id': task_id,
            'status': task.state,
        }

        if task.state == 'SUCCESS':
            response['result'] = task.result
        elif task.state == 'FAILURE':
            response['error'] = str(task.info)

        logger.debug(f"Task status response: {response}")

        return jsonify(response), 200

    except Exception as e:
        logger.error(f"Error getting task status: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': f'Error getting task status: {str(e)}'
        }), 500


@app.route('/ifmAnalyzerTestApp/health', methods=['GET'])
def health():
    """
    Health check endpoint.

    Request:
        GET /ifmAnalyzerTestApp/health

    Response:
        {
            "status": "healthy",
            "api": "running",
            "database": "connected",
            "celery": "running"
        }
    """
    logger.debug("Health check endpoint called")

    try:
        # Check database
        db_healthy = db_manager.health_check()

        # Check Celery
        celery_result = health_check.delay()
        celery_healthy = celery_result.get(timeout=5)

        response = {
            'status': 'healthy' if (db_healthy and celery_healthy['status'] == 'healthy') else 'unhealthy',
            'api': 'running',
            'database': 'connected' if db_healthy else 'disconnected',
            'celery': celery_healthy.get('celery', 'unknown')
        }

        logger.info(f"Health check response: {response}")

        status_code = 200 if response['status'] == 'healthy' else 503

        return jsonify(response), status_code

    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        return jsonify({
            'status': 'unhealthy',
            'api': 'running',
            'error': str(e)
        }), 503


@app.route('/', methods=['GET'])
def index():
    """
    Root endpoint with API information.
    """
    return jsonify({
        'application': app_config['name'],
        'version': '1.0.0',
        'endpoints': {
            'receive_transaction': 'POST /ifmAnalyzerTestApp/receive/json',
            'task_status': 'GET /ifmAnalyzerTestApp/task/<task_id>',
            'health': 'GET /ifmAnalyzerTestApp/health'
        }
    }), 200


if __name__ == '__main__':
    logger.info(f"Starting Flask application on {app_config['host']}:{app_config['port']}")
    logger.info(f"Debug mode: {app_config['debug']}")

    app.run(
        host=app_config['host'],
        port=app_config['port'],
        debug=app_config['debug']
    )

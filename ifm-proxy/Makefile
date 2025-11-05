# IFM Proxy Service - Makefile
# Common development and deployment commands

.PHONY: help install run test clean docker-build docker-run docker-stop logs

help:  ## Show this help message
	@echo "IFM Proxy Service - Available Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install:  ## Install dependencies
	pip install -r requirements.txt

run:  ## Run the service locally
	python main.py

test:  ## Run tests
	pytest tests/ -v

test-cov:  ## Run tests with coverage
	pytest --cov=src --cov-report=html --cov-report=term tests/

clean:  ## Clean up generated files
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete
	find . -type f -name '*.pyo' -delete
	find . -type d -name '*.egg-info' -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf build dist

docker-build:  ## Build Docker image
	docker build -t ifm-proxy:latest .

docker-run:  ## Run Docker container
	docker run -d \
		--name ifm-proxy \
		-p 5687:5687 \
		-v $$(pwd)/data:/app/data \
		-v $$(pwd)/logs:/app/logs \
		-e DB_PASSWORD=$${DB_PASSWORD} \
		ifm-proxy:latest

docker-stop:  ## Stop and remove Docker container
	docker stop ifm-proxy || true
	docker rm ifm-proxy || true

docker-logs:  ## View Docker container logs
	docker logs -f ifm-proxy

logs:  ## View local logs
	tail -f logs/proxy.log

health:  ## Check service health
	curl -s http://localhost:5687/health | python -m json.tool

stats:  ## Get proxy statistics
	curl -s http://localhost:5687/stats | python -m json.tool

lint:  ## Run code linting
	flake8 src/ tests/ --max-line-length=120

format:  ## Format code with black
	black src/ tests/

dev:  ## Run in development mode with auto-reload
	uvicorn src.api.app:app --reload --host 0.0.0.0 --port 5687

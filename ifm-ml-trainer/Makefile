# Makefile for IFM ML Trainer

.PHONY: help install run test clean docker-build docker-run docker-stop

help:
	@echo "IFM ML Trainer - Available commands:"
	@echo ""
	@echo "  make install       - Install dependencies"
	@echo "  make run           - Run service locally"
	@echo "  make test          - Run tests"
	@echo "  make clean         - Clean build artifacts"
	@echo "  make docker-build  - Build Docker image"
	@echo "  make docker-run    - Run Docker container"
	@echo "  make docker-stop   - Stop Docker container"
	@echo ""

install:
	pip install -r requirements.txt

run:
	python main.py

test:
	pytest tests/ -v

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +

docker-build:
	docker build -t ifm-ml-trainer:latest .

docker-run:
	docker run -d \
		--name ifm-ml-trainer \
		-p 5688:5688 \
		-v $(PWD)/data:/app/data \
		-v $(PWD)/models:/app/models \
		-v $(PWD)/logs:/app/logs \
		ifm-ml-trainer:latest

docker-stop:
	docker stop ifm-ml-trainer
	docker rm ifm-ml-trainer

docker-logs:
	docker logs -f ifm-ml-trainer

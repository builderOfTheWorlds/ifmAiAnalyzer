FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY generate_template.py .
COPY send_transactions.py .
COPY run_with_status.py .

# Create directories for volumes
RUN mkdir -p /app/config /app/data /app/logs

# Set permissions
RUN chmod +x generate_template.py send_transactions.py run_with_status.py

# Default command (overridden by docker-compose)
CMD ["python", "--version"]
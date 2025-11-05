#!/bin/bash
# IFM Analyzer Manager - Dashboard Launcher (Linux/Mac)

echo "Starting IFM Analyzer Dashboard..."
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.7 or higher"
    exit 1
fi

# Get the directory of this script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Run the dashboard
python3 "$SCRIPT_DIR/dashboard.py"

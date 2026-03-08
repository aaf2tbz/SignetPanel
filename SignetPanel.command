#!/bin/bash
# SignetPanel - Launch the Signet LED status display
# Double-click to start!

cd "$(dirname "$0")"

echo "========================================="
echo "  SignetPanel - Starting up..."
echo "========================================="
echo ""

# Check for virtual environment
if [ ! -d ".venv" ]; then
    echo "Run ./setup.command first!"
    read -p ""
    exit 1
fi
source .venv/bin/activate

# Load config
if [ -f config.env ]; then
    set -a; source config.env; set +a
fi

# Run the panel service
python3 main.py "$@"

echo ""
echo "SignetPanel stopped. Close this window."
read -p ""

#!/bin/bash

VENV_DIR="venv"

echo "Setting up Stitch IDE..."

# Create virtual environment
python3 -m venv "$VENV_DIR"
if [ $? -ne 0 ]; then
    echo "Error: Failed to create virtual environment."
    exit 1
fi

# If this project lives inside a Dropbox-synced folder, mark the venv as
# ignored so Dropbox skips it (venv is disposable and can be huge/churny).
# This is a best-effort step: harmless if setfattr or Dropbox aren't present.
if command -v setfattr >/dev/null 2>&1; then
    setfattr -n user.com.dropbox.ignored -v 1 "$VENV_DIR" 2>/dev/null
fi

# Activate venv
source "$VENV_DIR/bin/activate"

# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "Error: Failed to install requirements."
    exit 1
fi

echo ""
echo "Setup complete. Run './run.sh' to start Stitch IDE."

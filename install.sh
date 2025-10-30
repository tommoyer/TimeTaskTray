#!/bin/bash
echo "Installing TimeTaskTray..."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
echo -e "\n✓ Installation complete!"
echo "Run: source venv/bin/activate && timetasktray"

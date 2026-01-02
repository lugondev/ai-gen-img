#!/bin/bash
# Setup script for Qwen Image Generator

echo "=========================================="
echo "  Qwen Image Generator - Setup Script"
echo "=========================================="

# Check Python version
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "Python version: $python_version"

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo ""
echo "Installing requirements..."
pip install -r requirements.txt

# Install diffusers from git
echo ""
echo "Installing diffusers from git (required for Qwen support)..."
pip install git+https://github.com/huggingface/diffusers

# Create directories
echo ""
echo "Creating output directories..."
mkdir -p outputs/t2i
mkdir -p outputs/edit
mkdir -p outputs/examples
mkdir -p outputs/batch
mkdir -p inputs

# Verify installation
echo ""
echo "Verifying installation..."
python src/cli.py check

echo ""
echo "=========================================="
echo "  Setup complete!"
echo "=========================================="
echo ""
echo "To get started:"
echo "  1. Activate the virtual environment:"
echo "     source venv/bin/activate"
echo ""
echo "  2. Run the web interface:"
echo "     python src/webui.py"
echo ""
echo "  3. Or use the CLI:"
echo "     python src/cli.py --help"
echo ""

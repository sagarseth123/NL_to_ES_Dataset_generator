#!/bin/bash
# Setup script for generating large NL to Elasticsearch dataset with Gemini

set -e  # Exit on any error

echo "Setting up environment for large dataset generation..."

# Check if we're in a virtual environment
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    echo "Virtual environment created and activated"
else
    echo "Virtual environment already active: $VIRTUAL_ENV"
fi

# Install requirements
echo "Installing requirements..."
pip install -r requirements.txt

# Check for API key
if [[ -z "$GOOGLE_API_KEY" ]]; then
    echo ""
    echo "⚠️  WARNING: GOOGLE_API_KEY environment variable is not set!"
    echo "Please set your Google API key before running generation:"
    echo "export GOOGLE_API_KEY='your-api-key-here'"
    echo ""
    echo "You can get an API key at: https://makersuite.google.com/app/apikey"
    echo ""
else
    echo "✅ GOOGLE_API_KEY is set"
fi

# Make scripts executable
chmod +x generate_large_dataset.py
chmod +x organize_dataset.py

echo ""
echo "Setup complete! 🎉"
echo ""
echo "To generate 10K samples, run:"
echo "  python3 generate_large_dataset.py --target_samples 10000"
echo ""
echo "To organize the generated dataset, run:"
echo "  python3 organize_dataset.py large_dataset/gemini_dataset_*"
echo ""
echo "Note: Generation will take approximately 5-8 hours for 10K samples with rate limiting."
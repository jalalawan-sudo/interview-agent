#!/bin/bash
set -e

echo ""
echo "  Interview Agent -- Setup"
echo "================================"
echo ""

# Check Python version
python3 -c "import sys; assert sys.version_info >= (3, 10), 'Python 3.10+ required'" \
    || { echo "ERROR: Python 3.10 or higher is required."; exit 1; }

echo "Creating virtual environment..."
python3 -m venv venv

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "  Created .env file."
    echo "  ACTION REQUIRED: Open .env and add your ANTHROPIC_API_KEY"
    echo "  Get one free at: https://console.anthropic.com"
fi

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Add your API key to .env"
echo "  2. Drop your resume into profile/ (PDF, DOCX, or Markdown)"
echo "  3. Run: source venv/bin/activate && python interview_agent.py"
echo ""

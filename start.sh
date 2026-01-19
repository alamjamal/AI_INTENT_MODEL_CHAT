#!/bin/bash
# Production Chatbot Startup Script
# Usage: ./start.sh

set -e

echo "=========================================="
echo "🤖 ByApp AI Chatbot - Production Server"
echo "=========================================="

# Navigate to aichat directory
cd "$(dirname "$0")"

# Activate virtual environment
if [ -d "venv" ]; then
    echo "📦 Activating virtual environment..."
    source venv/bin/activate
else
    echo "❌ venv not found! Run: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Check for required models
if [ ! -f "intent_model.bin" ]; then
    echo "⚠️  Intent model not found. Training..."
    python generate_data.py
    python main.py
fi

# Kill any existing process on port 5001
echo "🔄 Checking port 5001..."
lsof -ti:5001 | xargs kill -9 2>/dev/null || true

# Start production server
echo ""
echo "🚀 Starting Production API on http://localhost:5001"
echo ""
python app_production.py

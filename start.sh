#!/bin/bash
# Startup script for Khajanji Finance Bot

echo "🚀 Starting Khajanji Finance Bot..."

# Check if virtual environment exists
if [ ! -d "khajanji" ]; then
    echo "❌ Virtual environment not found. Please run: python -m venv khajanji"
    exit 1
fi

# Activate virtual environment
source khajanji/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Generate Prisma client
echo "🗄️ Generating Prisma client..."
prisma generate

# Push database schema
echo "🔄 Pushing database schema..."
prisma db push

# Start the FastAPI server
echo "🌟 Starting FastAPI server..."
echo "📱 Your Telegram bot is available at: https://t.me/khajanji_bot"
echo "🌐 API will be available at: http://localhost:8000"
echo "📚 API docs will be available at: http://localhost:8000/docs"

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

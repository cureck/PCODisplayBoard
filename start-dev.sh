#!/bin/bash

echo "🚀 Starting Service Roster Display (Development Mode)..."
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.11+ first."
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 18+ first."
    exit 1
fi

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from template..."
    cp .env.example .env
    echo "📝 .env file created. You can edit it if needed."
fi

# Create data directory
mkdir -p data/photos

echo "📦 Setting up backend..."
cd backend

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing Python dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# Start backend in background
echo "🔧 Starting backend server on port 8000..."
export DATABASE_PATH=../data/roster.db
export PHOTO_CACHE_DIR=../data/photos
export GDRIVE_SERVICE_ACCOUNT_FILE=../service-account.json
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

cd ..

# Setup and start frontend
echo "📦 Setting up frontend..."
cd frontend

# Install npm dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "Installing npm dependencies (this may take a minute)..."
    npm install
fi

# Start frontend in background
echo "🔧 Starting frontend server on port 3000..."
npm run dev &
FRONTEND_PID=$!

cd ..

# Wait a bit for servers to start
echo "⏳ Waiting for servers to start..."
sleep 5

echo ""
echo "✅ Service Roster Display is running in development mode!"
echo ""
echo "📱 Frontend: http://localhost:3000"
echo "📚 Backend API: http://localhost:8000"
echo "📖 API Docs: http://localhost:8000/api/docs"
echo ""
echo "📋 Press Ctrl+C to stop all servers"
echo ""

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping servers..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    # Kill any remaining uvicorn or vite processes
    pkill -f "uvicorn app.main:app" 2>/dev/null
    pkill -f "vite" 2>/dev/null
    echo "✅ Servers stopped"
    exit 0
}

# Trap Ctrl+C and cleanup
trap cleanup INT TERM

# Wait for user to press Ctrl+C
wait

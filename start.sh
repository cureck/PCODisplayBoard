#!/bin/bash

echo "🚀 Starting Service Roster Display..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if docker-compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose is not installed. Please install docker-compose first."
    exit 1
fi

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from template..."
    cp .env.example .env
    echo "📝 Please edit .env with your credentials and run again."
    exit 1
fi

# Create data directory
mkdir -p data/photos

# Start services
echo "🔧 Starting services..."
docker-compose up -d

# Wait for backend to be healthy
echo "⏳ Waiting for services to start..."
sleep 10

# Check health
if docker-compose ps | grep -q "unhealthy"; then
    echo "❌ Services failed health check. Check logs:"
    echo "   docker-compose logs backend"
    exit 1
fi

echo "✅ Service Roster Display is running!"
echo ""
echo "📱 Access the application at: http://localhost:9059"
echo "📚 API documentation at: http://localhost:8000/api/docs"
echo ""
echo "📋 Useful commands:"
echo "   docker-compose logs -f          # View logs"
echo "   docker-compose stop             # Stop services"
echo "   docker-compose down             # Stop and remove"
echo "   docker-compose restart          # Restart services"

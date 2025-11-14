#!/bin/bash

# Enterprise RAG Chatbot Startup Script
# This script starts both backend and frontend in development mode

set -e

echo "╔══════════════════════════════════════════════════════════╗"
echo "║     Enterprise RAG Chatbot - Development Startup        ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "✅ .env file created. Please edit it with your API keys."
    echo ""
    read -p "Press Enter to continue after editing .env file..."
fi

# Check Python version
echo "🔍 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python version: $python_version"

# Check Node version
echo "🔍 Checking Node.js version..."
node_version=$(node --version 2>&1)
echo "   Node.js version: $node_version"
echo ""

# Backend setup
echo "🔧 Setting up backend..."
if [ ! -d "venv" ]; then
    echo "   Creating virtual environment..."
    python3 -m venv venv
fi

echo "   Activating virtual environment..."
source venv/bin/activate

echo "   Installing backend dependencies..."
pip install -q -r backend/requirements.txt

# Create data directories
mkdir -p data/uploads data/podcasts

# Initialize database if it doesn't exist
if [ ! -f "chatbot.db" ]; then
    echo "   Initializing database..."
    python3 -c "from backend.main import Base, engine; Base.metadata.create_all(bind=engine)"

    echo "   Creating default admin user..."
    python3 -c "
from backend.main import SessionLocal, User, get_password_hash
db = SessionLocal()
# Check if admin exists
existing = db.query(User).filter(User.username == 'admin').first()
if not existing:
    admin = User(
        email='admin@example.com',
        username='admin',
        hashed_password=get_password_hash('admin123'),
        full_name='Admin User',
        is_admin=True
    )
    db.add(admin)
    db.commit()
    print('✅ Admin user created: admin / admin123')
else:
    print('ℹ️  Admin user already exists')
db.close()
"
fi

echo "✅ Backend setup complete"
echo ""

# Frontend setup
echo "🔧 Setting up frontend..."
cd frontend

if [ ! -d "node_modules" ]; then
    echo "   Installing frontend dependencies..."
    npm install
fi

echo "✅ Frontend setup complete"
echo ""

# Start services
echo "╔══════════════════════════════════════════════════════════╗"
echo "║                 Starting Services                        ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
echo "🚀 Backend will run on: http://localhost:8000"
echo "🚀 Frontend will run on: http://localhost:3000"
echo ""
echo "📝 Default credentials:"
echo "   Admin: admin / admin123"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping services..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

# Start backend in background
cd ..
echo "Starting backend..."
python3 backend/main.py &
BACKEND_PID=$!

# Wait a moment for backend to start
sleep 3

# Start frontend in background
cd frontend
echo "Starting frontend..."
npm run dev &
FRONTEND_PID=$!

# Wait for both processes
wait

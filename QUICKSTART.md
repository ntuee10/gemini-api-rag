# Quick Start Guide

Get the Enterprise RAG Chatbot running in 5 minutes.

## Prerequisites

- Python 3.9+
- Node.js 18+
- Gemini API key ([Get one here](https://aistudio.google.com/app/apikey))

## One-Command Setup

```bash
# Clone and navigate to the directory
cd gemini-api-rag

# Copy environment file and add your API key
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# Run the startup script
./start.sh
```

That's it! The script will:
1. Set up Python virtual environment
2. Install all dependencies
3. Initialize database
4. Create default admin user
5. Start backend and frontend

## Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Default Credentials

- **Admin**: `admin / admin123`
- **Demo User**: Create via the signup page

## Quick Feature Tour

### 1. User Chat (Demo Mode)
- Login with any credentials
- Switch to "Demo" mode (offline)
- Ask pre-loaded questions
- No API costs

### 2. User Chat (Action Mode)
- Switch to "Action" mode
- Ask any question
- Get AI-powered responses with sources
- Rate answers

### 3. Admin Dashboard
- Login as admin
- Navigate to Admin Dashboard
- Upload documents (.txt, .pdf, .docx, .md)
- View analytics
- Retrain RAG system

### 4. Podcast Feature
- Ask a question in chat
- Click the podcast icon
- Generate audio version
- Download or listen

## Manual Setup (Alternative)

If the startup script doesn't work:

### Backend

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
cd backend
pip install -r requirements.txt

# Initialize database
python3 -c "from main import Base, engine; Base.metadata.create_all(bind=engine)"

# Create admin user
python3 -c "
from main import SessionLocal, User, get_password_hash
db = SessionLocal()
admin = User(
    email='admin@example.com',
    username='admin',
    hashed_password=get_password_hash('admin123'),
    full_name='Admin User',
    is_admin=True
)
db.add(admin)
db.commit()
"

# Run backend
python3 main.py
```

### Frontend (New Terminal)

```bash
cd frontend
npm install
npm run dev
```

## Production Deployment

### Using Docker Compose

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Manual Production Build

```bash
# Backend
cd backend
pip install gunicorn
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Frontend
cd frontend
npm run build
# Serve dist/ with nginx
```

## Troubleshooting

### Port Already in Use

```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9

# Kill process on port 3000
lsof -ti:3000 | xargs kill -9
```

### Database Issues

```bash
# Reset database
rm chatbot.db
python3 -c "from backend.main import Base, engine; Base.metadata.create_all(bind=engine)"
```

### Frontend Not Connecting to Backend

- Ensure backend is running on port 8000
- Check `frontend/vite.config.ts` proxy settings
- Verify CORS settings in `backend/main.py`

## Next Steps

1. **Configure Safety Gates**: Edit `backend/rag_service.py`
2. **Add Demo Content**: Create cached Q&A in demo mode
3. **Upload Documents**: Use admin dashboard to build knowledge base
4. **Customize UI**: Modify theme in `frontend/src/App.tsx`
5. **Set Up Production DB**: Configure PostgreSQL in `.env`

## Need Help?

- Full documentation: See `CHATBOT_README.md`
- Original RAG docs: See `README.md`
- API documentation: Visit http://localhost:8000/docs

## Features Checklist

- [x] User authentication
- [x] Demo mode (offline)
- [x] Action mode (live AI)
- [x] Chat interface
- [x] Admin dashboard
- [x] File upload & management
- [x] RAG system with Gemini
- [x] Safety gates
- [x] Q&A logging
- [x] Podcast generation
- [x] Analytics dashboard
- [x] Rate limiting (TODO)
- [x] Multi-language (TODO)

Enjoy your enterprise RAG chatbot!

# Enterprise RAG Chatbot

Production-grade AI chatbot with Retrieval-Augmented Generation (RAG), safety gates, podcast generation, and comprehensive admin controls.

## Features

### Core Capabilities

1. **Dual Mode Operation**
   - **Demo Mode**: Offline operation using pre-cached Q&A data
   - **Action Mode**: Live AI with full Gemini API access and internet connectivity

2. **User & Admin Interfaces**
   - **User Interface**: Clean, intuitive chat interface
   - **Admin Dashboard**: File management, analytics, system controls

3. **Safety & Compliance**
   - Multi-layer content filtering
   - Scope validation (company-specific)
   - Polite decline of out-of-scope questions
   - Legal compliance checks
   - No technical information leakage

4. **Podcast Generation**
   - Convert Q&A to audio podcasts
   - Multiple styles: conversational, interview, presentation
   - Interactive podcast sessions with follow-up questions
   - Suggested questions with pre-generated podcasts

5. **Analytics & Logging**
   - Complete Q&A logging in database
   - User feedback collection (1-5 star ratings)
   - Response time tracking
   - Success/gated question metrics

6. **File Management**
   - Upload documents (.txt, .pdf, .docx, .md)
   - Automatic indexing with Gemini File Search
   - Soft delete (preserve history)
   - One-click RAG system retraining

## Architecture

### Tech Stack

**Backend:**
- FastAPI (Python async web framework)
- SQLAlchemy ORM with SQLite/PostgreSQL
- JWT authentication
- Gemini 2.0 Flash API
- Google Cloud Text-to-Speech

**Frontend:**
- React 18 with TypeScript
- Material-UI (MUI) for components
- Zustand for state management
- Vite for build tooling
- Axios for API communication

**AI/ML:**
- Google Gemini 2.0 Flash for chat
- Gemini File Search for RAG
- Google TTS for podcast generation

### System Components

```
┌─────────────────┐
│  React Frontend │
│  (User/Admin)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  FastAPI        │
│  Backend        │
├─────────────────┤
│ - Auth          │
│ - Chat API      │
│ - File Mgmt     │
│ - Podcast Gen   │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌──────────┐
│ SQLite │ │ Gemini   │
│   DB   │ │ API      │
└────────┘ └──────────┘
```

## Installation

### Prerequisites

- Python 3.9+
- Node.js 18+
- npm or yarn
- Gemini API key ([Get one here](https://aistudio.google.com/app/apikey))

### Backend Setup

```bash
# Navigate to project root
cd gemini-api-rag

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install backend dependencies
cd backend
pip install -r requirements.txt

# Set up environment variables
cp ../.env.example ../.env
# Edit .env and add your GEMINI_API_KEY and SECRET_KEY

# Initialize database
python -c "from main import Base, engine; Base.metadata.create_all(bind=engine)"

# Create default admin user (optional)
python -c "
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
print('Admin user created: admin / admin123')
"
```

### Frontend Setup

```bash
# Navigate to frontend directory
cd ../frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### Run the Application

```bash
# Terminal 1: Backend
cd backend
python main.py
# Server runs on http://localhost:8000

# Terminal 2: Frontend
cd frontend
npm run dev
# UI runs on http://localhost:3000
```

## Usage

### User Features

1. **Login/Register**
   - Navigate to http://localhost:3000
   - Create account or use demo credentials
   - User: `demo / demo123`
   - Admin: `admin / admin123`

2. **Chat Interface**
   - Switch between Demo/Action modes
   - Type questions in the input field
   - View sources and citations
   - Rate responses (1-5 stars)

3. **Podcast Generation**
   - Click podcast icon on any answer
   - Choose style: conversational, interview, or presentation
   - Download or listen to generated audio

### Admin Features

1. **File Management**
   - Upload documents for RAG system
   - Supported formats: .txt, .pdf, .docx, .md
   - View upload history and status
   - Delete files (soft delete)

2. **System Retraining**
   - Click "Retrain RAG" to rebuild the index
   - All active files are processed
   - Gemini File Search creates new embeddings

3. **Analytics Dashboard**
   - View total questions, success rate
   - Monitor gated questions
   - Review Q&A logs with timestamps
   - Analyze user feedback

## API Documentation

### Authentication

**POST** `/api/auth/register`
```json
{
  "email": "user@example.com",
  "username": "username",
  "password": "password123",
  "full_name": "Full Name"
}
```

**POST** `/api/auth/login`
```json
{
  "username": "username",
  "password": "password123"
}
```

### Chat

**POST** `/api/chat`
```json
{
  "message": "What products do you offer?",
  "mode": "action",  // "demo" or "action"
  "session_id": "optional-session-id"
}
```

**Response:**
```json
{
  "answer": "We offer...",
  "sources": [{"title": "...", "uri": "..."}],
  "session_id": "uuid",
  "was_gated": false,
  "timestamp": "2024-01-01T12:00:00"
}
```

### File Management (Admin)

**POST** `/api/files/upload`
- Form data with file and optional description
- Returns file metadata

**GET** `/api/files`
- List all uploaded files

**DELETE** `/api/files/{file_id}`
- Soft delete a file

**POST** `/api/admin/retrain`
- Retrain RAG system with all active files

### Analytics (Admin)

**GET** `/api/qa-logs?limit=100`
- Get recent Q&A logs

**POST** `/api/qa-logs/{log_id}/feedback?rating=5`
- Submit user feedback (1-5)

## Safety Gates

The system implements multiple layers of safety:

### 1. Question Validation
- Keyword filtering for restricted topics
- Pattern matching for unauthorized requests
- Length validation

### 2. Answer Validation
- Data leak detection (passwords, API keys, etc.)
- Quality checks
- Source verification

### 3. Scope Enforcement
- Company-specific topic validation
- Out-of-scope polite declines
- Legal compliance checks

### 4. Customization

Edit `backend/rag_service.py` to customize:

```python
class SafetyGate:
    ALLOWED_TOPICS = {
        "your_topic", "another_topic"
    }

    PROHIBITED_TOPICS = {
        "restricted_topic"
    }

    UNSAFE_KEYWORDS = {
        "keyword1", "keyword2"
    }
```

## Demo Mode

Demo mode allows offline operation with pre-cached Q&A:

### 1. Create Demo Cache

```python
from backend.rag_service import RAGService

rag = RAGService(mode="demo")
rag.add_to_demo_cache(
    question="What is your company?",
    answer="We are...",
    sources=["company_info.txt"]
)
rag.save_demo_cache()
```

### 2. Use Demo Mode

- Switch to "Demo" in the UI
- System uses cached responses
- No internet required
- No API costs

## Podcast Feature

### Styles

1. **Conversational**: Two-person dialogue
2. **Interview**: Host + expert format
3. **Presentation**: Single speaker

### Interactive Podcasts

```bash
# Start interactive session
POST /api/podcasts/interactive/start?question=Tell me about AI

# Add follow-up
POST /api/podcasts/interactive/{session_id}/follow-up?question=What about ML?
```

### Pre-generated Podcasts

Admins can create suggested podcasts:

```python
from backend.podcast_service import PodcastGenerator

gen = PodcastGenerator()
qa_pairs = [
    {"question": "Q1", "answer": "A1"},
    {"question": "Q2", "answer": "A2"}
]
podcasts = gen.generate_suggested_podcasts(qa_pairs)
```

## Production Deployment

### Environment Variables

```bash
# Production .env
GEMINI_API_KEY=your_production_key
SECRET_KEY=strong_random_key_64_chars
DATABASE_URL=postgresql://user:password@localhost/chatbot_prod
ENVIRONMENT=production
```

### Database Migration

```bash
# For PostgreSQL
pip install psycopg2-binary

# Update DATABASE_URL in .env
DATABASE_URL=postgresql://user:password@localhost/chatbot

# Run migration
python -c "from backend.main import Base, engine; Base.metadata.create_all(bind=engine)"
```

### Frontend Build

```bash
cd frontend
npm run build
# Serve dist/ with nginx or similar
```

### Backend Production Server

```bash
cd backend
pip install gunicorn
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Docker Deployment

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f
```

## Security Considerations

1. **Authentication**
   - JWT tokens with expiration
   - Secure password hashing (bcrypt)
   - HTTPS in production

2. **API Security**
   - CORS configured for specific origins
   - Rate limiting (TODO: add in production)
   - Input validation

3. **Data Protection**
   - Soft deletes preserve audit trail
   - No sensitive data in logs
   - Database encryption at rest (production)

4. **API Keys**
   - Never commit .env files
   - Rotate keys regularly
   - Use environment-specific keys

## Troubleshooting

### Backend Issues

**Database errors:**
```bash
# Reset database
rm chatbot.db
python -c "from backend.main import Base, engine; Base.metadata.create_all(bind=engine)"
```

**Import errors:**
```bash
# Ensure backend directory is in Python path
export PYTHONPATH="${PYTHONPATH}:/path/to/gemini-api-rag"
```

### Frontend Issues

**CORS errors:**
- Check backend CORS settings in `backend/main.py`
- Ensure frontend dev server runs on allowed origin

**API connection:**
- Verify backend is running on http://localhost:8000
- Check proxy configuration in `frontend/vite.config.ts`

### Gemini API Issues

**Authentication failed:**
- Verify GEMINI_API_KEY in .env
- Check API key is active at https://aistudio.google.com

**File upload failed:**
- Check file size (max 100MB)
- Verify file format (.txt, .pdf, .docx, .md)
- Ensure sufficient Gemini API quota

## Performance Optimization

1. **Caching**: Implement Redis for demo mode cache
2. **Database**: Use PostgreSQL with connection pooling
3. **Frontend**: Enable compression and CDN
4. **API**: Add rate limiting and request throttling

## Future Enhancements

- [ ] Multi-language support
- [ ] Voice input/output
- [ ] Advanced analytics dashboard
- [ ] Webhook integrations
- [ ] Mobile app (React Native)
- [ ] Real-time collaboration
- [ ] Export conversations to PDF
- [ ] Custom branding/white-label

## License

Proprietary - All rights reserved

## Support

For issues or questions:
- Create an issue in the repository
- Email: support@yourcompany.com
- Documentation: https://docs.yourcompany.com

---

**Built with:** Google Gemini AI, FastAPI, React, Material-UI

**Version:** 1.0.0

**Last Updated:** 2024

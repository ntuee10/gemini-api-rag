"""
Enterprise-grade RAG Chatbot Backend
FastAPI server with authentication, file management, and RAG integration
"""

from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
import jwt
import os
from dotenv import load_dotenv
import logging
from pathlib import Path
import json

# Load environment variables
load_dotenv()

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./chatbot.db")
UPLOAD_DIR = Path("./data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database setup
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security
security = HTTPBearer()

# FastAPI app
app = FastAPI(
    title="Enterprise RAG Chatbot API",
    description="Production-grade chatbot with RAG, podcast generation, and safety gates",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== Database Models ====================

class User(Base):
    """User model for authentication and authorization"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    sessions = relationship("ChatSession", back_populates="user")
    qa_logs = relationship("QALog", back_populates="user")


class UploadedFile(Base):
    """File metadata for RAG system"""
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String)
    file_size = Column(Integer)
    gemini_file_id = Column(String)  # Gemini API file ID
    upload_date = Column(DateTime, default=datetime.utcnow)
    uploaded_by = Column(Integer, ForeignKey("users.id"))
    is_active = Column(Boolean, default=True)
    description = Column(Text)
    metadata = Column(Text)  # JSON string for additional metadata

    # Relationships
    uploader = relationship("User")


class FileSearchStore(Base):
    """Gemini File Search Store metadata"""
    __tablename__ = "file_search_stores"

    id = Column(Integer, primary_key=True, index=True)
    store_name = Column(String, unique=True, nullable=False)
    gemini_store_id = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    file_count = Column(Integer, default=0)
    description = Column(Text)


class ChatSession(Base):
    """Chat session tracking"""
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    session_id = Column(String, unique=True, nullable=False)
    mode = Column(String, default="action")  # 'demo' or 'action'
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime)
    is_active = Column(Boolean, default=True)

    # Relationships
    user = relationship("User", back_populates="sessions")
    qa_logs = relationship("QALog", back_populates="session")


class QALog(Base):
    """Question and Answer logging for analytics and training"""
    __tablename__ = "qa_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    sources = Column(Text)  # JSON string of source citations
    mode = Column(String)  # 'demo' or 'action'
    was_gated = Column(Boolean, default=False)  # If question was blocked
    gate_reason = Column(String)  # Reason for blocking
    response_time_ms = Column(Integer)
    timestamp = Column(DateTime, default=datetime.utcnow)
    feedback_rating = Column(Integer)  # User rating (1-5)
    metadata = Column(Text)  # JSON for additional context

    # Relationships
    session = relationship("ChatSession", back_populates="qa_logs")
    user = relationship("User", back_populates="qa_logs")


class PodcastQuestion(Base):
    """Pre-generated podcast questions and audio files"""
    __tablename__ = "podcast_questions"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    audio_file_path = Column(String)
    duration_seconds = Column(Integer)
    is_suggested = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    play_count = Column(Integer, default=0)
    metadata = Column(Text)


# Create all tables
Base.metadata.create_all(bind=engine)

# ==================== Pydantic Schemas ====================

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: Optional[str] = None
    is_admin: bool = False


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    full_name: Optional[str]
    is_admin: bool
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None
    mode: str = "action"  # 'demo' or 'action'


class ChatResponse(BaseModel):
    answer: str
    sources: Optional[List[Dict[str, Any]]] = None
    session_id: str
    was_gated: bool = False
    gate_reason: Optional[str] = None
    timestamp: datetime


class FileUploadResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_size: int
    upload_date: datetime
    gemini_file_id: Optional[str]

    class Config:
        from_attributes = True


class QALogResponse(BaseModel):
    id: int
    question: str
    answer: str
    sources: Optional[str]
    mode: str
    was_gated: bool
    timestamp: datetime
    feedback_rating: Optional[int]

    class Config:
        from_attributes = True


class PodcastQuestionResponse(BaseModel):
    id: int
    question: str
    answer: str
    audio_file_path: Optional[str]
    duration_seconds: Optional[int]
    is_suggested: bool
    play_count: int

    class Config:
        from_attributes = True


# ==================== Dependency Injection ====================

def get_db():
    """Database session dependency"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get current authenticated user"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """Verify current user is an admin"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user


# ==================== API Endpoints ====================

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Enterprise RAG Chatbot API",
        "version": "1.0.0"
    }


@app.post("/api/auth/register", response_model=UserResponse)
async def register(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if user exists
    existing_user = db.query(User).filter(
        (User.email == user.email) | (User.username == user.username)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email or username already registered"
        )

    # Create new user
    db_user = User(
        email=user.email,
        username=user.username,
        hashed_password=get_password_hash(user.password),
        full_name=user.full_name,
        is_admin=user.is_admin
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    logger.info(f"New user registered: {user.username}")
    return db_user


@app.post("/api/auth/login", response_model=Token)
async def login(user: UserLogin, db: Session = Depends(get_db)):
    """Login and receive JWT token"""
    db_user = db.query(User).filter(User.username == user.username).first()

    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not db_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": db_user.username}, expires_delta=access_token_expires
    )

    logger.info(f"User logged in: {user.username}")
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": db_user
    }


@app.get("/api/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return current_user


@app.get("/api/files", response_model=List[FileUploadResponse])
async def list_files(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all uploaded files (admin or user's own files)"""
    if current_user.is_admin:
        files = db.query(UploadedFile).filter(UploadedFile.is_active == True).all()
    else:
        files = db.query(UploadedFile).filter(
            UploadedFile.uploaded_by == current_user.id,
            UploadedFile.is_active == True
        ).all()
    return files


@app.post("/api/files/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Upload a file for RAG (Admin only)"""
    # Validate file type
    allowed_extensions = {".txt", ".pdf", ".docx", ".md"}
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type {file_ext} not allowed. Allowed: {allowed_extensions}"
        )

    # Generate unique filename
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    file_path = UPLOAD_DIR / filename

    # Save file
    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        # Create database entry
        db_file = UploadedFile(
            filename=filename,
            original_filename=file.filename,
            file_path=str(file_path),
            file_type=file_ext,
            file_size=len(content),
            uploaded_by=current_user.id,
            description=description
        )
        db.add(db_file)
        db.commit()
        db.refresh(db_file)

        logger.info(f"File uploaded: {filename} by {current_user.username}")
        return db_file

    except Exception as e:
        logger.error(f"File upload failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File upload failed: {str(e)}"
        )


@app.delete("/api/files/{file_id}")
async def delete_file(
    file_id: int,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Delete a file (Admin only)"""
    db_file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")

    # Soft delete
    db_file.is_active = False
    db.commit()

    logger.info(f"File deleted: {db_file.filename} by {current_user.username}")
    return {"status": "success", "message": "File deleted"}


@app.get("/api/qa-logs", response_model=List[QALogResponse])
async def get_qa_logs(
    limit: int = 100,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Get Q&A logs for analytics (Admin only)"""
    logs = db.query(QALog).order_by(QALog.timestamp.desc()).limit(limit).all()
    return logs


@app.get("/api/podcasts/suggested", response_model=List[PodcastQuestionResponse])
async def get_suggested_podcasts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get suggested podcast questions"""
    podcasts = db.query(PodcastQuestion).filter(
        PodcastQuestion.is_suggested == True
    ).all()
    return podcasts


# ==================== Chat & RAG Endpoints ====================

from backend.rag_service import RAGService
from backend.podcast_service import PodcastGenerator, InteractivePodcast
import uuid

# Initialize services (will be created per request with mode)
podcast_generator = PodcastGenerator()
interactive_podcast = InteractivePodcast(podcast_generator)


@app.post("/api/chat", response_model=ChatResponse)
async def chat(
    message: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Chat with the RAG system
    Supports both demo and action modes with safety gates
    """
    import time
    start_time = time.time()

    # Initialize RAG service with specified mode
    rag_service = RAGService(mode=message.mode)

    # Get or create session
    if message.session_id:
        session = db.query(ChatSession).filter(
            ChatSession.session_id == message.session_id
        ).first()
    else:
        # Create new session
        session_id = str(uuid.uuid4())
        session = ChatSession(
            user_id=current_user.id,
            session_id=session_id,
            mode=message.mode
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    # Get conversation history
    previous_messages = db.query(QALog).filter(
        QALog.session_id == session.id
    ).order_by(QALog.timestamp.asc()).all()

    conversation_history = []
    for msg in previous_messages:
        conversation_history.append({"role": "user", "parts": [msg.question]})
        conversation_history.append({"role": "assistant", "parts": [msg.answer]})

    # Get active file search store
    active_store = db.query(FileSearchStore).filter(
        FileSearchStore.is_active == True
    ).first()

    store_id = active_store.gemini_store_id if active_store else None

    # Chat with RAG
    response = rag_service.chat(
        question=message.message,
        store_id=store_id,
        conversation_history=conversation_history
    )

    # Log Q&A
    qa_log = QALog(
        session_id=session.id,
        user_id=current_user.id,
        question=message.message,
        answer=response["answer"],
        sources=json.dumps(response.get("sources", [])),
        mode=message.mode,
        was_gated=response["was_gated"],
        gate_reason=response.get("gate_reason"),
        response_time_ms=response["response_time_ms"]
    )
    db.add(qa_log)
    db.commit()

    logger.info(
        f"Chat request - User: {current_user.username}, "
        f"Mode: {message.mode}, Gated: {response['was_gated']}"
    )

    return ChatResponse(
        answer=response["answer"],
        sources=response.get("sources"),
        session_id=session.session_id,
        was_gated=response["was_gated"],
        gate_reason=response.get("gate_reason"),
        timestamp=response["timestamp"]
    )


@app.post("/api/chat/podcast")
async def generate_chat_podcast(
    message: ChatMessage,
    style: str = "conversational",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate a podcast version of a chat response
    """
    # First get the chat response
    rag_service = RAGService(mode=message.mode)

    active_store = db.query(FileSearchStore).filter(
        FileSearchStore.is_active == True
    ).first()

    store_id = active_store.gemini_store_id if active_store else None

    response = rag_service.chat(
        question=message.message,
        store_id=store_id
    )

    # Generate podcast
    podcast = podcast_generator.generate_podcast(
        question=message.message,
        answer=response["answer"],
        style=style
    )

    if not podcast:
        raise HTTPException(
            status_code=500,
            detail="Failed to generate podcast"
        )

    # Save podcast question to database
    db_podcast = PodcastQuestion(
        question=message.message,
        answer=response["answer"],
        audio_file_path=podcast["audio_file"],
        duration_seconds=podcast["duration_seconds"],
        is_suggested=False,
        metadata=json.dumps(podcast["metadata"])
    )
    db.add(db_podcast)
    db.commit()

    logger.info(f"Podcast generated for user {current_user.username}")

    return {
        "podcast": podcast,
        "chat_response": response
    }


@app.post("/api/podcasts/interactive/start")
async def start_interactive_podcast(
    question: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start an interactive podcast session"""
    # Get answer from RAG
    rag_service = RAGService(mode="action")

    active_store = db.query(FileSearchStore).filter(
        FileSearchStore.is_active == True
    ).first()

    store_id = active_store.gemini_store_id if active_store else None

    response = rag_service.chat(question=question, store_id=store_id)

    # Start interactive session
    session_id = str(uuid.uuid4())
    session_data = interactive_podcast.start_session(
        session_id=session_id,
        initial_question=question,
        initial_answer=response["answer"]
    )

    return session_data


@app.post("/api/podcasts/interactive/{session_id}/follow-up")
async def add_podcast_follow_up(
    session_id: str,
    question: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a follow-up question to interactive podcast"""
    # Get answer from RAG
    rag_service = RAGService(mode="action")

    active_store = db.query(FileSearchStore).filter(
        FileSearchStore.is_active == True
    ).first()

    store_id = active_store.gemini_store_id if active_store else None

    response = rag_service.chat(question=question, store_id=store_id)

    # Add follow-up to podcast
    podcast = interactive_podcast.add_follow_up(
        session_id=session_id,
        question=question,
        answer=response["answer"]
    )

    if not podcast:
        raise HTTPException(status_code=404, detail="Session not found")

    return {"podcast": podcast, "response": response}


@app.post("/api/admin/retrain")
async def retrain_rag_system(
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Retrain the RAG system with all active files (Admin only)"""
    # Get all active files
    files = db.query(UploadedFile).filter(UploadedFile.is_active == True).all()

    if not files:
        raise HTTPException(status_code=400, detail="No active files to train on")

    # Initialize RAG service
    rag_service = RAGService(mode="action")

    # Create new file search store
    store_name = f"chatbot_store_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    try:
        gemini_store_id = rag_service.create_file_search_store(store_name)

        # Deactivate old stores
        db.query(FileSearchStore).update({"is_active": False})

        # Create new store record
        db_store = FileSearchStore(
            store_name=store_name,
            gemini_store_id=gemini_store_id,
            is_active=True,
            file_count=0,
            description=f"Retrained by {current_user.username}"
        )
        db.add(db_store)
        db.commit()

        # Upload files to store
        file_paths = [f.file_path for f in files]
        success = rag_service.retrain_store(gemini_store_id, file_paths)

        if success:
            db_store.file_count = len(files)
            db.commit()

            logger.info(f"RAG system retrained by {current_user.username}: {len(files)} files")

            return {
                "status": "success",
                "message": f"RAG system retrained with {len(files)} files",
                "store_id": gemini_store_id
            }
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to retrain RAG system"
            )

    except Exception as e:
        logger.error(f"Retraining failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Retraining failed: {str(e)}"
        )


@app.post("/api/qa-logs/{log_id}/feedback")
async def submit_feedback(
    log_id: int,
    rating: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit feedback rating for a Q&A (1-5 stars)"""
    if rating < 1 or rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")

    qa_log = db.query(QALog).filter(QALog.id == log_id).first()
    if not qa_log:
        raise HTTPException(status_code=404, detail="Q&A log not found")

    qa_log.feedback_rating = rating
    db.commit()

    return {"status": "success", "message": "Feedback submitted"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

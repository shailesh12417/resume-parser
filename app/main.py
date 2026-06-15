"""
FastAPI application for the Resume Parser.
Provides endpoints for user authentication, uploading resumes, and retrieving parsed data.
"""

import os
import uuid
import shutil
from pathlib import Path
from datetime import datetime, timedelta

import jwt
import bcrypt
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware

from app.models import (
    ResumeData, UploadResponse, ErrorResponse,
    UserAuth, TokenResponse, HistoryResponse, ResumeSummary
)
from app.services.parser import extract_text, ExtractionError
from app.services.llm_service import extract_fields, LLMParseError
from app.utils.logger import logger
from contextlib import asynccontextmanager
from app.database import (
    init_db, save_resume, get_resume as get_resume_from_db,
    create_user, get_user, get_user_resumes, get_user_resumes_details
)

JWT_SECRET = os.getenv("JWT_SECRET", "super-secret-key-change-in-production-12345")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day

security = HTTPBearer()
UPLOAD_DIR = Path(__file__).parent.parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Resume Parser API",
    description="AI-powered resume parser that extracts structured data from PDF and DOCX files using Groq LLM with OAuth2/JWT authentication.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against its bcrypt hash."""
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))


def create_access_token(data: dict) -> str:
    """Generate a JWT access token containing user claims."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """FastAPI dependency to authenticate requests and return the current user."""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token: missing username credentials")
        return username
    except jwt.PyJWTError as e:
        raise HTTPException(status_code=401, detail=f"Invalid or expired session token: {e}")


@app.post(
    "/api/auth/signup",
    response_model=dict,
    responses={400: {"model": ErrorResponse}},
    summary="Register a new user",
    description="Create a new user account with secure password hashing.",
)
async def signup(auth: UserAuth):
    """Sign up a new user."""
    username = auth.username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="Username cannot be empty")
    
    password_hash = hash_password(auth.password)
    success = create_user(username, password_hash)
    if not success:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    logger.info(f"New user registered: {username}")
    return {"status": "success", "message": "User registered successfully"}


@app.post(
    "/api/auth/login",
    response_model=TokenResponse,
    responses={401: {"model": ErrorResponse}},
    summary="User login",
    description="Authenticate username and password to retrieve a JWT access token.",
)
async def login(auth: UserAuth):
    """Log in an existing user."""
    user = get_user(auth.username)
    if not user or not verify_password(auth.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    access_token = create_access_token(data={"sub": user["username"]})
    logger.info(f"User logged in successfully: {user['username']}")
    return TokenResponse(access_token=access_token)


@app.post(
    "/api/upload",
    response_model=UploadResponse,
    responses={401: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Upload and parse a resume",
    description="Accept a PDF or DOCX resume file, extract structured data, and link it to the authenticated user.",
)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: str = Depends(get_current_user)
):
    """Upload and parse a resume for the logged-in user."""
    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()

    if ext not in (".pdf", ".docx"):
        logger.warning(f"Rejected upload from '{current_user}': unsupported file type '{ext}' ({filename})")
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported file type: '{ext}'. Only .pdf and .docx files are accepted.",
        )

    document_id = str(uuid.uuid4())
    safe_filename = f"{document_id}_{filename}"
    file_path = UPLOAD_DIR / safe_filename

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"Saved uploaded file: {file_path}")
    except Exception as e:
        logger.error(f"Failed to save uploaded file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    try:
        text = extract_text(str(file_path))
    except ExtractionError as e:
        logger.error(f"Text extraction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    try:
        resume_data = extract_fields(text)
    except LLMParseError as e:
        logger.error(f"LLM parsing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    save_resume(document_id, current_user, filename, resume_data)
    logger.info(f"Resume parsed successfully. document_id={document_id} user={current_user}")

    return UploadResponse(document_id=document_id, data=resume_data)


@app.get(
    "/api/resume/{document_id}",
    response_model=ResumeData,
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Retrieve parsed resume data",
    description="Retrieve previously extracted resume data by its ID. Users can only fetch their own resumes.",
)
async def get_resume(
    document_id: str,
    current_user: str = Depends(get_current_user)
):
    """Retrieve a previously parsed resume by document ID."""
    resume_data = get_resume_from_db(document_id, current_user)
    if not resume_data:
        logger.warning(f"Resume not found or access denied: document_id={document_id} user={current_user}")
        raise HTTPException(
            status_code=404,
            detail=f"Resume with document_id '{document_id}' not found or you do not have permission to view it.",
        )

    logger.info(f"Retrieved resume: document_id={document_id} user={current_user}")
    return resume_data


@app.get(
    "/api/resumes",
    response_model=HistoryResponse,
    responses={401: {"model": ErrorResponse}},
    summary="List user resumes",
    description="Retrieve all previously parsed resumes for the authenticated user.",
)
async def get_resumes(current_user: str = Depends(get_current_user)):
    """Retrieve all parsed resumes for the logged-in user."""
    resumes = get_user_resumes(current_user)
    summaries = [
        ResumeSummary(
            document_id=r["document_id"],
            filename=r["filename"],
            created_at=r["created_at"]
        )
        for r in resumes
    ]
    return HistoryResponse(resumes=summaries)


@app.get(
    "/api/resumes/details",
    responses={401: {"model": ErrorResponse}},
    summary="Get details of all user resumes",
    description="Retrieve all previously parsed resumes including full data for the authenticated user.",
)
async def get_resumes_details(current_user: str = Depends(get_current_user)):
    """Retrieve full details of all parsed resumes for the logged-in user."""
    resumes = get_user_resumes_details(current_user)
    return {"resumes": resumes}


@app.get("/", summary="Health check")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "Resume Parser API with Authentication is running."}

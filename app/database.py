import sqlite3
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

from app.models import ResumeData
from app.utils.logger import logger

DB_PATH = Path(__file__).parent.parent / "data" / "resumes.db"

def init_db():
    """Initialize the SQLite database and create users/resumes tables."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            
            # Create users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    password_hash TEXT NOT NULL
                )
            ''')
            
            # Create resumes table linked to user
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS resumes (
                    document_id TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (username) REFERENCES users (username)
                )
            ''')
            conn.commit()
        logger.info(f"SQLite database initialized at {DB_PATH}")
    except Exception as e:
        logger.error(f"Failed to initialize SQLite database: {e}")
        raise

def create_user(username: str, password_hash: str) -> bool:
    """Create a new user. Returns True if successful, False if username exists."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                (username, password_hash)
            )
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        logger.warning(f"Failed to create user: username '{username}' already exists.")
        return False
    except Exception as e:
        logger.error(f"Failed to create user {username}: {e}")
        raise

def get_user(username: str) -> Optional[Dict[str, str]]:
    """Retrieve user credentials."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT username, password_hash FROM users WHERE username = ?',
                (username,)
            )
            row = cursor.fetchone()
            if row:
                return {"username": row[0], "password_hash": row[1]}
            return None
    except Exception as e:
        logger.error(f"Failed to retrieve user {username}: {e}")
        raise

def save_resume(document_id: str, username: str, filename: str, resume_data: ResumeData):
    """Save parsed resume data and associate it with a specific user."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            json_data = resume_data.model_dump_json()
            cursor.execute(
                'INSERT OR REPLACE INTO resumes (document_id, username, filename, data) VALUES (?, ?, ?, ?)',
                (document_id, username, filename, json_data)
            )
            conn.commit()
            logger.info(f"Saved resume {document_id} for user {username}")
    except Exception as e:
        logger.error(f"Failed to save resume {document_id} for user {username}: {e}")
        raise

def get_resume(document_id: str, username: str) -> Optional[ResumeData]:
    """Retrieve parsed resume data, verifying the user owns the document."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT data FROM resumes WHERE document_id = ? AND username = ?',
                (document_id, username)
            )
            row = cursor.fetchone()
            if row:
                return ResumeData.model_validate_json(row[0])
            return None
    except Exception as e:
        logger.error(f"Failed to retrieve resume {document_id} for user {username}: {e}")
        raise

def get_user_resumes(username: str) -> List[Dict[str, Any]]:
    """Get list of resumes parsed by a specific user sorted by creation time."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT document_id, filename, created_at FROM resumes WHERE username = ? ORDER BY created_at DESC',
                (username,)
            )
            rows = cursor.fetchall()
            return [
                {"document_id": r[0], "filename": r[1], "created_at": r[2]}
                for r in rows
            ]
    except Exception as e:
        logger.error(f"Failed to retrieve resume history for user {username}: {e}")
        raise

def get_user_resumes_details(username: str) -> List[Dict[str, Any]]:
    """Retrieve details of all resumes parsed by a user, including full JSON data."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT document_id, filename, data, created_at FROM resumes WHERE username = ? ORDER BY created_at DESC',
                (username,)
            )
            rows = cursor.fetchall()
            return [
                {
                    "document_id": r[0],
                    "filename": r[1],
                    "data": json.loads(r[2]),
                    "created_at": r[3]
                }
                for r in rows
            ]
    except Exception as e:
        logger.error(f"Failed to retrieve full resume details for user {username}: {e}")
        raise

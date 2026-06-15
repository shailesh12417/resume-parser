# 📄 AI-Powered Resume Parser

An enterprise-ready, AI-powered resume parser built with **FastAPI**, **LangChain**, **Groq API**, **Streamlit**, and **SQLite**. Upload multiple PDF or DOCX resumes simultaneously, extract structured data using LLMs, maintain isolated user sessions via JWT authentication, and export consolidated candidates data to CSV.

---

## Architecture

```
User uploads PDF/DOCX
        │
        ▼
┌─────────────────┐       POST /api/upload       ┌──────────────────────┐
│  Streamlit UI   │ ──────────────────────────▶   │   FastAPI Backend    │
│  (streamlit_app)│ ◀──────────────────────────   │   (app/main.py)      │
└─────────────────┘       JSON Response           └──────┬───────────────┘
                                                         │
                                            ┌────────────┼────────────┐
                                            ▼                         ▼
                                    ┌──────────────┐         ┌──────────────┐
                                    │  parser.py   │         │ llm_service  │
                                    │  (pymupdf /  │         │ (ChatGroq)   │
                                    │  python-docx)│         │              │
                                    └──────────────┘         └──────────────┘
```

---

## Key Features

* **Secure Authentication**: Built-in User Registration (Sign Up) and Login (Sign In) pages with passwords hashed via `bcrypt` and session states managed via JSON Web Tokens (JWT).
* **Multi-User Data Separation**: Uses local SQLite database persistence (`data/resumes.db`) to map resumes to their respective owners, ensuring that users can only view their own extraction history.
* **Bulk Uploading**: Streamlit drag-and-drop file uploader accepts multiple PDF/DOCX resumes simultaneously, displaying a progress tracking bar during parsing.
* **Clickable Candidate Info**: Extracts LinkedIn and GitHub profile links from resumes, displaying them as clickable hyperlink redirects in the dashboard.
* **Combined CSV Exports**:
  - **Single Download**: Download a CSV containing parsed profile parameters for a specific candidate.
  - **Bulk Consolidated Download**: Sidebar option compiling details of all parsed history entries for the logged-in user into a single unified spreadsheet file.
* **Sanitized AI Normalization**: Prompt engineering configurations optimized for `openai/gpt-oss-120b` (Groq API) with custom markdown sanitizers to avoid syntax parsing errors.

---

## Prerequisites

- **Python 3.11+**
- **Groq API Key** — get one at [console.groq.com](https://console.groq.com)

---

## 🔧 Setup

### 1. Enter the project directory
```bash
cd resume-parser
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install requirements
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```

Edit your `.env` file and set the keys:
```env
GROQ_API_KEY=gsk_your_actual_key_here
GROQ_MODEL=openai/gpt-oss-120b
JWT_SECRET=your_jwt_signing_secret_key
```

---

## Running the Application

### 1. Start the FastAPI backend
```bash
uvicorn app.main:app --reload
```
* The API will run at `http://localhost:8000`.
* Interactive API docs (Swagger): `http://localhost:8000/docs`

### 2. Start the Streamlit frontend
In a separate terminal (with virtual environment active):
```bash
streamlit run ui/streamlit_app.py
```
* The UI dashboard opens at `http://localhost:8501`.

---

## API Endpoints

### `POST /api/auth/signup`
Creates a new user profile with hashed credentials.
* **Request**: `UserAuth` schema (username, password).
* **Response (200)**: `{"status": "success", "message": "User registered successfully"}`

### `POST /api/auth/login`
Validates passwords and issues access tokens.
* **Request**: `UserAuth` schema (username, password).
* **Response (200)**: `{"access_token": "...", "token_type": "bearer"}`

### `POST /api/upload` (Protected)
Uploads, parses, and saves a resume mapped to the current authenticated user.
* **Headers**: `Authorization: Bearer <JWT_TOKEN>`
* **Request**: `multipart/form-data` containing a `file` field.
* **Response (200)**: `UploadResponse` containing parsed details.

### `GET /api/resume/{document_id}` (Protected)
Fetches parsed resume details for the specified `document_id`.
* **Headers**: `Authorization: Bearer <JWT_TOKEN>`
* **Response (200)**: `ResumeData` payload.

### `GET /api/resumes` (Protected)
Lists index summaries of all resumes parsed by the authenticated user.
* **Headers**: `Authorization: Bearer <JWT_TOKEN>`
* **Response (200)**: `HistoryResponse` payload list.

### `GET /api/resumes/details` (Protected)
Lists full parsed records (including complete nested JSON data) for all resumes parsed by the authenticated user.
* **Headers**: `Authorization: Bearer <JWT_TOKEN>`
* **Response (200)**: `{"resumes": [...]}` list.

---

## Project Structure

```
resume-parser/
├── README.md               # User guide and deployment commands
├── requirements.txt        # Python dependency packages
├── .env.example            # Configuration values guide
├── app/
│   ├── __init__.py
│   ├── main.py             # FastAPI App router, dependency injections, and routes
│   ├── database.py         # SQLite connection initializations and CRUD queries
│   ├── models.py           # Pydantic schemas validating payloads
│   ├── services/
│   │   ├── __init__.py
│   │   ├── parser.py       # PDF/DOCX parsing configurations
│   │   └── llm_service.py  # Groq Prompt mappings and parser handlers
│   └── utils/
│       ├── __init__.py
│       └── logger.py       # Loguru settings
├── ui/
│   └── streamlit_app.py    # Streamlit dashboard script
├── data/
│   ├── resumes.db          # Auto-initialized local SQLite database file
│   └── uploads/            # Temporary storage folders for files
└── logs/
    └── app.log             # System log outputs
```

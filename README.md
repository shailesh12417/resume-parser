# Resume Parser

An AI-powered resume parser built with **FastAPI**, **LangChain**, **Groq API**, and **Streamlit**. Upload a PDF or DOCX resume and get structured, machine-readable data extracted by an LLM.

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

## Prerequisites

- **Python 3.11+**
- **Groq API Key** — get one at [console.groq.com](https://console.groq.com)

## Setup

### 1. Clone and enter the project

```bash
cd resume-parser
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your Groq API key:

```
GROQ_API_KEY=gsk_your_actual_key_here
GROQ_MODEL=llama3-8b-8192
```

**Available Groq models:**
| Model | Context Window | Notes |
|---|---|---|
| `llama3-8b-8192` | 8,192 tokens | Fast, good quality (default) |
| `llama-3.1-70b-versatile` | 131,072 tokens | Higher quality, slower |
| `mixtral-8x7b-32768` | 32,768 tokens | Great for long resumes |

## Running the Application

### Start the FastAPI backend

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.
Interactive API docs (Swagger): `http://localhost:8000/docs`

### Start the Streamlit frontend

In a separate terminal:

```bash
streamlit run ui/streamlit_app.py
```

The UI will open at `http://localhost:8501`.

## API Endpoints

### `POST /api/upload`

Upload a resume file for parsing.

**Request:** `multipart/form-data` with a `file` field (PDF or DOCX).

**Response (200):**
```json
{
  "document_id": "a1b2c3d4-e5f6-...",
  "data": {
    "contact": {
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "+1-234-567-8900",
      "location": "San Francisco, CA"
    },
    "summary": "Experienced software engineer with 5+ years...",
    "work_experience": [
      {
        "company": "Tech Corp",
        "role": "Senior Developer",
        "duration": "Jan 2020 - Present",
        "responsibilities": [
          "Led a team of 5 engineers",
          "Built microservices architecture"
        ]
      }
    ],
    "education": [
      {
        "degree": "B.S. Computer Science",
        "institution": "MIT",
        "year": "2018"
      }
    ],
    "skills": ["Python", "FastAPI", "Docker", "AWS"],
    "certifications": ["AWS Solutions Architect"]
  }
}
```

### `GET /api/resume/{document_id}`

Retrieve previously parsed resume data.

**Response (200):** `ResumeData` JSON object.
**Response (404):** `{"detail": "Resume with document_id '...' not found."}`

## 📁 Project Structure

```
resume-parser/
├── README.md
├── requirements.txt
├── .env.example
├── app/
│   ├── __init__.py
│   ├── main.py             # FastAPI app + endpoints
│   ├── models.py           # Pydantic models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── parser.py       # PDF/DOCX text extraction
│   │   └── llm_service.py  # LangChain + Groq integration
│   └── utils/
│       ├── __init__.py
│       └── logger.py       # Loguru configuration
├── ui/
│   └── streamlit_app.py    # Streamlit frontend
├── data/
│   └── uploads/            # Uploaded files stored here
└── logs/                   # Application logs
```

## 📝 License

This project is for educational purposes.

# 🎯 Resume Screening Tool — Python + React + Gemini RAG

An AI-powered Resume Screening Tool built with **Python (FastAPI)** backend and **React 18** frontend, using **Google Gemini** for both embeddings and LLM chat, with a full **RAG (Retrieval-Augmented Generation)** implementation.

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                  React 18 Frontend                      │
│   FileUpload → MatchAnalysis → RAG Chat Interface       │
└─────────────────────┬───────────────────────────────────┘
                      │ REST API (HTTP/JSON)
┌─────────────────────▼───────────────────────────────────┐
│              Python FastAPI Backend                     │
│                                                         │
│  POST /api/upload  ──► process_documents()              │
│  GET  /api/session/{id} ──► poll status                 │
│  POST /api/chat    ──► RAG Pipeline                     │
│                                                         │
│  ┌───────────────────────────────────────────────────┐  │
│  │                  RAG Pipeline                     │  │
│  │                                                   │  │
│  │  INDEXING (on upload):                            │  │
│  │  1. extract_text()  ──► pdfplumber / txt reader   │  │
│  │  2. chunk_text()    ──► 600-token overlapping     │  │
│  │  3. generate_embedding() ──► Gemini               │  │
│  │     models/gemini-embedding-001                   │  │
│  │  4. vector_store.upsert() ──► in-memory store     │  │
│  │                                                   │  │
│  │  QUERYING (on chat):                              │  │
│  │  5. generate_query_embedding(question)            │  │
│  │  6. vector_store.query() ← cosine similarity      │  │
│  │  7. retrieve top-5 relevant chunks                │  │
│  │  8. generate_rag_answer() ──► Gemini              │  │
│  │     models/gemini-flash-latest                    │  │
│  └───────────────────────────────────────────────────┘  │
│                                                         │
│  ┌───────────────────────────────────────────────────┐  │
│  │          In-Memory Vector Store                   │  │
│  │   session_id → VectorEntry[]                      │  │
│  │   cosine similarity search (numpy)                │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## 🔄 RAG Flow (Step-by-Step)

```
User Question: "Does this candidate have Python experience?"
        │
        ▼ Step 1: generate_query_embedding(question)
        │         → Gemini gemini-embedding-001
        │         → [0.21, -0.45, 0.87, ...] (768-dim vector)
        │
        ▼ Step 2: vector_store.query(session_id, embedding, top_k=5)
        │         → cosine similarity against all resume chunks
        │
        ▼ Step 3: Retrieved top chunks:
        │         [Chunk 2]: "Languages: Python, JavaScript, SQL..."
        │         [Chunk 5]: "Built Python ETL pipelines with Celery..."
        │         [Chunk 7]: "Deployed FastAPI services on AWS..."
        │
        ▼ Step 4: generate_rag_answer(question, chunks, history)
                  → Gemini gemini-flash-latest with retrieved context
                  → "Yes, the candidate has strong Python experience,
                     including FastAPI, Django, and data pipelines..."
```

> ⚡ **CRITICAL**: This implements actual RAG — not just sending the full resume to the LLM. Only the most relevant chunks are retrieved and passed as context.

---

## ✨ Features

- **PDF & TXT Upload** — Upload resume and job description in PDF or TXT format
- **Resume Parsing** — Extracts name, email, skills, experience, education using Gemini
- **Match Scoring** — AI-generated match percentage (0–100%) with color-coded ring
- **Insights Display** — Strengths ✅, Gaps ❌, Matched Skills 🎯, Missing Skills ⚠️
- **RAG Chat** — Ask natural language questions; answers grounded in actual resume chunks
- **Context-Aware** — Chat remembers conversation history for follow-up questions
- **Session-based** — Multiple sessions supported simultaneously

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.9+, FastAPI, Uvicorn |
| Frontend | React 18, TypeScript |
| LLM | Google Gemini (gemini-flash-latest) |
| Embeddings | Google Gemini (gemini-embedding-001) |
| Vector Store | In-memory with NumPy cosine similarity |
| PDF Parsing | pdfplumber |
| File Upload | python-multipart |

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.9+
- Node.js 18+
- Free Gemini API key → https://aistudio.google.com/apikey

---

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/resume-screening-tool.git
cd resume-screening-tool
```

---

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Create environment file
copy .env.example .env       # Windows
cp .env.example .env         # Mac/Linux
```

Open `.env` and add your Gemini API key:
```
GEMINI_API_KEY=AIzaSy...your_key_here
```

---

### 3. Frontend Setup

```bash
cd frontend
npm install --legacy-peer-deps
```

---

### 4. Run the Application

**Terminal 1 — Start Backend:**
```bash
cd backend
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
python main.py
# API running on http://localhost:8000
```

**Terminal 2 — Start Frontend:**
```bash
cd frontend
npm start
# App running on http://localhost:3000
```

Open http://localhost:3000 in your browser.

---

## 📡 API Reference

### POST /api/upload
Upload resume and job description files for analysis.

**Request:** multipart/form-data
- `resume` — PDF or TXT resume file
- `jobDescription` — PDF or TXT job description file

**Response:**
```json
{
  "session_id": "uuid-string",
  "status": "processing"
}
```

---

### GET /api/session/{session_id}
Poll for analysis results (call every 2-3 seconds until status is ready).

**Response (ready):**
```json
{
  "session_id": "...",
  "status": "ready",
  "parsed_resume": {
    "name": "Priya Sharma",
    "email": "priya@email.com",
    "skills": ["Python", "React", "AWS"],
    "experience": [],
    "education": []
  },
  "match_analysis": {
    "score": 87,
    "strengths": ["7 years experience", "AWS certified"],
    "gaps": ["No GraphQL experience"],
    "overall_assessment": "Strong candidate...",
    "matched_skills": ["Python", "React", "Docker"],
    "missing_skills": ["GraphQL"]
  }
}
```

---

### POST /api/chat
Ask a RAG-powered question about the candidate.

**Request:**
```json
{
  "session_id": "uuid-string",
  "message": "Does this candidate have AWS experience?"
}
```

**Response:**
```json
{
  "answer": "Yes, the candidate holds an AWS Solutions Architect certification...",
  "retrieved_chunks": 5
}
```

---

### GET /api/chat/{session_id}/history
Retrieve full conversation history.

**Response:**
```json
{
  "history": [
    { "role": "user", "content": "Does she know Kubernetes?" },
    { "role": "assistant", "content": "Yes, she holds a CKA certification..." }
  ]
}
```

---

### GET /api/health
Health check.

```json
{ "status": "ok", "message": "Resume Screening API is running" }
```

---

## 🗂️ Sample Files

All sample files are in the `/sample-files` directory:

### Resumes (3)
| File | Candidate | Profile |
|---|---|---|
| `resume_priya_sharma.txt` | Priya Sharma | Senior Full-Stack Engineer, 7 years |
| `resume_alex_rodriguez.txt` | Alex Rodriguez | Data Scientist, 4 years |
| `resume_jordan_patel.txt` | Jordan Patel | Fresh CS Graduate |

### Job Descriptions (3)
| File | Role | Level |
|---|---|---|
| `job_description_senior_fullstack.txt` | Senior Full-Stack Engineer | Senior |
| `job_description_data_scientist.txt` | Senior Data Scientist | Senior |
| `job_description_junior_engineer.txt` | Junior Software Engineer | Junior |

### Recommended Test Combinations
| Resume | Job Description | Expected Score |
|---|---|---|
| Priya Sharma | Senior Fullstack JD | ~85-90% (high match) |
| Alex Rodriguez | Data Scientist JD | ~88-92% (high match) |
| Jordan Patel | Junior Engineer JD | ~70-75% (good match) |
| Jordan Patel | Senior Fullstack JD | ~30-40% (shows gaps) |

---

## 📁 Project Structure

```
resume-screening-tool/
├── backend/
│   ├── main.py              # FastAPI app, routes, background processing
│   ├── rag_service.py       # Core RAG logic (embed, retrieve, generate)
│   ├── resume_service.py    # PDF/TXT parsing and Gemini match analysis
│   ├── vector_store.py      # In-memory vector DB with cosine similarity
│   ├── session_store.py     # Session state management
│   ├── requirements.txt     # Python dependencies
│   └── .env.example         # Environment variable template
├── frontend/
│   ├── src/
│   │   ├── App.tsx          # Main app and all UI components
│   │   ├── App.css          # Styles (dark theme)
│   │   ├── index.tsx        # React entry point
│   │   ├── index.css        # Global styles
│   │   └── utils/
│   │       └── api.ts       # Axios API client
│   ├── public/
│   │   └── index.html
│   ├── package.json
│   └── tsconfig.json
├── sample-files/
│   ├── resume_priya_sharma.txt
│   ├── resume_alex_rodriguez.txt
│   ├── resume_jordan_patel.txt
│   ├── job_description_senior_fullstack.txt
│   ├── job_description_data_scientist.txt
│   └── job_description_junior_engineer.txt
└── README.md
```

---

## 🔑 Key Technical Decisions

| Decision | Choice | Reason |
|---|---|---|
| Vector Store | In-memory (NumPy) | No extra setup needed; swap for Pinecone in production |
| Chunk Size | 600 tokens, 100 overlap | Balances context and retrieval precision |
| Embedding Model | gemini-embedding-001 | Free, available on all Gemini API keys |
| Chat Model | gemini-flash-latest | Fast, free, high quality responses |
| Async Processing | FastAPI BackgroundTasks | Upload returns instantly; frontend polls |
| Section Detection | Keyword heuristics | Tags chunks by resume section for better retrieval |

---

## ⚠️ Notes

- Sessions are stored **in-memory** and clear when the backend restarts
- For production, replace in-memory store with **Pinecone** or **Qdrant**
- Free Gemini API: **1,500 requests/day** — sufficient for demos
- Never commit your `.env` file (already in `.gitignore`)

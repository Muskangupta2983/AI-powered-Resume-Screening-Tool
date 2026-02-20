import os
import uuid
import shutil
import asyncio
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from session_store import session_store
from resume_service import extract_text_from_file, parse_resume, analyze_match
from rag_service import process_and_store_document, retrieve_relevant_chunks, generate_rag_answer

app = FastAPI(title="Resume Screening API", version="1.0.0")

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


# ─── Models ────────────────────────────────────────────────
class ChatRequest(BaseModel):
    session_id: str
    message: str


# ─── Background processing ─────────────────────────────────
async def process_documents(session_id: str, resume_path: str, jd_path: str,
                             resume_filename: str, jd_filename: str):
    try:
        session_store.update(session_id, status="processing")

        # Extract text
        resume_text = extract_text_from_file(resume_path, resume_filename)
        jd_text = extract_text_from_file(jd_path, jd_filename)

        if not resume_text.strip() or not jd_text.strip():
            session_store.update(session_id, status="error",
                                 error="Could not extract text from uploaded files.")
            return

        session_store.update(session_id, resume_text=resume_text, jd_text=jd_text)

        # RAG: Process and embed documents into vector store
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, process_and_store_document, session_id, resume_text, "resume")
        await loop.run_in_executor(None, process_and_store_document, session_id, jd_text, "job_description")

        # Parse resume structure
        parsed_resume = await loop.run_in_executor(None, parse_resume, resume_text)

        # Match analysis
        match_analysis = await loop.run_in_executor(
            None, analyze_match, resume_text, jd_text, parsed_resume
        )

        session_store.update(
            session_id,
            parsed_resume=parsed_resume,
            match_analysis=match_analysis,
            status="ready",
        )
        print(f"✅ Session {session_id} ready. Score: {match_analysis['score']}%")

    except Exception as e:
        print(f"❌ Processing error: {e}")
        session_store.update(session_id, status="error", error=str(e))
    finally:
        # Clean up uploaded files
        for path in [resume_path, jd_path]:
            try:
                os.remove(path)
            except Exception:
                pass


# ─── Routes ────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "message": "Resume Screening API is running"}


@app.post("/api/upload")
async def upload_files(
    background_tasks: BackgroundTasks,
    resume: UploadFile = File(...),
    jobDescription: UploadFile = File(...),
):
    # Validate file types
    allowed = {".pdf", ".txt"}
    for f in [resume, jobDescription]:
        ext = Path(f.filename or "").suffix.lower()
        if ext not in allowed:
            raise HTTPException(400, f"File '{f.filename}' must be PDF or TXT")

    session_id = str(uuid.uuid4())
    session_store.create(session_id)

    # Save uploaded files temporarily
    resume_path = str(UPLOAD_DIR / f"{session_id}_resume{Path(resume.filename or '.pdf').suffix}")
    jd_path = str(UPLOAD_DIR / f"{session_id}_jd{Path(jobDescription.filename or '.pdf').suffix}")

    with open(resume_path, "wb") as f:
        shutil.copyfileobj(resume.file, f)
    with open(jd_path, "wb") as f:
        shutil.copyfileobj(jobDescription.file, f)

    # Process in background
    background_tasks.add_task(
        process_documents,
        session_id, resume_path, jd_path,
        resume.filename or "resume.pdf",
        jobDescription.filename or "jd.pdf",
    )

    return {"session_id": session_id, "status": "processing"}


@app.get("/api/session/{session_id}")
def get_session(session_id: str):
    session = session_store.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    if session.status == "ready":
        return {
            "session_id": session_id,
            "status": "ready",
            "parsed_resume": session.parsed_resume,
            "match_analysis": session.match_analysis,
        }

    return {
        "session_id": session_id,
        "status": session.status,
        "error": session.error,
    }


@app.post("/api/chat")
def chat(req: ChatRequest):
    session = session_store.get(req.session_id)
    if not session:
        raise HTTPException(404, "Session not found. Please upload files first.")
    if session.status != "ready":
        raise HTTPException(400, "Analysis not yet complete. Please wait.")

    # Save user message
    session_store.add_message(req.session_id, "user", req.message)

    # RAG Flow:
    # 1. Embed the question
    # 2. Search vector DB for relevant resume chunks
    # 3. Retrieve top-K chunks
    retrieved_chunks = retrieve_relevant_chunks(req.session_id, req.message, top_k=5)

    # 4. Generate answer with context (Augmented Generation)
    answer = generate_rag_answer(
        query=req.message,
        retrieved_chunks=retrieved_chunks,
        conversation_history=session.conversation_history,
    )

    session_store.add_message(req.session_id, "assistant", answer)

    return {"answer": answer, "retrieved_chunks": len(retrieved_chunks)}


@app.get("/api/chat/{session_id}/history")
def get_history(session_id: str):
    session = session_store.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    return {"history": session.conversation_history}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

import os
import re
import uuid
from typing import List
import google.generativeai as genai
from vector_store import vector_store, VectorEntry


def _configure():
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


def detect_section(text: str) -> str:
    lower = text.lower()
    if any(w in lower for w in ["education", "degree", "university", "college", "bachelor", "master"]):
        return "education"
    if any(w in lower for w in ["experience", "worked", "position", "role", "engineer", "developer"]):
        return "experience"
    if any(w in lower for w in ["skill", "technologies", "tools", "proficient", "languages"]):
        return "skills"
    if any(w in lower for w in ["project", "built", "developed", "created"]):
        return "projects"
    if any(w in lower for w in ["summary", "objective", "profile", "about"]):
        return "summary"
    if any(w in lower for w in ["certification", "award", "achievement"]):
        return "certifications"
    return "general"


def chunk_text(text: str, chunk_size: int = 600, overlap: int = 100) -> List[str]:
    sentences = re.split(r'(?<=[.!?\n])\s+', text.strip())
    chunks = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) > chunk_size and current:
            chunks.append(current.strip())
            words = current.split()
            overlap_words = words[-max(1, overlap // 6):]
            current = " ".join(overlap_words) + " " + sentence
        else:
            current = (current + " " + sentence).strip()
    if current.strip():
        chunks.append(current.strip())
    if not chunks and text.strip():
        chunks = [text.strip()]
    return [c for c in chunks if len(c) > 20]


def generate_embedding(text: str) -> List[float]:
    """Generate embedding using models/gemini-embedding-001"""
    _configure()
    # The correct model name from list_models() output
    result = genai.embed_content(
        model="models/gemini-embedding-001",
        content=text[:8000],
        task_type="retrieval_document"
    )
    return result["embedding"]


def generate_query_embedding(text: str) -> List[float]:
    """Generate embedding for query"""
    _configure()
    result = genai.embed_content(
        model="models/gemini-embedding-001",
        content=text[:8000],
        task_type="retrieval_query"
    )
    return result["embedding"]


def process_and_store_document(session_id: str, text: str, doc_type: str):
    chunks = chunk_text(text, 600, 100)
    print(f"Processing {doc_type}: {len(chunks)} chunks for session {session_id}")
    entries = []
    for i, chunk in enumerate(chunks):
        embedding = generate_embedding(chunk)
        entry = VectorEntry(
            id=str(uuid.uuid4()),
            text=chunk,
            embedding=embedding,
            session_id=session_id,
            doc_type=doc_type,
            chunk_index=i,
            section=detect_section(chunk) if doc_type == "resume" else "job_description",
        )
        entries.append(entry)
    vector_store.upsert(session_id, entries)
    print(f"✅ Stored {len(entries)} embeddings for {doc_type}")


def retrieve_relevant_chunks(session_id: str, query: str, top_k: int = 5) -> List[str]:
    """RAG: embed question → cosine search → return top chunks"""
    query_embedding = generate_query_embedding(query)
    relevant = vector_store.query(session_id, query_embedding, top_k, filter_type="resume")
    return [entry.text for entry in relevant]


def generate_rag_answer(
    query: str,
    retrieved_chunks: List[str],
    conversation_history: List[dict],
) -> str:
    """RAG Step 4: Augmented Generation with Gemini 2.0 Flash"""
    _configure()
    model = genai.GenerativeModel("models/gemini-flash-latest")
    context = "\n\n".join([f"[Chunk {i+1}]: {chunk}" for i, chunk in enumerate(retrieved_chunks)])
    history_str = ""
    for msg in conversation_history[-6:]:
        role = "Recruiter" if msg["role"] == "user" else "Assistant"
        history_str += f"{role}: {msg['content']}\n"
    prompt = f"""You are an expert HR assistant helping recruiters evaluate candidates.
Answer questions based ONLY on the resume sections provided below.
If the information is not available in the context, say so clearly.
Be concise, professional, and helpful.

RETRIEVED RESUME SECTIONS:
{context}

CONVERSATION HISTORY:
{history_str}

CURRENT QUESTION: {query}

Answer:"""
    response = model.generate_content(prompt)
    return response.text.strip()

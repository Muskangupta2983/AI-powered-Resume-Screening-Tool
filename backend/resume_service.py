import os
import json
import pdfplumber
import google.generativeai as genai
from typing import Optional


def _configure():
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


def extract_text_from_file(file_path: str, filename: str) -> str:
    """Extract text from PDF or TXT file."""
    if filename.lower().endswith(".pdf"):
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read().strip()


def parse_resume(text: str) -> dict:
    """Use Gemini to extract structured info from resume."""
    _configure()
    model = genai.GenerativeModel("models/gemini-flash-latest")

    prompt = f"""Extract structured information from this resume. Return ONLY a valid JSON object with these exact fields:
{{
  "name": "full name (string)",
  "email": "email address (string)",
  "phone": "phone number (string)",
  "summary": "2-3 sentence professional summary (string)",
  "skills": ["skill1", "skill2"],
  "experience": [
    {{
      "company": "company name",
      "role": "job title",
      "duration": "time period",
      "highlights": ["achievement 1", "achievement 2"]
    }}
  ],
  "education": [
    {{
      "institution": "school name",
      "degree": "degree type",
      "field": "field of study",
      "year": "graduation year"
    }}
  ]
}}

Resume text:
{text[:4000]}

Return ONLY valid JSON, no markdown, no explanation:"""

    response = model.generate_content(prompt)
    raw = response.text.strip()
    # Remove markdown code blocks if present
    raw = raw.replace("```json", "").replace("```", "").strip()

    try:
        parsed = json.loads(raw)
        return {
            "name": parsed.get("name", ""),
            "email": parsed.get("email", ""),
            "phone": parsed.get("phone", ""),
            "summary": parsed.get("summary", ""),
            "skills": parsed.get("skills", []),
            "experience": parsed.get("experience", []),
            "education": parsed.get("education", []),
        }
    except json.JSONDecodeError:
        return {
            "name": "", "email": "", "phone": "",
            "summary": "Unable to parse resume.",
            "skills": [], "experience": [], "education": [],
        }


def analyze_match(resume_text: str, jd_text: str, parsed_resume: dict) -> dict:
    """Use Gemini to calculate match score and generate insights."""
    _configure()
    model = genai.GenerativeModel("models/gemini-flash-latest")

    skills_str = ", ".join(parsed_resume.get("skills", []))

    prompt = f"""You are an expert recruiter. Analyze how well this candidate matches the job description.

JOB DESCRIPTION:
{jd_text[:2000]}

CANDIDATE RESUME:
{resume_text[:2000]}

CANDIDATE SKILLS: {skills_str}

Return ONLY a valid JSON object:
{{
  "score": 75,
  "strengths": ["strength 1", "strength 2", "strength 3"],
  "gaps": ["gap 1", "gap 2"],
  "overall_assessment": "2-3 sentence overall assessment",
  "matched_skills": ["skill1", "skill2"],
  "missing_skills": ["skill1", "skill2"]
}}

Rules:
- score: integer 0-100 representing match percentage
- strengths: 3-5 specific strengths matching the JD
- gaps: 2-4 specific gaps or missing requirements
- matched_skills: skills from JD that candidate has
- missing_skills: important skills from JD that candidate lacks

Return ONLY valid JSON, no markdown:"""

    response = model.generate_content(prompt)
    raw = response.text.strip().replace("```json", "").replace("```", "").strip()

    try:
        result = json.loads(raw)
        return {
            "score": int(result.get("score", 0)),
            "strengths": result.get("strengths", []),
            "gaps": result.get("gaps", []),
            "overall_assessment": result.get("overall_assessment", ""),
            "matched_skills": result.get("matched_skills", []),
            "missing_skills": result.get("missing_skills", []),
        }
    except (json.JSONDecodeError, ValueError):
        return {
            "score": 0,
            "strengths": ["Analysis failed"],
            "gaps": ["Analysis failed"],
            "overall_assessment": "Could not complete analysis. Please try again.",
            "matched_skills": [],
            "missing_skills": [],
        }

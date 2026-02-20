"""
Run this to find which embedding model works with your API key:
  python test_embedding.py
"""
import os
import requests
from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("ERROR: GEMINI_API_KEY not found in .env")
    exit(1)

print(f"Testing API key: {api_key[:10]}...")

tests = [
    ("v1beta", "text-embedding-004"),
    ("v1beta", "embedding-001"),
    ("v1", "text-embedding-004"),
    ("v1", "embedding-001"),
]

for version, model in tests:
    url = f"https://generativelanguage.googleapis.com/{version}/models/{model}:embedContent?key={api_key}"
    body = {
        "model": f"models/{model}",
        "content": {"parts": [{"text": "test embedding"}]}
    }
    r = requests.post(url, json=body, timeout=15)
    status = "✅ WORKS" if r.status_code == 200 else f"❌ FAILS ({r.status_code})"
    print(f"{status} - {version}/{model}")
    if r.status_code != 200:
        print(f"   Error: {r.json().get('error', {}).get('message', r.text[:80])}")

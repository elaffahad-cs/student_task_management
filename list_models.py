import os, json, urllib.request
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models", headers={"x-goog-api-key": key})
with urllib.request.urlopen(req, timeout=30) as r:
    data = json.loads(r.read().decode())
for m in data.get("models", []):
    name = m.get("name", "")
    if "flash" in name:
        print(name)
        
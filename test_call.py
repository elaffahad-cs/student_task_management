import os, json, urllib.request, urllib.error
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
body = json.dumps({"contents": [{"parts": [{"text": "say hi"}]}]}).encode()
req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key})

print("model:", model)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print("OK", r.status)
        print(r.read().decode()[:500])
except urllib.error.HTTPError as e:
    print("HTTP", e.code)
    print(e.read().decode()[:800])
except Exception as e:
    print("ERR", e)
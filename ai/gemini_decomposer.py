"""
تقسيم المهام باستخدام Gemini (اختياري).

- يعمل فقط إذا كان GEMINI_API_KEY موجوداً في .env.
- يدعم إرسال نص فقط، أو نص مع ملف (صورة أو PDF).
- عند 503 أو 429 يعيد المحاولة عدة مرات مع انتظار قصير.
- أي فشل آخر (لا يوجد مفتاح، انقطاع، تأخر، ردّ غير صالح) يرجع None.
- يستخدم مكتبات Python القياسية فقط، فلا يضيف اعتماديات جديدة.
"""
import base64
import json
import os
import time
import urllib.error
import urllib.request
from typing import Optional

from pydantic import ValidationError

from ai.task_decomposer import TaskDecompositionResult

GEMINI_TIMEOUT_SECONDS = 30
GEMINI_MAX_ATTEMPTS = 3
DEFAULT_MODEL = "gemini-3.8-flash"  # يمكن تغييره من .env عبر GEMINI_MODEL

# أنواع الملفات المسموحة للتحليل
ALLOWED_FILE_TYPES = {"application/pdf", "image/png", "image/jpeg", "image/webp"}
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 ميغابايت

PROMPT_TEMPLATE = """أنت مساعد لتقسيم المهام الأكاديمية لطلاب الجامعة.
حلّل المهمة التالية (وأي ملف مرفق) وأعد JSON فقط بهذا الشكل بدون أي نص إضافي:
{{"is_complex": true/false, "reasoning": "سبب مختصر", "subtasks": [{{"title": "...", "estimated_hours": رقم}}]}}

قواعد:
- إذا كانت المهمة بسيطة، اجعل is_complex=false وأعد قائمة subtasks فارغة.
- عناوين المهام الفرعية واضحة وقابلة للتنفيذ، وبنفس لغة المهمة.
- لا تزيد عن 8 مهام فرعية.
- الأوقات المتوقعة تقديرية.

المهمة: {title}
الوصف: {description}
"""

def _extract_text(payload: dict) -> Optional[str]:
    try:
        return payload["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        return None

def try_gemini_breakdown(
    task_title: str,
    task_description: str = "",
    file_bytes: Optional[bytes] = None,
    mime_type: Optional[str] = None,
) -> Optional[TaskDecompositionResult]:
    """يرجع نتيجة مُتحقَّقاً منها، أو None لاستخدام الاحتياطي."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None

    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    parts = [
        {"text": PROMPT_TEMPLATE.format(title=task_title, description=task_description or "-")}
    ]
    if file_bytes is not None:
        if mime_type not in ALLOWED_FILE_TYPES:
            return None
        parts.append({
            "inline_data": {
                "mime_type": mime_type,
                "data": base64.b64encode(file_bytes).decode("ascii"),
            }
        })

    body = {
        "contents": [{"parts": parts}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )

    payload = None
    for attempt in range(GEMINI_MAX_ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=GEMINI_TIMEOUT_SECONDS) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            # 503 و 429 مؤقتان: نعيد المحاولة بعد انتظار قصير
            if e.code in (429, 503) and attempt < GEMINI_MAX_ATTEMPTS - 1:
                time.sleep(3 * (attempt + 1))
                continue
            return None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            return None

    if payload is None:
        return None

    text = _extract_text(payload)
    if not text:
        return None

    try:
        return TaskDecompositionResult.model_validate(json.loads(text))
    except (json.JSONDecodeError, ValidationError, TypeError):
        return None
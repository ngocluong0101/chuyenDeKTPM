"""Gọi Ollama cục bộ (miễn phí, không cần API key). Chỉ dùng thư viện chuẩn."""
import http.client
import json
import os
import time
import urllib.error
import urllib.request

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("DEMO_MODEL", "qwen2.5:7b-instruct")

calls = {"count": 0}
SEED_OFFSET = {"value": 0}
SEED_BASE = {"value": 0}      # cộng thêm vào seed (đổi giữa các lần chạy để có kết quả khác nhau)
TEMP_FLOOR = {"value": 0.0}   # nhiệt độ tối thiểu; > 0 thì các lần thử lại mới thật sự khác nhau


def available():
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=3) as r:
            names = [m["name"] for m in json.load(r).get("models", [])]
        return MODEL in names
    except Exception:
        return False


def chat_json(system, user, schema, temperature=0.0, seed=7):
    """Gọi model, ép đầu ra theo JSON schema, trả về dict."""
    body = {
        "model": MODEL,
        "stream": False,
        "format": schema,
        "options": {"temperature": max(temperature, TEMP_FLOOR["value"]),
                    "seed": seed + SEED_OFFSET["value"] + SEED_BASE["value"]},
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    calls["count"] += 1
    for attempt in range(3):  # runner của Ollama thỉnh thoảng bị ngắt khi nạp lại model
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                content = json.load(r)["message"]["content"]
            return json.loads(content)
        except (http.client.RemoteDisconnected, ConnectionError, urllib.error.URLError):
            if attempt == 2:
                raise
            time.sleep(3)

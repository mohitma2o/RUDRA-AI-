"""Run honest, secret-safe preflight checks for a Rudra demo."""

import shutil
import socket
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.paths import load_config
from backend.app.voice import stt as stt_module


def check(name: str, ok: bool, detail: str) -> None:
    symbol = "GREEN" if ok else "RED"
    print(f"{symbol} {name}: {detail}")


def main() -> int:
    config = load_config()
    repo_root = Path(__file__).resolve().parents[1]
    failures = 0

    try:
        response = httpx.get("http://127.0.0.1:8000/health", timeout=2)
        backend_ok = response.status_code == 200
        detail = "reachable" if backend_ok else f"HTTP {response.status_code}"
    except httpx.RequestError:
        backend_ok = False
        detail = "backend is not reachable"
    check("Backend health", backend_ok, detail)
    failures += not backend_ok

    try:
        socket.create_connection(("127.0.0.1", 5173), timeout=1).close()
        frontend_ok = True
        detail = "Vite or Electron origin is reachable"
    except OSError:
        frontend_ok = False
        detail = "5173 is not listening"
    check("Frontend origin", frontend_ok, detail)
    failures += not frontend_ok

    model_dir = repo_root / "backend" / "models" / "whisper-base"
    stt_ok = model_dir.is_dir() or bool(getattr(stt_module, "_model", None))
    check("STT model", stt_ok, "model directory present" if stt_ok else "model directory missing")
    failures += not stt_ok

    try:
        edge_ok = socket.create_connection(("speech.platform.bing.com", 443), timeout=2)
        edge_ok.close()
        edge_detail = "Edge endpoint reachable"
        edge_ok = True
    except OSError:
        edge_detail = "Edge endpoint unreachable; fallback may be used"
        edge_ok = False
    check("Edge TTS", edge_ok, edge_detail)

    kokoro_ok = shutil.which("kokoro") is not None
    try:
        import kokoro  # noqa: F401
        kokoro_ok = True
        kokoro_detail = "installed"
    except ImportError:
        kokoro_detail = "not installed; system voice may be used"
    check("Offline TTS fallback", kokoro_ok, kokoro_detail)

    try:
        ollama = httpx.get("http://127.0.0.1:11434/api/tags", timeout=3)
        ollama.raise_for_status()
        models = ollama.json().get("models", [])
        names = {str(item.get("name", "")) for item in models if isinstance(item, dict)}
        configured = config.get(
            "ollama_voice_model",
            config.get("ollama_model", "qwen2.5:1.5b"),
        )
        ollama_ok = configured in names
        detail = "voice model installed" if ollama_ok else f"{configured} not installed"
    except (httpx.RequestError, httpx.HTTPStatusError, ValueError):
        ollama_ok = False
        detail = "Ollama not reachable"
    check("Ollama voice model", ollama_ok, detail)
    failures += not ollama_ok

    key = str(config.get("gemini_api_key", "")).strip()
    gemini_ok = False
    if len(key) < 6:
        gemini_detail = "API key not configured"
    else:
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=key)
            client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[{"role": "user", "parts": [{"text": "Reply OK"}]}],
                config=types.GenerateContentConfig(
                    max_output_tokens=1,
                    thinking_config=types.ThinkingConfig(
                        thinking_budget=0,
                        include_thoughts=False,
                    ),
                ),
            )
            gemini_ok = True
            gemini_detail = "key accepted"
        except Exception as exc:
            gemini_detail = f"live request rejected: {type(exc).__name__}"
    check("Gemini key", gemini_ok, gemini_detail)

    check("Microphone permission/device", False, "requires live Electron hardware test")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

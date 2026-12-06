# Rudra Demo Guide

## Prerequisites

- Windows 10/11, Node.js 20+, Python 3.10-3.12
- Backend dependencies: `pip install -r backend/requirements.txt`
- Desktop dependencies: `npm install` and `npm --prefix frontend install`
- Ollama running with `qwen2.5:1.5b` installed
- A valid Gemini key for Cloud mode
- Internet access for Edge TTS and Gemini

## Start

```powershell
ollama serve
ollama pull qwen2.5:1.5b
npm run dev
python scripts\demo_check.py
```

Do not use the installer for the demo; it has not passed a clean-machine install smoke test.

## Demo script

1. Start in Cloud mode. Say: "Rudra, what time is it?"
2. Say: "Rudra, open Notepad."
3. Say: "Rudra, set volume to 50 percent."
4. Use the typed input box as the fallback for one normal question.
5. Say "switch to local mode", wait for confirmation, then ask one short question.
6. Say "switch to cloud mode" and ask one short English question.
7. Ask one question in Hindi and one in Punjabi if the live services respond.
8. Start a longer answer and interrupt it with speech or the Orb.
9. Open Documents and summarize one short local text/PDF file.

## Scripture limit

Do not demonstrate scripture-grounded answers unless the ingested scripture store is
verified on stage. Replies must come from retrieved scripture text, never from the LLM.
This repository currently has not live-verified those retrieval results.

## Fallback plan

- If microphone capture fails: use the typed input box and mute/unmute control.
- If Gemini fails: switch to Local, or use typed input.
- If Ollama fails: switch to Cloud and use the live Gemini key.
- If Edge TTS fails: the system/offline fallback is expected to continue, but this
  still requires a live Windows voice test.
- If both providers fail: stop the live assistant segment and use the prepared recording.

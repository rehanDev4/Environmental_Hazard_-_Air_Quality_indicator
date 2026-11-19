# EcoSense AI

- Endpoint: `POST /api/v1/chat/message`
- Conversations persisted in `chat_conversations` / `chat_messages`
- Context builders retrieve city AQ, nearby hazards, and AQI definitions from the app database
- Gemini key never leaves the backend (`GEMINI_API_KEY`, `GEMINI_MODEL`)
- Default model: `gemini-3.5-flash-lite`
- Prompt-injection filters redact common jailbreak patterns
- If Gemini is unavailable/unconfigured/quota-exhausted, deterministic non-AI fallback answers basic AQI questions using retrieved data

"""Speech transcription helpers for recorded farmer questions."""

from __future__ import annotations

from google.genai import types

from gemini_service import get_client

from i18n import LANGUAGES

TRANSCRIPTION_MODEL_ID = "gemini-3.1-flash-lite"
TRANSCRIPTION_TIMEOUT_MS = 30_000


def transcribe_speech(
    audio_bytes: bytes,
    lang_code: str,
    *,
    api_key: str | None = None,
    audio_mime_type: str = "audio/wav",
) -> str:
    """Transcribe a recording with Gemini, preserving the spoken language."""
    if not audio_bytes:
        raise ValueError("No recording was provided.")

    language = LANGUAGES.get(lang_code, LANGUAGES["en"])["short_label"]
    client = get_client(api_key, timeout_ms=TRANSCRIPTION_TIMEOUT_MS)
    response = client.models.generate_content(
        model=TRANSCRIPTION_MODEL_ID,
        contents=[
            types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime_type),
            f"Transcribe this recording in {language}. Return only the words spoken, in the original script.",
        ],
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are a speech transcription service. Transcribe the audio faithfully in its original "
                f"language, expected to be {language}. Keep the original script. Do not translate, summarize, "
                "answer, or add labels; return only the words that were spoken."
            ),
        ),
    )
    transcript = (response.text or "").strip()
    if not transcript:
        raise ValueError("Gemini did not detect any speech in the recording.")
    return transcript

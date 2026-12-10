"""Gemini text-to-speech utilities for Hela Govi responses."""

from __future__ import annotations

import base64
import re

from google import genai

MODEL_ID = "gemini-3.8-flash-lite-tts"
VOICE_NAME = "Kore"
LANGUAGE_NAMES = {
    "si": "Sinhala",
    "ta": "Tamil",
    "en": "English",
}


def clean_text_for_speech(text: str) -> str:
    """Strip markdown formatting before speech synthesis."""
    if not text:
        return ""
    cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
    cleaned = re.sub(r"[`*_~#>]", "", cleaned)
    cleaned = re.sub(r"^\s*[-•]\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\n{2,}", ". ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def synthesize_speech(text: str, lang_code: str) -> bytes:
    """Convert response text into WAV audio using the configured Gemini API key."""
    spoken_text = clean_text_for_speech(text)
    if not spoken_text:
        raise ValueError("No text available for speech synthesis.")

    language_name = LANGUAGE_NAMES.get(lang_code, "English")
    client = genai.Client(http_options={"api_version": "v1beta"})
    response = client.interactions.create(
        model=MODEL_ID,
        input=[
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "text",
                        "text": spoken_text,
                        "annotations": [
                            {
                                "type": "speech_metadata",
                                "style": (
                                    f"Speak clearly and naturally in {language_name} "
                                    "with a calm, friendly tone."
                                ),
                            }
                        ],
                    }
                ],
            }
        ],
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": VOICE_NAME}]},
    )

    output_audio = getattr(response, "output_audio", None)
    encoded_audio = getattr(output_audio, "data", None)
    if not isinstance(encoded_audio, str) or not encoded_audio:
        raise RuntimeError("Gemini text-to-speech returned no audio data.")

    audio_bytes = base64.b64decode(encoded_audio, validate=True)
    if not audio_bytes.startswith(b"RIFF") or audio_bytes[8:12] != b"WAVE":
        raise RuntimeError("Gemini text-to-speech returned invalid WAV audio.")
    return audio_bytes

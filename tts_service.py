"""Gemini text-to-speech utilities for Hela Govi responses."""

import base64
import binascii
import re

from gemini_service import get_client

TTS_MODEL_ID = "gemini-3.8-flash-lite-tts"
TTS_TIMEOUT_MS = 45_000


def clean_text_for_speech(text: str) -> str:
    """Strip markdown formatting before speech synthesis."""
    if not text:
        return ""
    cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
    cleaned = re.sub(r"[`*_~#>]", "", cleaned)
    cleaned = re.sub(r"^\s*[-•]\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\n{2,}", ". ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def synthesize_speech(
    text: str,
    lang_code: str,
    *,
    api_key: str | None = None,
) -> bytes:
    """Convert response text into WAV audio bytes using Gemini TTS."""
    spoken_text = clean_text_for_speech(text)
    if not spoken_text:
        raise ValueError("No text available for speech synthesis.")

    client = get_client(api_key, timeout_ms=TTS_TIMEOUT_MS)
    interaction = client.interactions.create(
        api_version="v1beta",
        model=TTS_MODEL_ID,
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
                                "style": "clear, warm, and conversational at a moderate pace",
                            }
                        ],
                    }
                ],
            }
        ],
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": "Kore"}]},
    )
    audio_data = getattr(getattr(interaction, "output_audio", None), "data", None)
    if not audio_data:
        raise RuntimeError("Gemini TTS returned no audio data.")
    try:
        return base64.b64decode(audio_data, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise RuntimeError("Gemini TTS returned invalid audio data.") from exc

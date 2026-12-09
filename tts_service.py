"""Google Cloud Text-to-Speech utilities for Hela Govi responses."""

import re
from google.cloud import texttospeech_v1

from i18n import LANGUAGES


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


def synthesize_speech(text: str, lang_code: str) -> bytes:
    """Convert response text into MP3 audio bytes using Google Cloud TTS."""
    spoken_text = clean_text_for_speech(text)
    if not spoken_text:
        raise ValueError("No text available for speech synthesis.")

    language = LANGUAGES.get(lang_code, LANGUAGES["en"])
    client = texttospeech_v1.TextToSpeechClient()
    response = client.synthesize_speech(
        input=texttospeech_v1.SynthesisInput(text=spoken_text),
        voice=texttospeech_v1.VoiceSelectionParams(
            language_code=language["tts_lang"],
            name=language["tts_voice"],
        ),
        audio_config=texttospeech_v1.AudioConfig(
            audio_encoding=texttospeech_v1.AudioEncoding.MP3,
        ),
    )
    return response.audio_content

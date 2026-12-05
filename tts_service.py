"""Text-to-speech utilities using gTTS for spoken Sinhala, Tamil, and English responses."""

from io import BytesIO
import re
from gtts import gTTS

from i18n import LANGUAGES


def clean_text_for_speech(text: str) -> str:
    """Strip markdown formatting so gTTS reads responses naturally."""
    if not text:
        return ""
    cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
    cleaned = re.sub(r"[`*_~#>]", "", cleaned)
    cleaned = re.sub(r"^\s*[-•]\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\n{2,}", ". ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def synthesize_speech(text: str, lang_code: str) -> bytes:
    """Convert response text into MP3 audio bytes using gTTS."""
    spoken_text = clean_text_for_speech(text)
    if not spoken_text:
        raise ValueError("No text available for speech synthesis.")

    tts_lang = LANGUAGES.get(lang_code, LANGUAGES["en"])["tts_lang"]
    audio_buffer = BytesIO()
    tts = gTTS(text=spoken_text, lang=tts_lang, slow=False)
    tts.write_to_fp(audio_buffer)
    audio_buffer.seek(0)
    return audio_buffer.read()

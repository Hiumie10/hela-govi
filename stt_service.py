"""Speech transcription helpers for recorded farmer questions."""

from __future__ import annotations

from io import BytesIO
import time

from google import genai
from google.genai import errors, types

from i18n import LANGUAGES

TRANSCRIPTION_MODEL_ID = "gemini-3.5-transcribe"
TRANSCRIPTION_API_VERSION = "v1beta"
TRANSCRIPTION_TIMEOUT_MS = 30_000
TRANSCRIPTION_RETRY_DELAYS_S = (1, 2)


def _create_transcription_client(api_key: str | None) -> genai.Client:
    http_options = types.HttpOptions(
        api_version=TRANSCRIPTION_API_VERSION,
        timeout=TRANSCRIPTION_TIMEOUT_MS,
    )
    cleaned_key = (api_key or "").strip()
    if cleaned_key:
        return genai.Client(api_key=cleaned_key, http_options=http_options)
    return genai.Client(http_options=http_options)


def _generate_transcription(
    client: genai.Client,
    uploaded_audio: types.File,
    language_code: str,
) -> str:
    attempt = 0
    while True:
        try:
            response = client.interactions.create(
                api_version=TRANSCRIPTION_API_VERSION,
                model=TRANSCRIPTION_MODEL_ID,
                input=[
                    {
                        "type": "audio",
                        "uri": uploaded_audio.uri,
                        "mime_type": uploaded_audio.mime_type,
                    }
                ],
                generation_config={
                    "transcription_config": {
                        "language_codes": [language_code],
                    }
                },
            )
            return (response.output_text or "").strip()
        except errors.ServerError as exc:
            if exc.code != 503:
                raise
            if attempt >= len(TRANSCRIPTION_RETRY_DELAYS_S):
                raise
            time.sleep(TRANSCRIPTION_RETRY_DELAYS_S[attempt])
            attempt += 1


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

    language = LANGUAGES.get(lang_code, LANGUAGES["en"])
    client = _create_transcription_client(api_key)
    audio_stream = BytesIO(audio_bytes)
    audio_stream.name = "hela_govi_voice_recording"
    uploaded_audio = client.files.upload(
        file=audio_stream,
        config={
            "mime_type": audio_mime_type,
            "display_name": "hela_govi_voice_recording",
        },
    )
    try:
        transcript = _generate_transcription(
            client,
            uploaded_audio,
            language["tts_lang"],
        )
    finally:
        client.files.delete(name=uploaded_audio.name)

    if not transcript:
        raise ValueError("Gemini did not detect any speech in the recording.")
    return transcript

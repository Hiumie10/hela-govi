import base64
import unittest
from unittest.mock import Mock, patch

from tts_service import TTS_MODEL_ID, TTS_TIMEOUT_MS, synthesize_speech


class SynthesizeSpeechTests(unittest.TestCase):
    @patch("tts_service.get_client")
    def test_sends_cleaned_text_to_gemini_and_returns_wav_bytes(self, get_client):
        wav_bytes = b"RIFF\x00\x00\x00\x00WAVE"
        client = Mock()
        client.interactions.create.return_value = Mock(
            output_audio=Mock(data=base64.b64encode(wav_bytes).decode("ascii"))
        )
        get_client.return_value = client

        audio = synthesize_speech(
            "**Hello** [farmer](https://example.test)",
            "si",
            api_key="test-key",
        )

        self.assertEqual(audio, wav_bytes)
        get_client.assert_called_once_with("test-key", timeout_ms=TTS_TIMEOUT_MS)
        request = client.interactions.create.call_args.kwargs
        self.assertEqual(request["api_version"], "v1beta")
        self.assertEqual(request["model"], TTS_MODEL_ID)
        self.assertEqual(
            request["input"][0]["content"][0]["text"],
            "Hello farmer",
        )
        self.assertEqual(request["response_format"], {"type": "audio"})
        self.assertEqual(
            request["generation_config"],
            {"speech_config": [{"voice": "Kore"}]},
        )

    @patch("tts_service.get_client")
    def test_raises_when_gemini_returns_no_audio(self, get_client):
        client = Mock()
        client.interactions.create.return_value = Mock(output_audio=None)
        get_client.return_value = client

        with self.assertRaisesRegex(RuntimeError, "returned no audio"):
            synthesize_speech("Hello", "en", api_key="test-key")

    @patch("tts_service.get_client")
    def test_raises_when_gemini_returns_invalid_audio_data(self, get_client):
        client = Mock()
        client.interactions.create.return_value = Mock(
            output_audio=Mock(data="not-base64")
        )
        get_client.return_value = client

        with self.assertRaisesRegex(RuntimeError, "invalid audio data"):
            synthesize_speech("Hello", "en", api_key="test-key")

    @patch("tts_service.get_client")
    def test_rejects_empty_text_before_calling_gemini(self, get_client):
        with self.assertRaisesRegex(ValueError, "No text available"):
            synthesize_speech("  ", "en", api_key="test-key")

        get_client.assert_not_called()


if __name__ == "__main__":
    unittest.main()

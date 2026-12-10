import base64
import unittest
from unittest.mock import Mock, patch

from tts_service import MODEL_ID, synthesize_speech


class GeminiTtsServiceTests(unittest.TestCase):
    @patch("tts_service.genai.Client")
    def test_generates_and_decodes_wav_audio(self, client_factory):
        audio_bytes = b"RIFF\x04\x00\x00\x00WAVE"
        client = Mock()
        client.interactions.create.return_value.output_audio.data = (
            base64.b64encode(audio_bytes).decode("ascii")
        )
        client_factory.return_value = client

        result = synthesize_speech("**Hello, farmer.**", "en")

        self.assertEqual(result, audio_bytes)
        client_factory.assert_called_once_with(
            http_options={"api_version": "v1beta"}
        )
        request = client.interactions.create.call_args.kwargs
        self.assertEqual(request["model"], MODEL_ID)
        self.assertEqual(
            request["input"][0]["content"][0]["text"],
            "Hello, farmer.",
        )
        self.assertIn(
            "English",
            request["input"][0]["content"][0]["annotations"][0]["style"],
        )

    @patch("tts_service.genai.Client")
    def test_reports_missing_audio_output(self, client_factory):
        client = Mock()
        client.interactions.create.return_value.output_audio = None
        client_factory.return_value = client

        with self.assertRaisesRegex(RuntimeError, "returned no audio data"):
            synthesize_speech("Hello.", "en")


if __name__ == "__main__":
    unittest.main()

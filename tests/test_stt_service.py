import base64
import unittest
from unittest.mock import Mock, patch

from stt_service import TRANSCRIPTION_MODEL_ID, TRANSCRIPTION_TIMEOUT_MS, transcribe_speech


class TranscribeSpeechTests(unittest.TestCase):
    @patch("stt_service.get_client")
    def test_sends_recording_to_gemini_and_returns_transcript(self, get_client):
        response = Mock(text="  My rice leaves are yellow.  ")
        client = Mock()
        client.models.generate_content.return_value = response
        get_client.return_value = client

        transcript = transcribe_speech(
            b"recording",
            "en",
            api_key="test-key",
            audio_mime_type="audio/wav",
        )

        self.assertEqual(transcript, "My rice leaves are yellow.")
        get_client.assert_called_once_with("test-key", timeout_ms=TRANSCRIPTION_TIMEOUT_MS)
        request = client.models.generate_content.call_args.kwargs
        self.assertEqual(request["model"], TRANSCRIPTION_MODEL_ID)
        self.assertEqual(request["contents"][0].inline_data.mime_type, "audio/wav")
        self.assertEqual(
            request["contents"][0].inline_data.data,
            b"recording",
        )
        self.assertIn("English", request["config"].system_instruction)

    @patch("stt_service.get_client")
    def test_raises_when_gemini_returns_no_transcript(self, get_client):
        client = Mock()
        client.models.generate_content.return_value = Mock(text=" ")
        get_client.return_value = client

        with self.assertRaisesRegex(ValueError, "did not detect any speech"):
            transcribe_speech(b"recording", "en")

    @patch("stt_service.get_client")
    def test_rejects_empty_recording_before_calling_gemini(self, get_client):
        with self.assertRaisesRegex(ValueError, "No recording"):
            transcribe_speech(b"", "en")

        get_client.assert_not_called()


if __name__ == "__main__":
    unittest.main()

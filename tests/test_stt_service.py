import base64
import unittest
from unittest.mock import Mock, patch

from google.genai import errors

from stt_service import (
    TRANSCRIPTION_API_VERSION,
    TRANSCRIPTION_MODEL_ID,
    TRANSCRIPTION_RETRY_DELAYS_S,
    TRANSCRIPTION_TIMEOUT_MS,
    transcribe_speech,
)


def _uploaded_file():
    uploaded_file = Mock()
    uploaded_file.name = "files/recording"
    uploaded_file.uri = "https://example.test/recording"
    uploaded_file.mime_type = "audio/wav"
    return uploaded_file


class TranscribeSpeechTests(unittest.TestCase):
    @patch("stt_service.genai.Client")
    def test_sends_recording_to_dedicated_gemini_transcriber(self, create_client):
        uploaded_audio = _uploaded_file()
        client = Mock()
        client.files.upload.return_value = uploaded_audio
        client.interactions.create.return_value = Mock(
            output_text="  My rice leaves are yellow.  "
        )
        create_client.return_value = client

        transcript = transcribe_speech(
            b"recording",
            "en",
            api_key="test-key",
            audio_mime_type="audio/wav",
        )

        self.assertEqual(transcript, "My rice leaves are yellow.")
        create_client.assert_called_once()
        client_options = create_client.call_args.kwargs["http_options"]
        self.assertEqual(client_options.api_version, TRANSCRIPTION_API_VERSION)
        self.assertEqual(client_options.timeout, TRANSCRIPTION_TIMEOUT_MS)
        request = client.interactions.create.call_args.kwargs
        self.assertEqual(request["api_version"], TRANSCRIPTION_API_VERSION)
        self.assertEqual(request["model"], TRANSCRIPTION_MODEL_ID)
        self.assertEqual(
            request["input"],
            [
                {
                    "type": "audio",
                    "uri": uploaded_audio.uri,
                    "mime_type": uploaded_audio.mime_type,
                }
            ],
        )
        self.assertEqual(
            request["generation_config"]["transcription_config"]["language_codes"],
            ["en-IN"],
        )
        client.files.upload.assert_called_once()
        client.files.delete.assert_called_once_with(name=uploaded_audio.name)

    @patch("stt_service.genai.Client")
    def test_retries_a_transient_gemini_overload(self, create_client):
        client = Mock()
        client.files.upload.return_value = _uploaded_file()
        client.interactions.create.side_effect = [
            errors.ServerError(503, {"error": {"message": "model overloaded"}}),
            Mock(output_text="The leaves look yellow."),
        ]
        create_client.return_value = client

        with patch("stt_service.time.sleep") as sleep:
            transcript = transcribe_speech(b"recording", "en", api_key="test-key")

        self.assertEqual(transcript, "The leaves look yellow.")
        self.assertEqual(
            client.interactions.create.call_count,
            2,
        )
        sleep.assert_called_once_with(TRANSCRIPTION_RETRY_DELAYS_S[0])

    @patch("stt_service.genai.Client")
    def test_propagates_overload_after_bounded_retries(self, create_client):
        client = Mock()
        client.files.upload.return_value = _uploaded_file()
        client.interactions.create.side_effect = [
            errors.ServerError(503, {"error": {"message": "model overloaded"}})
            for _ in range(len(TRANSCRIPTION_RETRY_DELAYS_S) + 1)
        ]
        create_client.return_value = client

        with patch("stt_service.time.sleep") as sleep:
            with self.assertRaises(errors.ServerError):
                transcribe_speech(b"recording", "en", api_key="test-key")

        self.assertEqual(
            client.interactions.create.call_count,
            len(TRANSCRIPTION_RETRY_DELAYS_S) + 1,
        )
        client.files.delete.assert_called_once_with(name="files/recording")
        self.assertEqual(
            [call.args[0] for call in sleep.call_args_list],
            list(TRANSCRIPTION_RETRY_DELAYS_S),
        )

    @patch("stt_service.genai.Client")
    def test_raises_when_gemini_returns_no_transcript(self, create_client):
        client = Mock()
        client.files.upload.return_value = _uploaded_file()
        client.interactions.create.return_value = Mock(output_text=" ")
        create_client.return_value = client

        with self.assertRaisesRegex(ValueError, "did not detect any speech"):
            transcribe_speech(b"recording", "en")

    @patch("stt_service.genai.Client")
    def test_rejects_empty_recording_before_calling_gemini(self, create_client):
        with self.assertRaisesRegex(ValueError, "No recording"):
            transcribe_speech(b"", "en")

        create_client.assert_not_called()


if __name__ == "__main__":
    unittest.main()

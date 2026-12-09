import unittest
from unittest.mock import Mock, patch

from gemini_service import MODEL_ID, ask_hela_govi


class AskHelaGoviTests(unittest.TestCase):
    @patch("gemini_service.types.Part.from_uri", return_value="manual-part")
    def test_sends_manuals_history_and_question_to_flash_lite(self, from_uri):
        client = Mock()
        client.models.generate_content.return_value = Mock(text="Check the soil moisture.")

        answer, interaction_id = ask_hela_govi(
            client,
            lang_code="en",
            crop_key="paddy",
            uploaded_docs=[
                {
                    "uri": "https://example.test/manual.pdf",
                    "mime_type": "application/pdf",
                }
            ],
            user_text="Why are my leaves yellow?",
            conversation_history=[
                {"role": "user", "text": "My crop looks unhealthy."},
                {"role": "assistant", "text": "Which symptoms do you see?"},
            ],
        )

        self.assertEqual(answer, "Check the soil moisture.")
        self.assertIsNone(interaction_id)
        from_uri.assert_called_once_with(
            file_uri="https://example.test/manual.pdf",
            mime_type="application/pdf",
        )

        request = client.models.generate_content.call_args.kwargs
        self.assertEqual(request["model"], MODEL_ID)
        self.assertEqual(request["contents"][0], "manual-part")
        prompt = request["contents"][-1].text
        self.assertIn("My crop looks unhealthy.", prompt)
        self.assertIn("Which symptoms do you see?", prompt)
        self.assertIn("Why are my leaves yellow?", prompt)


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import Mock, call, patch

from google.genai import errors

from gemini_service import (
    FALLBACK_MODEL_ID,
    MODEL_ID,
    ask_chili_disease_advice,
    ask_hela_govi,
)


class AskHelaGoviTests(unittest.TestCase):
    @patch("gemini_service.types.Part.from_uri", return_value="manual-part")
    def test_sends_manuals_history_and_question_to_flash(self, from_uri):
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

    def test_falls_back_to_flash_lite_when_primary_model_returns_503(self):
        client = Mock()
        client.models.generate_content.side_effect = [
            errors.ServerError(503, {"error": {"code": 503}}),
            Mock(text="Please check the field."),
        ]

        answer, _ = ask_hela_govi(
            client,
            lang_code="en",
            crop_key="paddy",
            uploaded_docs=[],
            user_text="What should I check?",
        )

        self.assertEqual(answer, "Please check the field.")
        calls = client.models.generate_content.call_args_list
        self.assertEqual(calls[0].kwargs["model"], MODEL_ID)
        self.assertEqual(calls[1].kwargs["model"], FALLBACK_MODEL_ID)

    def test_does_not_fall_back_for_non_503_errors(self):
        client = Mock()
        quota_error = errors.ClientError(429, {"error": {"code": 429}})
        client.models.generate_content.side_effect = quota_error

        with self.assertRaises(errors.ClientError):
            ask_hela_govi(
                client,
                lang_code="en",
                crop_key="paddy",
                uploaded_docs=[],
                user_text="What should I check?",
            )

        client.models.generate_content.assert_called_once()

    @patch("gemini_service.types.Part.from_uri", return_value="manual-part")
    def test_chili_advice_includes_prediction_uncertainty_and_manual_grounding(
        self,
        from_uri,
    ):
        client = Mock()
        client.models.generate_content.return_value = Mock(
            text="Please verify this with your local agriculture officer."
        )

        answer, interaction_id = ask_chili_disease_advice(
            client,
            lang_code="en",
            uploaded_docs=[
                {
                    "uri": "https://example.test/manual.pdf",
                    "mime_type": "application/pdf",
                }
            ],
            predicted_class="Curl",
            confidence=0.42,
            uncertain=True,
            user_text="What should I do?",
        )

        self.assertIn("verify", answer)
        self.assertIsNone(interaction_id)
        from_uri.assert_called_once_with(
            file_uri="https://example.test/manual.pdf",
            mime_type="application/pdf",
        )
        request = client.models.generate_content.call_args.kwargs
        self.assertEqual(request["model"], MODEL_ID)
        prompt = request["contents"][-1].text
        self.assertIn("Curl", prompt)
        self.assertIn("42.0%", prompt)
        self.assertIn("uncertain: yes", prompt)
        self.assertIn("What should I do?", prompt)
        self.assertIn(
            "recommend checking with a local Agriculture Instructor",
            request["config"].system_instruction,
        )

    @patch("gemini_service.types.Part.from_uri")
    def test_chili_advice_sends_only_chilli_and_pesticide_manuals(self, from_uri):
        client = Mock()
        client.models.generate_content.return_value = Mock(text="Monitor the new leaves.")
        from_uri.side_effect = lambda *, file_uri, mime_type: file_uri
        uploaded_docs = [
            {
                "filename": "Chili Leaf Curl Complex.pdf",
                "uri": "https://example.test/chilli.pdf",
                "mime_type": "application/pdf",
            },
            {
                "filename": "Pesticide Management in Sri Lanka.pdf",
                "uri": "https://example.test/pesticides.pdf",
                "mime_type": "application/pdf",
            },
            {
                "filename": "Rice Blast Disease.pdf",
                "uri": "https://example.test/rice.pdf",
                "mime_type": "application/pdf",
            },
            {
                "filename": "Tea Blister Blight.pdf",
                "uri": "https://example.test/tea.pdf",
                "mime_type": "application/pdf",
            },
        ]

        ask_chili_disease_advice(
            client,
            lang_code="en",
            uploaded_docs=uploaded_docs,
            predicted_class="Curl",
            confidence=0.845,
            uncertain=False,
        )

        self.assertEqual(
            from_uri.call_args_list,
            [
                call(
                    file_uri="https://example.test/chilli.pdf",
                    mime_type="application/pdf",
                ),
                call(
                    file_uri="https://example.test/pesticides.pdf",
                    mime_type="application/pdf",
                ),
            ],
        )


if __name__ == "__main__":
    unittest.main()

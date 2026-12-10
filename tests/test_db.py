import sqlite3
import tempfile
import unittest
from pathlib import Path

from db import add_message, create_conversation, create_user, init_db, update_message_tts


class UpdateMessageTtsTests(unittest.TestCase):
    def test_saves_audio_after_assistant_text_was_persisted(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "hela_govi.db"
            init_db(db_path)
            user = create_user(
                full_name="Farmer",
                identifier="farmer@example.test",
                password="secret123",
                db_path=db_path,
            )
            conversation_id = create_conversation(
                user_id=user["id"],
                title="Leaf disease",
                crop_key="chilli",
                lang_code="si",
                db_path=db_path,
            )
            message_id = add_message(
                conversation_id=conversation_id,
                role="assistant",
                text="Check the leaves.",
                db_path=db_path,
            )

            updated = update_message_tts(
                message_id,
                tts_bytes=b"RIFFaudio",
                tts_error=None,
                db_path=db_path,
            )

            self.assertTrue(updated)
            connection = sqlite3.connect(db_path)
            try:
                row = connection.execute(
                    "SELECT text, tts_bytes, tts_error FROM messages WHERE id = ?",
                    (message_id,),
                ).fetchone()
            finally:
                connection.close()
            self.assertEqual(row, ("Check the leaves.", b"RIFFaudio", None))


if __name__ == "__main__":
    unittest.main()

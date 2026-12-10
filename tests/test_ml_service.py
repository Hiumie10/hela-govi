import io
import unittest

import numpy as np
from PIL import Image

from ml_service import ChiliModelError, _preprocess_image, predict_chili_condition


def _encoded_image(color: tuple[int, int, int]) -> bytes:
    image = Image.new("RGB", (48, 36), color)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class ChiliModelTests(unittest.TestCase):
    def test_preprocessing_preserves_rgb_float32_values_without_normalizing(self):
        tensor = _preprocess_image(_encoded_image((18, 127, 245)))

        self.assertEqual(tensor.shape, (1, 224, 224, 3))
        self.assertEqual(tensor.dtype, np.float32)
        np.testing.assert_array_equal(tensor[0, 100, 100], [18.0, 127.0, 245.0])

    def test_rejects_an_invalid_image(self):
        with self.assertRaisesRegex(ChiliModelError, "Could not read"):
            _preprocess_image(b"not an image")

    def test_runs_the_supplied_model_and_returns_a_labeled_confidence(self):
        prediction = predict_chili_condition(_encoded_image((80, 120, 45)))

        self.assertIn(
            prediction.label,
            {"Curl", "Healthy", "Spot", "Whitefly", "Yellowish"},
        )
        self.assertGreaterEqual(prediction.confidence, 0.0)
        self.assertLessEqual(prediction.confidence, 1.0)
        self.assertGreaterEqual(prediction.margin, 0.0)
        self.assertIsInstance(prediction.uncertain, bool)


if __name__ == "__main__":
    unittest.main()

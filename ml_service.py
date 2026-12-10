"""On-device chilli leaf classification with the Hela Govi LiteRT model."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import threading
from typing import Any

import numpy as np
from PIL import Image, UnidentifiedImageError

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "chili_model.tflite"
LABELS_PATH = BASE_DIR / "labels" / "labels.txt"
IMAGE_SIZE = 224
LOW_CONFIDENCE_THRESHOLD = 0.60
LOW_MARGIN_THRESHOLD = 0.10

_INTERPRETER_LOCK = threading.Lock()


class ChiliModelError(RuntimeError):
    """Raised when the model, labels, image, or inference output is invalid."""


@dataclass(frozen=True)
class ChiliPrediction:
    label: str
    confidence: float
    margin: float
    uncertain: bool


@lru_cache(maxsize=1)
def _read_labels() -> tuple[str, ...]:
    if not LABELS_PATH.is_file():
        raise ChiliModelError(f"Chilli model labels file not found: {LABELS_PATH}")
    labels = tuple(
        line.strip()
        for line in LABELS_PATH.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    )
    if not labels:
        raise ChiliModelError(f"Chilli model labels file is empty: {LABELS_PATH}")
    return labels


@lru_cache(maxsize=1)
def _load_interpreter() -> tuple[Any, dict[str, Any], dict[str, Any]]:
    if not MODEL_PATH.is_file():
        raise ChiliModelError(f"Chilli LiteRT model file not found: {MODEL_PATH}")

    try:
        from ai_edge_litert.interpreter import Interpreter
    except ImportError as exc:
        raise ChiliModelError(
            "LiteRT is not installed. Install project dependencies with "
            "`python -m pip install -r requirements.txt`."
        ) from exc

    try:
        interpreter = Interpreter(model_path=str(MODEL_PATH), num_threads=2)
        interpreter.allocate_tensors()
        input_details = interpreter.get_input_details()
        output_details = interpreter.get_output_details()
    except (OSError, RuntimeError, ValueError) as exc:
        raise ChiliModelError(f"Could not load the chilli LiteRT model: {exc}") from exc

    if len(input_details) != 1 or len(output_details) != 1:
        raise ChiliModelError("The chilli model must have exactly one input and one output tensor.")

    input_detail = input_details[0]
    output_detail = output_details[0]
    expected_shape = (1, IMAGE_SIZE, IMAGE_SIZE, 3)
    if tuple(int(dimension) for dimension in input_detail["shape"]) != expected_shape:
        raise ChiliModelError(
            f"Unexpected chilli model input shape: {input_detail['shape']}."
        )
    if input_detail["dtype"] != np.float32:
        raise ChiliModelError(
            f"Expected float32 chilli model input, got {input_detail['dtype']}."
        )
    if output_detail["dtype"] != np.float32:
        raise ChiliModelError(
            f"Expected float32 chilli model output, got {output_detail['dtype']}."
        )
    if tuple(int(dimension) for dimension in output_detail["shape"])[-1] != len(_read_labels()):
        raise ChiliModelError(
            "The number of chilli model output classes does not match labels.txt."
        )
    return interpreter, input_detail, output_detail


def _preprocess_image(image_bytes: bytes) -> np.ndarray:
    if not image_bytes:
        raise ChiliModelError("The uploaded chilli image is empty.")
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            rgb_image = image.convert("RGB")
            resized_image = rgb_image.resize(
                (IMAGE_SIZE, IMAGE_SIZE),
                Image.Resampling.BILINEAR,
            )
            image_array = np.asarray(resized_image, dtype=np.float32)
    except (OSError, UnidentifiedImageError, ValueError) as exc:
        raise ChiliModelError(f"Could not read the uploaded chilli image: {exc}") from exc

    if image_array.shape != (IMAGE_SIZE, IMAGE_SIZE, 3):
        raise ChiliModelError(f"Unexpected preprocessed image shape: {image_array.shape}.")
    return np.expand_dims(image_array, axis=0)


def predict_chili_condition(image_bytes: bytes) -> ChiliPrediction:
    """Classify a chilli image using RGB float32 pixels in the original 0–255 range."""
    model_input = _preprocess_image(image_bytes)
    interpreter, input_detail, output_detail = _load_interpreter()

    try:
        with _INTERPRETER_LOCK:
            interpreter.set_tensor(input_detail["index"], model_input)
            interpreter.invoke()
            raw_scores = interpreter.get_tensor(output_detail["index"])
    except (RuntimeError, ValueError) as exc:
        raise ChiliModelError(f"Chilli model inference failed: {exc}") from exc

    scores = np.asarray(raw_scores, dtype=np.float32).reshape(-1)
    if scores.size != len(_read_labels()) or not np.isfinite(scores).all():
        raise ChiliModelError("Chilli model returned an invalid score vector.")
    if np.any(scores < 0) or np.any(scores > 1) or not np.isclose(
        float(scores.sum()),
        1.0,
        atol=0.01,
    ):
        raise ChiliModelError("Chilli model output is not a normalized probability vector.")

    top_indices = np.argsort(scores)
    best_index = int(top_indices[-1])
    confidence = float(scores[best_index])
    margin = confidence - float(scores[top_indices[-2]]) if scores.size > 1 else confidence
    uncertain = (
        confidence < LOW_CONFIDENCE_THRESHOLD
        or margin < LOW_MARGIN_THRESHOLD
    )
    return ChiliPrediction(
        label=_read_labels()[best_index],
        confidence=confidence,
        margin=margin,
        uncertain=uncertain,
    )

"""Gemini API service using google-genai GenerateContent API and File API."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import time
from typing import Any

from google import genai
from google.genai import errors, types

from i18n import CROPS, LANGUAGES

MODEL_ID = "gemini-3.6-flash"
FALLBACK_MODEL_ID = "gemini-3.5-flash-lite"


def get_client(api_key: str | None = None, *, timeout_ms: int | None = None) -> genai.Client:
    """Create a google-genai client using the provided key or GEMINI_API_KEY env var."""
    cleaned_key = (api_key or "").strip()
    http_options = types.HttpOptions(timeout=timeout_ms) if timeout_ms is not None else None
    if http_options is not None:
        if cleaned_key:
            return genai.Client(api_key=cleaned_key, http_options=http_options)
        return genai.Client(http_options=http_options)
    if cleaned_key:
        return genai.Client(api_key=cleaned_key)
    return genai.Client()


def _generate_content_with_fallback(
    client: genai.Client,
    *,
    contents: list[types.Part],
    config: types.GenerateContentConfig,
) -> Any:
    try:
        return client.models.generate_content(
            model=MODEL_ID,
            contents=contents,
            config=config,
        )
    except errors.ServerError as exc:
        if exc.code != 503:
            raise

    return client.models.generate_content(
        model=FALLBACK_MODEL_ID,
        contents=contents,
        config=config,
    )


def list_local_pdfs(docs_dir: Path) -> list[Path]:
    """Return sorted list of PDF paths inside docs_dir."""
    if not docs_dir.exists() or not docs_dir.is_dir():
        return []
    return sorted(docs_dir.glob("*.pdf"), key=lambda p: p.name.lower())


def _safe_display_name(pdf_path: Path) -> str:
    """Generate a deterministic ASCII display_name for File API deduplication."""
    stat = pdf_path.stat()
    fingerprint = hashlib.sha256(
        f"{pdf_path.name}:{stat.st_size}:{int(stat.st_mtime)}".encode("utf-8")
    ).hexdigest()[:10]
    ascii_stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", pdf_path.stem).strip("_")[:48]
    return f"helagovi_{fingerprint}_{ascii_stem}.pdf"


def _file_state_name(file_obj: Any) -> str:
    """Extract normalized uppercase state name from a Gemini File object."""
    state = getattr(file_obj, "state", None)
    if state is None:
        return ""
    name = getattr(state, "name", None)
    return str(name if name is not None else state).upper()


def _wait_until_active(client: genai.Client, file_obj: Any, timeout_s: float = 60.0) -> Any:
    """Poll client.files.get until an uploaded file is ACTIVE."""
    deadline = time.monotonic() + timeout_s
    current = file_obj
    while True:
        state_name = _file_state_name(current)
        if state_name == "ACTIVE" or state_name == "":
            return current
        if state_name == "FAILED":
            raise RuntimeError(f"Gemini File API processing failed for {getattr(current, 'display_name', current.name)}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out waiting for {current.name} to become ACTIVE (state={state_name}).")
        time.sleep(1.5)
        current = client.files.get(name=current.name)


def ensure_pdfs_uploaded(
    client: genai.Client,
    docs_dir: Path,
    session_cache: dict[str, dict[str, str]] | None = None,
) -> list[dict[str, str]]:
    """Upload all PDFs in docs_dir via Gemini File API, reusing already-active files."""
    pdfs = list_local_pdfs(docs_dir)
    if not pdfs:
        return []

    cache = session_cache if session_cache is not None else {}

    # Inspect remote files once to avoid duplicate uploads across restarts.
    existing_by_display: dict[str, Any] = {}
    try:
        for remote_file in client.files.list():
            disp = getattr(remote_file, "display_name", None)
            if disp and _file_state_name(remote_file) == "ACTIVE":
                existing_by_display[disp] = remote_file
    except Exception:
        # If listing fails transiently, fall back to uploading missing entries.
        existing_by_display = {}

    uploaded_docs: list[dict[str, str]] = []
    for pdf_path in pdfs:
        display_name = _safe_display_name(pdf_path)

        cached = cache.get(display_name)
        if cached and cached.get("uri"):
            uploaded_docs.append(cached)
            continue

        remote_match = existing_by_display.get(display_name)
        if remote_match is not None:
            record = {
                "filename": pdf_path.name,
                "display_name": display_name,
                "name": remote_match.name,
                "uri": remote_match.uri,
                "mime_type": getattr(remote_match, "mime_type", None) or "application/pdf",
            }
            cache[display_name] = record
            uploaded_docs.append(record)
            continue

        # Open binary stream to avoid Windows Unicode path issues during upload.
        with pdf_path.open("rb") as f_stream:
            uploaded = client.files.upload(
                file=f_stream,
                config={
                    "mime_type": "application/pdf",
                    "display_name": display_name,
                },
            )
        active_file = _wait_until_active(client, uploaded)
        record = {
            "filename": pdf_path.name,
            "display_name": display_name,
            "name": active_file.name,
            "uri": active_file.uri,
            "mime_type": getattr(active_file, "mime_type", None) or "application/pdf",
        }
        cache[display_name] = record
        uploaded_docs.append(record)

    return uploaded_docs


def _select_relevant_docs(
    uploaded_docs: list[dict[str, str]],
    crop_key: str,
) -> list[dict[str, str]]:
    crop_terms = {
        "paddy": ("paddy", "rice"),
        "chilli": ("chilli", "chili"),
        "tea": ("tea", "blister blight"),
    }.get(crop_key)
    if crop_terms is None:
        return uploaded_docs

    relevant_terms = (*crop_terms, "pesticide")
    selected_docs = [
        doc
        for doc in uploaded_docs
        if any(
            term in doc.get("filename", "").casefold()
            for term in relevant_terms
        )
    ]
    return selected_docs or uploaded_docs


def build_system_instruction(lang_code: str, crop_key: str) -> str:
    """Build crop- and language-specific system instructions grounded in DOA/TRI manuals."""
    lang_info = LANGUAGES.get(lang_code, LANGUAGES["en"])
    crop_info = CROPS.get(crop_key, CROPS["paddy"])
    crop_name = crop_info["en"]

    return (
        "You are Hela Govi (හෙළ ගොවි / ஹெல கொவி), a practical, warm, and trustworthy "
        "agricultural advisor helping Sri Lankan farmers.\n\n"
        f"Current farmer context:\n"
        f"- Selected crop: {crop_name}\n"
        f"- Response language: {lang_info['llm_name']}\n\n"
        "Instructions:\n"
        "1. Base your diagnosis, management steps, and pesticide recommendations strictly on the "
        "attached Sri Lanka Department of Agriculture (DOA) and Tea Research Institute (TRI) PDF manuals.\n"
        "2. Respond ONLY in " + lang_info["llm_name"] + ". Use short, clear sentences suitable for "
        "spoken audio playback so a farmer can easily listen and follow along. Avoid heavy markdown "
        "formatting or long tables.\n"
        "3. If a crop leaf image is provided, describe the visible symptoms briefly, state the most "
        "likely disease or pest problem for the selected crop, and give clear step-by-step field actions.\n"
        "4. If a farmer voice recording is provided, listen carefully to what the farmer says (in Sinhala, "
        "Tamil, or English) and answer their spoken question directly.\n"
        "5. If the farmer sends a general message like 'I have a problem', ask gentle, practical "
        "clarifying questions about leaf symptoms, crop stage, or invite them to share a photo/voice note "
        "while mentioning common issues for the selected crop from the manuals.\n"
        "6. Whenever recommending chemical control, follow the Sri Lanka DOA Registrar of Pesticides "
        "guidance in the manuals (safety gear, pre-harvest interval, and consulting the local "
        "Agriculture Instructor / AI officer if unsure).\n"
        "7. If the photo is unclear or the issue is not covered in the manuals, honestly say so and "
        "advise what clearer photo or details to share or to contact the local DOA Agriculture Instructor."
    )


def ask_hela_govi(
    client: genai.Client,
    *,
    lang_code: str,
    crop_key: str,
    uploaded_docs: list[dict[str, str]],
    user_text: str = "",
    image_bytes: bytes | None = None,
    image_mime_type: str = "image/jpeg",
    audio_bytes: bytes | None = None,
    audio_mime_type: str = "audio/wav",
    conversation_history: list[dict[str, str]] | None = None,
) -> tuple[str, str | None]:
    """Send a multimodal farmer question and attached manuals to Gemini."""
    system_instruction = build_system_instruction(lang_code, crop_key)

    parts: list[types.Part] = []
    for doc in _select_relevant_docs(uploaded_docs, crop_key):
        parts.append(
            types.Part.from_uri(
                file_uri=doc["uri"],
                mime_type=doc["mime_type"],
            )
        )
    if image_bytes:
        parts.append(types.Part.from_bytes(data=image_bytes, mime_type=image_mime_type))
    if audio_bytes:
        parts.append(types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime_type))

    prompt_parts = []
    if conversation_history:
        recent_history = conversation_history[-12:]
        history_lines = []
        for message in recent_history:
            text = message.get("text", "").strip()
            if text:
                speaker = "Farmer" if message.get("role") == "user" else "Advisor"
                history_lines.append(f"{speaker}: {text}")
        if history_lines:
            prompt_parts.append("Recent conversation:\n" + "\n".join(history_lines))

    crop_name = CROPS.get(crop_key, CROPS["paddy"])["en"]
    prompt_parts.append(f"Selected crop: {crop_name}.")
    if user_text.strip():
        prompt_parts.append(f"Farmer's message: {user_text.strip()}")
    elif image_bytes and audio_bytes:
        prompt_parts.append(
            "The farmer uploaded a crop leaf photo and recorded a voice question. "
            "Please examine both using the Sri Lanka DOA manuals and reply."
        )
    elif audio_bytes:
        prompt_parts.append(
            "The farmer recorded a voice question. Please listen and reply using the Sri Lanka DOA manuals."
        )
    elif image_bytes:
        prompt_parts.append(
            "The farmer uploaded a crop leaf photo. Please diagnose any visible disease or pest "
            "using the Sri Lanka DOA manuals and give practical advice."
        )

    parts.append(types.Part.from_text(text=" ".join(prompt_parts)))
    response = _generate_content_with_fallback(
        client,
        contents=parts,
        config=types.GenerateContentConfig(system_instruction=system_instruction),
    )

    reply_text = (response.text or "").strip()
    if not reply_text:
        reply_text = "No response text was returned by the model. Please try again."
    return reply_text, None


def ask_chili_disease_advice(
    client: genai.Client,
    *,
    lang_code: str,
    uploaded_docs: list[dict[str, str]],
    predicted_class: str,
    confidence: float,
    uncertain: bool,
    user_text: str = "",
    conversation_history: list[dict[str, str]] | None = None,
) -> tuple[str, str | None]:
    """Ask Gemini for manual-grounded chilli advice based on the LiteRT prediction."""
    if not 0.0 <= confidence <= 1.0:
        raise ValueError("Chilli prediction confidence must be between 0 and 1.")

    lang_info = LANGUAGES.get(lang_code, LANGUAGES["en"])
    system_instruction = (
        "You are Hela Govi, a practical agricultural advisor for Sri Lankan chilli farmers. "
        f"Respond only in {lang_info['llm_name']}, using short, simple, farmer-friendly language. "
        "Use the attached Sri Lanka Department of Agriculture and Tea Research Institute documents "
        "as the factual source for symptoms, causes, treatment, management, and prevention. "
        "Do not invent disease facts, pesticide names, doses, or treatment claims. If the documents "
        "do not support a requested detail, say that reliable information is not available in the "
        "provided references and recommend checking with a local Agriculture Instructor. "
        "The classifier label is a model suggestion, not a confirmed diagnosis. The displayed "
        "confidence is an uncalibrated model score, not a guarantee. Never present it as certainty. "
        "When instructed that the result is uncertain, clearly say expert verification is needed. "
        "Cover: what the predicted condition means, common symptoms, possible causes, recommended "
        "management or treatment, prevention, and practical next steps for a Sri Lankan farmer. "
        "For a Healthy prediction, do not claim the plant is certainly disease-free; advise monitoring."
    )

    parts: list[types.Part] = [
        types.Part.from_uri(file_uri=doc["uri"], mime_type=doc["mime_type"])
        for doc in _select_relevant_docs(uploaded_docs, "chilli")
    ]
    prompt_lines = [
        "The farmer selected chilli.",
        f"LiteRT classifier prediction: {predicted_class}.",
        f"Model confidence score: {confidence:.1%} (uncalibrated).",
        f"Treat this result as uncertain: {'yes' if uncertain else 'no'}.",
    ]
    if conversation_history:
        history_lines = []
        for message in conversation_history[-12:]:
            text = message.get("text", "").strip()
            if text:
                speaker = "Farmer" if message.get("role") == "user" else "Advisor"
                history_lines.append(f"{speaker}: {text}")
        if history_lines:
            prompt_lines.append("Recent conversation:\n" + "\n".join(history_lines))
    if user_text.strip():
        prompt_lines.append(f"Farmer's question: {user_text.strip()}")
    else:
        prompt_lines.append(
            "Explain the predicted chilli leaf condition and give the requested practical guidance."
        )
    parts.append(types.Part.from_text(text="\n".join(prompt_lines)))

    response = _generate_content_with_fallback(
        client,
        contents=parts,
        config=types.GenerateContentConfig(system_instruction=system_instruction),
    )
    reply_text = (response.text or "").strip()
    if not reply_text:
        raise RuntimeError("Gemini returned no advice for the chilli model prediction.")
    return reply_text, None

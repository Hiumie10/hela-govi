"""Hela Govi — Sri Lankan Farmer Crop Disease & Advisory Streamlit App."""

from __future__ import annotations

import base64
import hashlib
import html
import mimetypes
import os
from pathlib import Path

from dotenv import load_dotenv
import streamlit as st

from gemini_service import (
    ask_hela_govi,
    ensure_pdfs_uploaded,
    get_client,
)
from i18n import CROPS, LANGUAGES, get_text
from tts_service import synthesize_speech

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
LOGO_CANDIDATES = (
    BASE_DIR / "assets" / "logo.png",
    BASE_DIR / "assets" / "logo.jpg",
    BASE_DIR / "assets" / "logo.jpeg",
    BASE_DIR / "assets" / "logo.webp",
    BASE_DIR / "assets" / "logo.svg",
    BASE_DIR / "logo.png",
    BASE_DIR / "logo.jpg",
    BASE_DIR / "logo.webp",
    BASE_DIR / "logo.svg",
)

load_dotenv(BASE_DIR / ".env", override=True)

st.set_page_config(
    page_title="Hela Govi | හෙළ ගොවි | ஹெல கொவி",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Global canvas & typography */
    .stApp {
        background: linear-gradient(180deg, #f4f8f2 0%, #fbfcf9 45%, #f3f7f0 100%);
    }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #edf4ea 0%, #f6faf4 100%);
        border-right: 1px solid #d9e6d3;
    }
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1180px;
    }

    /* Hero banner */
    .hela-hero {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, #134e2a 0%, #1f6f3b 52%, #4c8c2b 100%);
        color: #ffffff;
        padding: 1.4rem 1.75rem;
        border-radius: 20px;
        margin-bottom: 1.25rem;
        box-shadow: 0 12px 28px rgba(19, 78, 42, 0.18);
        display: flex;
        align-items: center;
        gap: 1.25rem;
    }
    .hela-hero::after {
        content: "";
        position: absolute;
        top: -45px;
        right: -45px;
        width: 210px;
        height: 210px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(255, 255, 255, 0.16) 0%, rgba(255, 255, 255, 0) 70%);
        pointer-events: none;
    }
    .hela-logo-slot {
        flex-shrink: 0;
        width: 68px;
        height: 68px;
        border-radius: 18px;
        background: rgba(255, 255, 255, 0.16);
        border: 1.5px dashed rgba(255, 255, 255, 0.48);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 2.1rem;
        backdrop-filter: blur(6px);
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.25);
    }
    .hela-logo-slot.has-img {
        border-style: solid;
        border-color: rgba(255, 255, 255, 0.4);
        background: rgba(255, 255, 255, 0.94);
        padding: 6px;
    }
    .hela-logo-slot img {
        width: 100%;
        height: 100%;
        object-fit: contain;
        border-radius: 12px;
    }
    .hela-hero-body {
        flex: 1;
        min-width: 0;
    }
    .hela-hero h1 {
        margin: 0;
        font-size: 1.8rem;
        font-weight: 750;
        letter-spacing: -0.01em;
        color: #ffffff;
        line-height: 1.25;
    }
    .hela-hero p {
        margin: 0.3rem 0 0.7rem 0;
        font-size: 0.96rem;
        color: #eaf6e4;
        line-height: 1.45;
    }
    .hela-pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .hela-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.26);
        color: #ffffff;
        padding: 0.28rem 0.78rem;
        border-radius: 999px;
        font-size: 0.84rem;
        font-weight: 600;
    }

    /* Sidebar branding & guide */
    .hela-side-brand {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.75rem 0.9rem;
        background: #ffffff;
        border: 1px solid #d7e5d0;
        border-radius: 14px;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(27, 94, 32, 0.06);
    }
    .hela-side-badge {
        width: 42px;
        height: 42px;
        border-radius: 12px;
        background: linear-gradient(135deg, #1b5e20, #43a047);
        color: #ffffff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.35rem;
        flex-shrink: 0;
    }
    .hela-side-badge img {
        width: 100%;
        height: 100%;
        object-fit: contain;
        border-radius: 10px;
        background: #ffffff;
        padding: 3px;
    }
    .hela-side-title {
        font-weight: 700;
        font-size: 1.02rem;
        color: #163d24;
        line-height: 1.2;
    }
    .hela-side-sub {
        font-size: 0.78rem;
        color: #536f5c;
        margin-top: 2px;
    }
    .hela-guide-box {
        background: #ffffff;
        border: 1px solid #d7e5d0;
        border-radius: 14px;
        padding: 0.9rem 1rem;
        margin-top: 0.5rem;
        margin-bottom: 0.75rem;
    }
    .hela-guide-box h4 {
        margin: 0 0 0.55rem 0;
        font-size: 0.92rem;
        color: #1b5e20;
        font-weight: 700;
    }
    .hela-guide-step {
        display: flex;
        align-items: flex-start;
        gap: 0.5rem;
        font-size: 0.84rem;
        color: #2f4635;
        margin-bottom: 0.45rem;
        line-height: 1.4;
    }
    .hela-guide-step:last-child {
        margin-bottom: 0;
    }
    .hela-step-num {
        width: 20px;
        height: 20px;
        border-radius: 50%;
        background: #e1f1da;
        color: #1b5e20;
        font-weight: 700;
        font-size: 0.75rem;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        margin-top: 1px;
    }

    /* Input cards */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff;
        border: 1px solid #dbe7d5 !important;
        border-radius: 18px !important;
        box-shadow: 0 6px 20px rgba(24, 72, 34, 0.06);
        padding: 0.35rem 0.25rem;
    }
    .hela-card-header {
        display: flex;
        align-items: center;
        gap: 0.65rem;
        margin-bottom: 0.25rem;
    }
    .hela-card-icon {
        width: 38px;
        height: 38px;
        border-radius: 11px;
        background: #e8f5e3;
        color: #1b5e20;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 1.2rem;
        flex-shrink: 0;
    }
    .hela-card-title {
        font-size: 1.12rem;
        font-weight: 700;
        color: #163d24;
        margin: 0;
    }
    .hela-card-tip {
        font-size: 0.86rem;
        color: #536b59;
        margin: 0.15rem 0 0.75rem 0;
        line-height: 1.4;
    }
    .hela-cam-note {
        font-size: 0.8rem;
        color: #4f6b56;
        background: #f3f9f0;
        border: 1px solid #dcead5;
        border-radius: 10px;
        padding: 0.45rem 0.75rem;
        margin-top: 0.55rem;
    }

    /* Section divider title */
    .hela-chat-heading {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 1.08rem;
        font-weight: 700;
        color: #163d24;
        margin: 0.5rem 0 0.75rem 0;
    }

    /* Welcome card */
    .hela-welcome-card {
        background: linear-gradient(135deg, #ffffff 0%, #f1f8ee 100%);
        border: 1px solid #d5e5ce;
        border-left: 5px solid #2e7d32;
        border-radius: 16px;
        padding: 1.1rem 1.25rem;
        margin-bottom: 0.85rem;
        box-shadow: 0 4px 14px rgba(27, 94, 32, 0.05);
    }
    .hela-welcome-card h3 {
        margin: 0 0 0.35rem 0;
        font-size: 1.06rem;
        color: #163d24;
    }
    .hela-welcome-card p {
        margin: 0;
        font-size: 0.92rem;
        color: #3d5644;
        line-height: 1.5;
    }

    /* Buttons */
    .stButton > button {
        border-radius: 12px !important;
        font-weight: 600 !important;
        transition: all 0.15s ease;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #1b5e20 0%, #2e7d32 100%) !important;
        border: none !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(27, 94, 32, 0.22);
    }
    .stButton > button[kind="primary"]:hover {
        filter: brightness(1.06);
        transform: translateY(-1px);
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def _find_logo_data_uri() -> str | None:
    """Return a data URI if the user has added a logo file, else None."""
    for path in LOGO_CANDIDATES:
        if path.is_file():
            mime, _ = mimetypes.guess_type(path.name)
            mime = mime or "image/png"
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{encoded}"
    return None


def _init_state() -> None:
    defaults = {
        "lang_code": "si",
        "crop_key": "paddy",
        "leaf_mode": "upload",  # Default to upload so the camera stays OFF at startup.
        "messages": [],
        "interaction_id": None,
        "uploaded_files_cache": {},
        "synced_docs": [],
        "last_sent_audio_hash": None,
        "last_sent_image_hash": None,
        "photo_cleared_hash": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _bytes_hash(data: bytes | None) -> str | None:
    if not data:
        return None
    return hashlib.sha256(data).hexdigest()


def _detect_mime(uploaded_file, fallback: str) -> str:
    mime = getattr(uploaded_file, "type", None)
    if mime:
        return mime
    name = getattr(uploaded_file, "name", "")
    guessed, _ = mimetypes.guess_type(name)
    return guessed or fallback


def _reset_chat() -> None:
    st.session_state.messages = []
    st.session_state.interaction_id = None
    st.session_state.last_sent_audio_hash = None
    st.session_state.last_sent_image_hash = None


def _ensure_manuals_synced(api_key: str) -> list[dict[str, str]]:
    if st.session_state.synced_docs:
        return st.session_state.synced_docs
    client = get_client(api_key)
    docs = ensure_pdfs_uploaded(client, DOCS_DIR, st.session_state.uploaded_files_cache)
    st.session_state.synced_docs = docs
    return docs


def _submit_turn(
    *,
    api_key: str,
    lang_code: str,
    crop_key: str,
    user_text: str,
    image_bytes: bytes | None,
    image_mime: str,
    audio_bytes: bytes | None,
    audio_mime: str,
) -> None:
    if not api_key.strip():
        st.error(get_text(lang_code, "api_key_missing"))
        return

    if not user_text.strip() and not image_bytes and not audio_bytes:
        st.warning(get_text(lang_code, "need_input_warning"))
        return

    display_text = user_text.strip()
    if not display_text:
        labels = []
        if image_bytes:
            labels.append(get_text(lang_code, "photo_only_label"))
        if audio_bytes:
            labels.append(get_text(lang_code, "voice_only_label"))
        display_text = " ".join(labels)

    user_msg = {
        "role": "user",
        "text": display_text,
        "image_bytes": image_bytes,
        "audio_bytes": audio_bytes,
        "audio_mime": audio_mime,
    }
    st.session_state.messages.append(user_msg)

    with st.spinner(get_text(lang_code, "analyzing")):
        try:
            docs = _ensure_manuals_synced(api_key)
            client = get_client(api_key)
            reply_text, new_interaction_id = ask_hela_govi(
                client,
                lang_code=lang_code,
                crop_key=crop_key,
                uploaded_docs=docs,
                user_text=user_text,
                image_bytes=image_bytes,
                image_mime_type=image_mime,
                audio_bytes=audio_bytes,
                audio_mime_type=audio_mime,
                previous_interaction_id=st.session_state.interaction_id,
            )
            st.session_state.interaction_id = new_interaction_id
        except Exception as exc:
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "text": f"Error: {exc}",
                    "tts_bytes": None,
                    "tts_error": None,
                }
            )
            return

    tts_bytes = None
    tts_error = None
    try:
        tts_bytes = synthesize_speech(reply_text, lang_code)
    except Exception as exc:
        tts_error = str(exc)

    st.session_state.messages.append(
        {
            "role": "assistant",
            "text": reply_text,
            "tts_bytes": tts_bytes,
            "tts_error": tts_error,
        }
    )

    if audio_bytes:
        st.session_state.last_sent_audio_hash = _bytes_hash(audio_bytes)
    if image_bytes:
        st.session_state.last_sent_image_hash = _bytes_hash(image_bytes)


_init_state()
effective_api_key = os.getenv("GEMINI_API_KEY", "").strip()
logo_data_uri = _find_logo_data_uri()

# --- Sidebar: Language, Crop, Quick Guide & New Chat ---
with st.sidebar:
    side_badge_html = (
        f'<img src="{logo_data_uri}" alt="Hela Govi Logo" />'
        if logo_data_uri
        else "🌾"
    )
    st.markdown(
        f"""
        <div class="hela-side-brand">
            <div class="hela-side-badge">{side_badge_html}</div>
            <div>
                <div class="hela-side-title">Hela Govi</div>
                <div class="hela-side-sub">හෙළ ගොවි • ஹெல கொவி</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    lang_keys = list(LANGUAGES.keys())
    selected_lang = st.selectbox(
        get_text(st.session_state.lang_code, "language_label"),
        options=lang_keys,
        index=lang_keys.index(st.session_state.lang_code),
        format_func=lambda k: LANGUAGES[k]["label"],
    )
    if selected_lang != st.session_state.lang_code:
        st.session_state.lang_code = selected_lang
        st.rerun()

    lang_code = st.session_state.lang_code
    st.subheader(get_text(lang_code, "sidebar_settings"))

    crop_keys = list(CROPS.keys())
    selected_crop = st.selectbox(
        get_text(lang_code, "crop_label"),
        options=crop_keys,
        index=crop_keys.index(st.session_state.crop_key),
        format_func=lambda k: f"{CROPS[k]['icon']} {CROPS[k][lang_code]}",
    )
    st.session_state.crop_key = selected_crop

    guide_steps = get_text(lang_code, "guide_steps")
    steps_html = "".join(
        f'<div class="hela-guide-step"><span class="hela-step-num">{idx}</span><span>{html.escape(step)}</span></div>'
        for idx, step in enumerate(guide_steps, start=1)
    )
    st.markdown(
        f"""
        <div class="hela-guide-box">
            <h4>🌱 {html.escape(get_text(lang_code, 'guide_title'))}</h4>
            {steps_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(f"🔄 {get_text(lang_code, 'new_chat_btn')}", use_container_width=True):
        _reset_chat()
        st.rerun()


# --- Main Hero Banner with Logo Placeholder ---
lang_code = st.session_state.lang_code
crop_key = st.session_state.crop_key
crop_display = f"{CROPS[crop_key]['icon']} {CROPS[crop_key][lang_code]}"
lang_badge = LANGUAGES[lang_code]["short_label"]

if logo_data_uri:
    hero_logo_html = (
        f'<div class="hela-logo-slot has-img"><img src="{logo_data_uri}" alt="Hela Govi Logo" /></div>'
    )
else:
    hero_logo_html = '<div class="hela-logo-slot" title="App Logo">🌾</div>'

st.markdown(
    f"""
    <div class="hela-hero">
        {hero_logo_html}
        <div class="hela-hero-body">
            <h1>{html.escape(get_text(lang_code, 'app_title'))}</h1>
            <p>{html.escape(get_text(lang_code, 'app_subtitle'))}</p>
            <div class="hela-pill-row">
                <span class="hela-pill">{html.escape(crop_display)}</span>
                <span class="hela-pill">🗣️ {html.escape(lang_badge)}</span>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not effective_api_key:
    st.warning(get_text(lang_code, "api_key_missing"))

# --- Multimodal Input Section: Upload or Scan Leaf + Voice Recorder ---
col_photo, col_voice = st.columns(2, gap="large")

active_image_bytes: bytes | None = None
active_image_mime = "image/jpeg"

with col_photo:
    with st.container(border=True):
        st.markdown(
            f"""
            <div class="hela-card-header">
                <div class="hela-card-icon">📷</div>
                <div class="hela-card-title">{html.escape(get_text(lang_code, 'leaf_section'))}</div>
            </div>
            <p class="hela-card-tip">{html.escape(get_text(lang_code, 'leaf_tip'))}</p>
            """,
            unsafe_allow_html=True,
        )

        mode_col_up, mode_col_cam = st.columns(2)
        with mode_col_up:
            if st.button(
                f"🖼️ {get_text(lang_code, 'tab_upload')}",
                key="mode_upload_btn",
                type="primary" if st.session_state.leaf_mode == "upload" else "secondary",
                use_container_width=True,
            ):
                if st.session_state.leaf_mode != "upload":
                    st.session_state.leaf_mode = "upload"
                    st.rerun()
        with mode_col_cam:
            if st.button(
                f"📸 {get_text(lang_code, 'tab_camera')}",
                key="mode_camera_btn",
                type="primary" if st.session_state.leaf_mode == "camera" else "secondary",
                use_container_width=True,
            ):
                if st.session_state.leaf_mode != "camera":
                    st.session_state.leaf_mode = "camera"
                    st.rerun()

        uploaded_img = None
        camera_img = None

        # Only mount st.camera_input when the user explicitly selects camera mode.
        if st.session_state.leaf_mode == "camera":
            camera_img = st.camera_input(
                get_text(lang_code, "camera_label"),
                key="leaf_camera_input",
            )
        else:
            uploaded_img = st.file_uploader(
                get_text(lang_code, "upload_label"),
                type=["jpg", "jpeg", "png", "webp"],
                key="leaf_file_uploader",
            )
            st.markdown(
                f'<div class="hela-cam-note">🔒 {html.escape(get_text(lang_code, "camera_hint"))}</div>',
                unsafe_allow_html=True,
            )

        chosen_img = camera_img if camera_img is not None else uploaded_img
        if chosen_img is None:
            st.session_state.photo_cleared_hash = None
        else:
            raw_img_bytes = chosen_img.getvalue()
            img_hash = _bytes_hash(raw_img_bytes)
            if img_hash != st.session_state.photo_cleared_hash:
                active_image_bytes = raw_img_bytes
                active_image_mime = _detect_mime(chosen_img, "image/jpeg")
                st.image(active_image_bytes, use_container_width=True)
                st.success(get_text(lang_code, "photo_ready"))
                if st.button(f"🗑️ {get_text(lang_code, 'clear_photo')}", key="clear_photo_btn"):
                    st.session_state.photo_cleared_hash = img_hash
                    st.rerun()

active_audio_bytes: bytes | None = None
active_audio_mime = "audio/wav"

with col_voice:
    with st.container(border=True):
        st.markdown(
            f"""
            <div class="hela-card-header">
                <div class="hela-card-icon">🎙️</div>
                <div class="hela-card-title">{html.escape(get_text(lang_code, 'voice_section'))}</div>
            </div>
            <p class="hela-card-tip">{html.escape(get_text(lang_code, 'voice_tip'))}</p>
            """,
            unsafe_allow_html=True,
        )
        recorded_audio = st.audio_input(
            get_text(lang_code, "voice_label"),
            key="farmer_voice_input",
        )
        if recorded_audio is not None:
            active_audio_bytes = recorded_audio.getvalue()
            active_audio_mime = _detect_mime(recorded_audio, "audio/wav")
            st.success(get_text(lang_code, "voice_ready"))

        st.write("")
        send_media_clicked = st.button(
            f"🌿 {get_text(lang_code, 'send_media_btn')}",
            type="primary",
            use_container_width=True,
            disabled=(active_image_bytes is None and active_audio_bytes is None),
        )

if send_media_clicked:
    _submit_turn(
        api_key=effective_api_key,
        lang_code=lang_code,
        crop_key=crop_key,
        user_text="",
        image_bytes=active_image_bytes,
        image_mime=active_image_mime,
        audio_bytes=active_audio_bytes,
        audio_mime=active_audio_mime,
    )
    st.rerun()

# --- Chatbot Mode ---
st.markdown(
    f'<div class="hela-chat-heading">💬 {html.escape(get_text(lang_code, "chat_section_title"))}</div>',
    unsafe_allow_html=True,
)

if not st.session_state.messages:
    st.markdown(
        f"""
        <div class="hela-welcome-card">
            <h3>🌾 {html.escape(get_text(lang_code, 'welcome_title'))}</h3>
            <p>{html.escape(get_text(lang_code, 'welcome_body'))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    quick_prompts = get_text(lang_code, "quick_prompts")
    chip_cols = st.columns(len(quick_prompts))
    for idx, prompt_text in enumerate(quick_prompts):
        with chip_cols[idx]:
            if st.button(f"✨ {prompt_text}", key=f"quick_prompt_{idx}", use_container_width=True):
                img_to_send = (
                    active_image_bytes
                    if _bytes_hash(active_image_bytes) != st.session_state.last_sent_image_hash
                    else None
                )
                aud_to_send = (
                    active_audio_bytes
                    if _bytes_hash(active_audio_bytes) != st.session_state.last_sent_audio_hash
                    else None
                )
                _submit_turn(
                    api_key=effective_api_key,
                    lang_code=lang_code,
                    crop_key=crop_key,
                    user_text=prompt_text,
                    image_bytes=img_to_send,
                    image_mime=active_image_mime,
                    audio_bytes=aud_to_send,
                    audio_mime=active_audio_mime,
                )
                st.rerun()

for msg in st.session_state.messages:
    avatar = "🧑‍🌾" if msg["role"] == "user" else "🌾"
    with st.chat_message(msg["role"], avatar=avatar):
        if msg["role"] == "user":
            if msg.get("image_bytes"):
                st.image(msg["image_bytes"], width=240)
            if msg.get("audio_bytes"):
                st.audio(msg["audio_bytes"], format=msg.get("audio_mime", "audio/wav"))
            if msg.get("text"):
                st.write(msg["text"])
        else:
            st.write(msg["text"])
            if msg.get("tts_bytes"):
                st.caption(f"🔊 {get_text(lang_code, 'tts_caption')}")
                st.audio(msg["tts_bytes"], format="audio/mp3")
            elif msg.get("tts_error"):
                st.warning(get_text(lang_code, "tts_error").format(err=msg["tts_error"]))

chat_prompt = st.chat_input(get_text(lang_code, "chat_placeholder"))
if chat_prompt:
    img_to_send = (
        active_image_bytes
        if _bytes_hash(active_image_bytes) != st.session_state.last_sent_image_hash
        else None
    )
    aud_to_send = (
        active_audio_bytes
        if _bytes_hash(active_audio_bytes) != st.session_state.last_sent_audio_hash
        else None
    )
    _submit_turn(
        api_key=effective_api_key,
        lang_code=lang_code,
        crop_key=crop_key,
        user_text=chat_prompt,
        image_bytes=img_to_send,
        image_mime=active_image_mime,
        audio_bytes=aud_to_send,
        audio_mime=active_audio_mime,
    )
    st.rerun()

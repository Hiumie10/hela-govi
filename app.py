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

from db import (
    add_message,
    authenticate_user,
    create_conversation,
    create_user,
    delete_conversation,
    get_conversation_messages,
    init_db,
    list_conversations,
    update_conversation_interaction,
    update_user_preferences,
)
from gemini_service import (
    ask_hela_govi,
    ensure_pdfs_uploaded,
    get_client,
)
from i18n import CROPS, LANGUAGES, get_text
from stt_service import transcribe_speech
from tts_service import synthesize_speech

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
AUTH_BG_PATH = BASE_DIR / "assets" / "auth_bg.jpg"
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
init_db()

st.set_page_config(
    page_title="Hela Govi | හෙළ ගොවි | ஹெல கொவி",
    page_icon=":material/agriculture:",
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

    /* Sidebar branding, account & guide */
    .hela-side-brand {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.75rem 0.9rem;
        background: #ffffff;
        border: 1px solid #d7e5d0;
        border-radius: 14px;
        margin-bottom: 0.85rem;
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
    .hela-account-box {
        background: #ffffff;
        border: 1px solid #d7e5d0;
        border-radius: 14px;
        padding: 0.75rem 0.9rem;
        margin-bottom: 0.8rem;
    }
    .hela-account-box.guest {
        background: #fffdf4;
        border-color: #eadca6;
    }
    .hela-account-label {
        font-size: 0.75rem;
        color: #5b7261;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        font-weight: 700;
    }
    .hela-account-name {
        font-size: 0.96rem;
        font-weight: 700;
        color: #163d24;
        margin-top: 2px;
    }
    .hela-account-note {
        font-size: 0.8rem;
        color: #715e1c;
        margin-top: 3px;
        line-height: 1.35;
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

    /* Input & auth cards */
    .st-key-leaf_card,
    .st-key-voice_card {
        background: #ffffff !important;
        border: 1px solid #dbe7d5 !important;
        border-radius: 18px !important;
        box-shadow: 0 6px 20px rgba(24, 72, 34, 0.06) !important;
        padding: 0.45rem 0.45rem;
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

    /* Guest option card on auth page */
    .hela-guest-panel {
        background: linear-gradient(135deg, #f9fcf7 0%, #eef6ea 100%);
        border: 1px solid #cfe0c8;
        border-radius: 16px;
        padding: 1.15rem 1.25rem;
        margin-bottom: 0.85rem;
    }
    .hela-guest-panel h3 {
        margin: 0 0 0.4rem 0;
        font-size: 1.08rem;
        color: #163d24;
    }
    .hela-guest-panel p {
        margin: 0;
        font-size: 0.9rem;
        color: #3d5644;
        line-height: 1.5;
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


@st.cache_data(show_spinner=False)
def _load_auth_bg_data_uri() -> str | None:
    """Return a cached base64 data URI for the farm/paddy auth background."""
    if not AUTH_BG_PATH.is_file():
        return None
    encoded = base64.b64encode(AUTH_BG_PATH.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _init_state() -> None:
    defaults = {
        "auth_status": "landing",  # "landing" | "guest" | "authenticated"
        "current_user": None,
        "active_conversation_id": None,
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
        "voice_transcript": None,
        "voice_transcript_key": None,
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
    st.session_state.active_conversation_id = None
    st.session_state.last_sent_audio_hash = None
    st.session_state.last_sent_image_hash = None


def _enter_authenticated_session(user: dict) -> None:
    st.session_state.auth_status = "authenticated"
    st.session_state.current_user = user
    if user.get("preferred_lang") in LANGUAGES:
        st.session_state.lang_code = user["preferred_lang"]
    if user.get("preferred_crop") in CROPS:
        st.session_state.crop_key = user["preferred_crop"]
    _reset_chat()


def _enter_guest_session() -> None:
    st.session_state.auth_status = "guest"
    st.session_state.current_user = None
    _reset_chat()


def _logout_to_landing() -> None:
    st.session_state.auth_status = "landing"
    st.session_state.current_user = None
    _reset_chat()


def _transcribe_recording(
    audio_bytes: bytes,
    lang_code: str,
    api_key: str,
    audio_mime_type: str,
) -> str:
    recording_key = f"{lang_code}:{audio_mime_type}:{_bytes_hash(audio_bytes)}"
    if (
        st.session_state.voice_transcript_key == recording_key
        and st.session_state.voice_transcript is not None
    ):
        return st.session_state.voice_transcript

    transcript = transcribe_speech(
        audio_bytes,
        lang_code,
        api_key=api_key,
        audio_mime_type=audio_mime_type,
    )
    st.session_state.voice_transcript = transcript
    st.session_state.voice_transcript_key = recording_key
    return transcript


def _ensure_manuals_synced(api_key: str) -> list[dict[str, str]]:
    if st.session_state.synced_docs:
        return st.session_state.synced_docs
    client = get_client(api_key, timeout_ms=45_000)
    docs = ensure_pdfs_uploaded(client, DOCS_DIR, st.session_state.uploaded_files_cache)
    st.session_state.synced_docs = docs
    return docs


def _build_conversation_title(user_text: str, crop_key: str, image_bytes: bytes | None, audio_bytes: bytes | None) -> str:
    cleaned = " ".join(user_text.strip().split())
    if cleaned:
        return cleaned[:60]
    crop_name = CROPS.get(crop_key, CROPS["paddy"])["en"]
    if image_bytes and audio_bytes:
        return f"{crop_name} — Photo & Voice"
    if image_bytes:
        return f"{crop_name} — Leaf Photo"
    if audio_bytes:
        return f"{crop_name} — Voice Question"
    return crop_name


def _persist_turn_if_logged_in(
    *,
    crop_key: str,
    lang_code: str,
    user_msg: dict,
    assistant_msg: dict,
    raw_user_text: str,
    interaction_id: str | None,
) -> None:
    """Save chat messages to SQLite only when signed in (never in guest mode)."""
    if st.session_state.auth_status != "authenticated" or not st.session_state.current_user:
        return

    user_id = st.session_state.current_user["id"]
    conv_id = st.session_state.active_conversation_id
    if conv_id is None:
        title = _build_conversation_title(
            raw_user_text,
            crop_key,
            user_msg.get("image_bytes"),
            user_msg.get("audio_bytes"),
        )
        conv_id = create_conversation(
            user_id=user_id,
            title=title,
            crop_key=crop_key,
            lang_code=lang_code,
        )
        st.session_state.active_conversation_id = conv_id

    add_message(
        conversation_id=conv_id,
        role="user",
        text=user_msg.get("text", ""),
        image_bytes=user_msg.get("image_bytes"),
        audio_bytes=user_msg.get("audio_bytes"),
        audio_mime=user_msg.get("audio_mime"),
    )
    add_message(
        conversation_id=conv_id,
        role="assistant",
        text=assistant_msg.get("text", ""),
        tts_bytes=assistant_msg.get("tts_bytes"),
        tts_error=assistant_msg.get("tts_error"),
    )
    if interaction_id:
        update_conversation_interaction(conv_id, interaction_id)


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

    audio_for_model = None
    if audio_bytes:
        try:
            transcript = _transcribe_recording(audio_bytes, lang_code, api_key, audio_mime)
        except Exception as exc:
            st.error(get_text(lang_code, "speech_test_transcribe_error").format(err=exc))
            audio_for_model = audio_bytes
        else:
            user_text = " ".join(part for part in (user_text.strip(), transcript) if part)

    display_text = user_text.strip()
    if not display_text:
        labels = []
        if image_bytes:
            labels.append(get_text(lang_code, "photo_only_label"))
        if audio_bytes:
            labels.append(get_text(lang_code, "voice_only_label"))
        display_text = " ".join(labels)

    conversation_history = [
        {"role": message["role"], "text": message.get("text", "")}
        for message in st.session_state.messages
        if message.get("text")
        and not (
            message["role"] == "assistant"
            and message["text"].startswith("Error:")
        )
    ]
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
            client = get_client(api_key, timeout_ms=45_000)
            reply_text, new_interaction_id = ask_hela_govi(
                client,
                lang_code=lang_code,
                crop_key=crop_key,
                uploaded_docs=docs,
                user_text=user_text,
                image_bytes=image_bytes,
                image_mime_type=image_mime,
                audio_bytes=audio_for_model,
                audio_mime_type=audio_mime,
                conversation_history=conversation_history,
            )
            st.session_state.interaction_id = new_interaction_id
        except Exception as exc:
            assistant_err = {
                "role": "assistant",
                "text": f"Error: {exc}",
                "tts_bytes": None,
                "tts_error": None,
            }
            st.session_state.messages.append(assistant_err)
            return

    tts_bytes = None
    tts_error = None
    try:
        tts_bytes = synthesize_speech(reply_text, lang_code)
    except Exception as exc:
        tts_error = str(exc)

    assistant_msg = {
        "role": "assistant",
        "text": reply_text,
        "tts_bytes": tts_bytes,
        "tts_error": tts_error,
    }
    st.session_state.messages.append(assistant_msg)

    _persist_turn_if_logged_in(
        crop_key=crop_key,
        lang_code=lang_code,
        user_msg=user_msg,
        assistant_msg=assistant_msg,
        raw_user_text=user_text,
        interaction_id=st.session_state.interaction_id,
    )

    if audio_bytes:
        st.session_state.last_sent_audio_hash = _bytes_hash(audio_bytes)
    if image_bytes:
        st.session_state.last_sent_image_hash = _bytes_hash(image_bytes)


def _render_hero_banner(lang_code: str, logo_data_uri: str | None, pills: list[str] | None = None) -> None:
    if logo_data_uri:
        hero_logo_html = (
            f'<div class="hela-logo-slot has-img"><img src="{logo_data_uri}" alt="Hela Govi Logo" /></div>'
        )
    else:
        hero_logo_html = '<div class="hela-logo-slot" title="Hela Govi">HG</div>'

    pills_html = ""
    if pills:
        inner = "".join(f'<span class="hela-pill">{html.escape(p)}</span>' for p in pills)
        pills_html = f'<div class="hela-pill-row">{inner}</div>'

    hero_html = (
        f'<div class="hela-hero">{hero_logo_html}'
        f'<div class="hela-hero-body">'
        f'<h1>{html.escape(get_text(lang_code, "app_title"))}</h1>'
        f'{pills_html}</div></div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)


def _render_auth_page(logo_data_uri: str | None) -> None:
    # Keep the authentication cards visible over the fixed paddy-field background.
    bg_uri = _load_auth_bg_data_uri()
    lang_code = st.session_state.lang_code

    bg_css = ""
    if bg_uri:
        bg_css = f"""
        .stApp {{
            background: #0d2b16 !important;
            position: relative;
            min-height: 100vh !important;
        }}
        .stApp::before {{
            content: "";
            position: fixed;
            inset: 0;
            z-index: 0;
            pointer-events: none;
            background-image: url("{bg_uri}");
            background-size: cover;
            background-position: center center;
            animation: helaBgSlideshow 24s ease-out infinite alternate;
            will-change: transform;
        }}
        .stApp::after {{
            content: "";
            position: fixed;
            inset: 0;
            z-index: 0;
            pointer-events: none;
            background: linear-gradient(180deg, rgba(8, 28, 14, 0.14) 0%, rgba(8, 28, 14, 0.34) 60%, rgba(8, 28, 14, 0.52) 100%);
        }}
        header[data-testid="stHeader"] {{
            background: transparent !important;
        }}
        @keyframes helaBgSlideshow {{
            0% {{ transform: scale(1) translate3d(0, 0, 0); }}
            100% {{ transform: scale(1.08) translate3d(-1.2%, -0.8%, 0); }}
        }}
        """

    st.markdown(
        f"""
        <style>
            section[data-testid='stSidebar'] {{ display: none; }}
            {bg_css}
            div[data-testid="stAppViewContainer"] {{
                z-index: 2;
                min-height: 100vh;
            }}
            main[data-testid="stMain"] {{
                position: relative;
                z-index: 2;
            }}
            div[data-testid="stMainBlockContainer"] {{
                position: relative;
                z-index: 2;
            }}
            .st-key-auth_lang_card,
            .st-key-auth_main_card,
            .st-key-auth_guest_card {{
                background: rgba(255, 255, 255, 0.97) !important;
                border: 1px solid rgba(255, 255, 255, 0.92) !important;
                border-radius: 20px !important;
                box-shadow: 0 18px 44px rgba(8, 28, 14, 0.34) !important;
                padding: 0.45rem 0.55rem !important;
            }}
            .st-key-auth_lang_card label,
            .st-key-auth_main_card label,
            .st-key-auth_main_card [data-baseweb="tab"] {{
                color: #163d24 !important;
            }}
            .hela-hero {{
                padding: 0.8rem 1.25rem;
                margin-bottom: 0.7rem;
            }}
            .hela-hero h1 {{
                font-size: 1.55rem;
            }}
            .hela-hero p {{
                margin: 0.2rem 0 0;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    hero_col, lang_col = st.columns([3.8, 1.4], gap="medium")
    lang_code = st.session_state.lang_code
    with hero_col:
        _render_hero_banner(lang_code, logo_data_uri)

    with lang_col:
        with st.container(border=True, key="auth_lang_card"):
            lang_keys = list(LANGUAGES.keys())
            chosen_lang = st.selectbox(
                get_text(st.session_state.lang_code, "language_label"),
                options=lang_keys,
                index=lang_keys.index(st.session_state.lang_code),
                format_func=lambda k: LANGUAGES[k]["label"],
                key="auth_lang_select",
            )
            if chosen_lang != st.session_state.lang_code:
                st.session_state.lang_code = chosen_lang
                st.rerun()

    auth_col, guest_col = st.columns([1.35, 1], gap="large")

    with auth_col:
        with st.container(border=True, key="auth_main_card"):
            st.markdown(
                f"""
                <div class="hela-card-header">
                    <div class="hela-card-title">{html.escape(get_text(lang_code, 'auth_welcome'))}</div>
                </div>
                <p class="hela-card-tip">{html.escape(get_text(lang_code, 'auth_subtitle'))}</p>
                """,
                unsafe_allow_html=True,
            )

            tab_in, tab_up = st.tabs(
                [get_text(lang_code, "tab_signin"), get_text(lang_code, "tab_signup")]
            )

            with tab_in:
                with st.form("signin_form"):
                    identifier = st.text_input(
                        get_text(lang_code, "auth_identifier_label"),
                        placeholder=get_text(lang_code, "auth_identifier_placeholder"),
                    )
                    password = st.text_input(
                        get_text(lang_code, "auth_password_label"),
                        type="password",
                    )
                    submitted = st.form_submit_button(
                        get_text(lang_code, "signin_btn"),
                        type="primary",
                        use_container_width=True,
                    )
                if submitted:
                    if not identifier.strip() or not password:
                        st.error(get_text(lang_code, "auth_err_missing"))
                    else:
                        user = authenticate_user(identifier, password)
                        if user is None:
                            st.error(get_text(lang_code, "auth_err_invalid"))
                        else:
                            _enter_authenticated_session(user)
                            st.rerun()

            with tab_up:
                with st.form("signup_form"):
                    full_name = st.text_input(
                        get_text(lang_code, "auth_name_label"),
                        placeholder=get_text(lang_code, "auth_name_placeholder"),
                    )
                    identifier_up = st.text_input(
                        get_text(lang_code, "auth_identifier_label"),
                        placeholder=get_text(lang_code, "auth_identifier_placeholder"),
                    )
                    pw1 = st.text_input(
                        get_text(lang_code, "auth_password_label"),
                        type="password",
                    )
                    pw2 = st.text_input(
                        get_text(lang_code, "auth_confirm_password_label"),
                        type="password",
                    )
                    signup_submitted = st.form_submit_button(
                        get_text(lang_code, "signup_btn"),
                        type="primary",
                        use_container_width=True,
                    )
                if signup_submitted:
                    if not full_name.strip() or not identifier_up.strip() or not pw1 or not pw2:
                        st.error(get_text(lang_code, "auth_err_missing"))
                    elif pw1 != pw2:
                        st.error(get_text(lang_code, "auth_err_pw_mismatch"))
                    else:
                        try:
                            new_user = create_user(
                                full_name=full_name,
                                identifier=identifier_up,
                                password=pw1,
                                preferred_lang=lang_code,
                                preferred_crop="paddy",
                            )
                            _enter_authenticated_session(new_user)
                            st.rerun()
                        except ValueError as err:
                            code = str(err)
                            if code == "weak_password":
                                st.error(get_text(lang_code, "auth_err_weak_pw"))
                            elif code == "user_exists":
                                st.error(get_text(lang_code, "auth_err_exists"))
                            else:
                                st.error(get_text(lang_code, "auth_err_missing"))

    with guest_col:
        with st.container(border=True, key="auth_guest_card"):
            st.markdown(
                f"""
                <div class="hela-guest-panel">
                    <h3>{html.escape(get_text(lang_code, 'guest_card_title'))}</h3>
                    <p>{html.escape(get_text(lang_code, 'guest_card_body'))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(
                get_text(lang_code, "guest_btn"),
                type="secondary",
                use_container_width=True,
                key="enter_guest_btn",
            ):
                _enter_guest_session()
                st.rerun()

            guide_steps = get_text(lang_code, "guide_steps")
            steps_html = "".join(
                f'<div class="hela-guide-step"><span class="hela-step-num">{idx}</span><span>{html.escape(step)}</span></div>'
                for idx, step in enumerate(guide_steps, start=1)
            )
            st.markdown(
                f"""
                <div class="hela-guide-box">
                    <h4>{html.escape(get_text(lang_code, 'guide_title'))}</h4>
                    {steps_html}
                </div>
                """,
                unsafe_allow_html=True,
            )


_init_state()
effective_api_key = os.getenv("GEMINI_API_KEY", "").strip()
logo_data_uri = _find_logo_data_uri()

if st.session_state.auth_status == "landing":
    _render_auth_page(logo_data_uri)
    st.stop()

# --- Sidebar: Account/Guest Status, Language, Crop, Saved Chats & Quick Guide ---
with st.sidebar:
    side_badge_html = (
        f'<img src="{logo_data_uri}" alt="Hela Govi Logo" />'
        if logo_data_uri
        else "HG"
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

    lang_code = st.session_state.lang_code
    is_logged_in = st.session_state.auth_status == "authenticated" and st.session_state.current_user

    if is_logged_in:
        user = st.session_state.current_user
        st.markdown(
            f"""
            <div class="hela-account-box">
                <div class="hela-account-label">{html.escape(get_text(lang_code, 'signed_in_as'))}</div>
                <div class="hela-account-name">{html.escape(user['full_name'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(get_text(lang_code, "logout_btn"), use_container_width=True):
            _logout_to_landing()
            st.rerun()
    else:
        st.markdown(
            f"""
            <div class="hela-account-box guest">
                <div class="hela-account-label">{html.escape(get_text(lang_code, 'guest_badge_title'))}</div>
                <div class="hela-account-note">{html.escape(get_text(lang_code, 'guest_badge_note'))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(get_text(lang_code, "guest_signin_cta"), use_container_width=True):
            _logout_to_landing()
            st.rerun()

    lang_keys = list(LANGUAGES.keys())
    selected_lang = st.selectbox(
        get_text(st.session_state.lang_code, "language_label"),
        options=lang_keys,
        index=lang_keys.index(st.session_state.lang_code),
        format_func=lambda k: LANGUAGES[k]["label"],
    )
    if selected_lang != st.session_state.lang_code:
        st.session_state.lang_code = selected_lang
        if is_logged_in:
            update_user_preferences(
                st.session_state.current_user["id"],
                selected_lang,
                st.session_state.crop_key,
            )
            st.session_state.current_user["preferred_lang"] = selected_lang
        st.rerun()

    lang_code = st.session_state.lang_code
    st.subheader(get_text(lang_code, "sidebar_settings"))

    crop_keys = list(CROPS.keys())
    selected_crop = st.selectbox(
        get_text(lang_code, "crop_label"),
        options=crop_keys,
        index=crop_keys.index(st.session_state.crop_key),
        format_func=lambda k: CROPS[k][lang_code],
    )
    if selected_crop != st.session_state.crop_key:
        st.session_state.crop_key = selected_crop
        if is_logged_in:
            update_user_preferences(
                st.session_state.current_user["id"],
                lang_code,
                selected_crop,
            )
            st.session_state.current_user["preferred_crop"] = selected_crop

    if st.button(get_text(lang_code, "new_chat_btn"), use_container_width=True):
        _reset_chat()
        st.rerun()

    if is_logged_in:
        st.divider()
        st.subheader(get_text(lang_code, "saved_chats_title"))
        saved_convs = list_conversations(st.session_state.current_user["id"])
        if not saved_convs:
            st.caption(get_text(lang_code, "no_saved_chats"))
        else:
            for conv in saved_convs:
                is_active = conv["id"] == st.session_state.active_conversation_id
                c_btn, c_del = st.columns([4.5, 1])
                with c_btn:
                    if st.button(
                        conv["title"],
                        key=f"open_conv_{conv['id']}",
                        type="primary" if is_active else "secondary",
                        use_container_width=True,
                    ):
                        loaded_conv, loaded_msgs = get_conversation_messages(
                            conv["id"], st.session_state.current_user["id"]
                        )
                        if loaded_conv is not None:
                            st.session_state.active_conversation_id = loaded_conv["id"]
                            st.session_state.messages = loaded_msgs
                            st.session_state.interaction_id = loaded_conv.get("interaction_id")
                            if loaded_conv["crop_key"] in CROPS:
                                st.session_state.crop_key = loaded_conv["crop_key"]
                            if loaded_conv["lang_code"] in LANGUAGES:
                                st.session_state.lang_code = loaded_conv["lang_code"]
                            st.rerun()
                with c_del:
                    if st.button(
                        get_text(lang_code, "delete_chat_btn"),
                        key=f"del_conv_{conv['id']}",
                    ):
                        delete_conversation(conv["id"], st.session_state.current_user["id"])
                        if st.session_state.active_conversation_id == conv["id"]:
                            _reset_chat()
                        st.rerun()

    guide_steps = get_text(lang_code, "guide_steps")
    steps_html = "".join(
        f'<div class="hela-guide-step"><span class="hela-step-num">{idx}</span><span>{html.escape(step)}</span></div>'
        for idx, step in enumerate(guide_steps, start=1)
    )
    st.markdown(
        f"""
        <div class="hela-guide-box">
            <h4>{html.escape(get_text(lang_code, 'guide_title'))}</h4>
            {steps_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


# --- Main Hero Banner with Logo Placeholder ---
lang_code = st.session_state.lang_code
crop_key = st.session_state.crop_key
crop_display = CROPS[crop_key][lang_code]
lang_badge = LANGUAGES[lang_code]["short_label"]
mode_pill = (
    st.session_state.current_user["full_name"]
    if st.session_state.auth_status == "authenticated" and st.session_state.current_user
    else get_text(lang_code, "guest_badge_title")
)

_render_hero_banner(
    lang_code,
    logo_data_uri,
    pills=[crop_display, lang_badge, mode_pill],
)

if not effective_api_key:
    st.warning(get_text(lang_code, "api_key_missing"))

# --- Multimodal Input Section: Upload or Scan Leaf + Voice Recorder ---
col_photo, col_voice = st.columns(2, gap="large")

active_image_bytes: bytes | None = None
active_image_mime = "image/jpeg"

with col_photo:
    with st.container(border=True, key="leaf_card"):
        st.markdown(
            f"""
            <div class="hela-card-header">
                <div class="hela-card-title">{html.escape(get_text(lang_code, 'leaf_section'))}</div>
            </div>
            <p class="hela-card-tip">{html.escape(get_text(lang_code, 'leaf_tip'))}</p>
            """,
            unsafe_allow_html=True,
        )

        selected_leaf_mode = st.radio(
            get_text(lang_code, "leaf_section"),
            options=["upload", "camera"],
            index=0 if st.session_state.leaf_mode == "upload" else 1,
            format_func=lambda m: (
                get_text(lang_code, "tab_upload")
                if m == "upload"
                else get_text(lang_code, "tab_camera")
            ),
            horizontal=True,
            label_visibility="collapsed",
            key="leaf_mode_radio",
        )
        if selected_leaf_mode != st.session_state.leaf_mode:
            st.session_state.leaf_mode = selected_leaf_mode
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
                f'<div class="hela-cam-note">{html.escape(get_text(lang_code, "camera_hint"))}</div>',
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
                if st.button(get_text(lang_code, "clear_photo"), key="clear_photo_btn"):
                    st.session_state.photo_cleared_hash = img_hash
                    st.rerun()

active_audio_bytes: bytes | None = None
active_audio_mime = "audio/wav"

with col_voice:
    with st.container(border=True, key="voice_card"):
        st.markdown(
            f"""
            <div class="hela-card-header">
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
            if effective_api_key:
                try:
                    with st.spinner(get_text(lang_code, "transcribing")):
                        transcript = _transcribe_recording(
                            active_audio_bytes,
                            lang_code,
                            effective_api_key,
                            active_audio_mime,
                        )
                except Exception as exc:
                    st.error(get_text(lang_code, "speech_test_transcribe_error").format(err=exc))
                else:
                    st.markdown(f"**{get_text(lang_code, 'voice_transcript_label')}**")
                    st.write(transcript)
            else:
                st.error(get_text(lang_code, "api_key_missing"))

        with st.expander(get_text(lang_code, "speech_test_title")):
            st.caption(get_text(lang_code, "speech_test_help"))
            if st.button(
                get_text(lang_code, "speech_test_stt_btn"),
                key="speech_test_stt_btn",
                disabled=active_audio_bytes is None or not effective_api_key,
                use_container_width=True,
            ):
                try:
                    transcript = _transcribe_recording(
                        active_audio_bytes,
                        lang_code,
                        effective_api_key,
                        active_audio_mime,
                    )
                except Exception as exc:
                    st.error(get_text(lang_code, "speech_test_transcribe_error").format(err=exc))
                else:
                    st.success(get_text(lang_code, "speech_test_transcribe_success"))
                    st.write(transcript)

            test_text = st.text_area(
                get_text(lang_code, "speech_test_text_label"),
                value=get_text(lang_code, "speech_test_text"),
                key=f"speech_test_text_{lang_code}",
            )
            if st.button(
                get_text(lang_code, "speech_test_tts_btn"),
                key="speech_test_tts_btn",
                use_container_width=True,
            ):
                try:
                    test_audio = synthesize_speech(test_text, lang_code)
                except Exception as exc:
                    st.error(get_text(lang_code, "speech_test_tts_error").format(err=exc))
                else:
                    st.audio(test_audio, format="audio/mp3")

        st.write("")
        send_media_clicked = st.button(
            get_text(lang_code, "send_media_btn"),
            type="primary",
            use_container_width=True,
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
    f'<div class="hela-chat-heading">{html.escape(get_text(lang_code, "chat_section_title"))}</div>',
    unsafe_allow_html=True,
)

if not st.session_state.messages:
    st.markdown(
        f"""
        <div class="hela-welcome-card">
            <h3>{html.escape(get_text(lang_code, 'welcome_title'))}</h3>
            <p>{html.escape(get_text(lang_code, 'welcome_body'))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    quick_prompts = get_text(lang_code, "quick_prompts")
    chip_cols = st.columns(len(quick_prompts))
    for idx, prompt_text in enumerate(quick_prompts):
        with chip_cols[idx]:
            if st.button(prompt_text, key=f"quick_prompt_{idx}", use_container_width=True):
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
    with st.chat_message(msg["role"]):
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
                st.caption(get_text(lang_code, "tts_caption"))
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

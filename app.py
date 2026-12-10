"""Hela Govi — Sri Lankan Farmer Crop Disease & Advisory Streamlit App."""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
import json
import mimetypes
import os
from pathlib import Path
from typing import Any
from uuid import uuid4
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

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
    update_message_tts,
    update_conversation_interaction,
    update_user_preferences,
)
from gemini_service import (
    ask_chili_disease_advice,
    ask_hela_govi,
    ensure_pdfs_uploaded,
    get_client,
)
from i18n import CROPS, LANGUAGES, get_home_text, get_text
from ml_service import ChiliModelError, ChiliPrediction, predict_chili_condition
from stt_service import transcribe_speech
from tts_service import synthesize_speech

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
AUTH_BG_PATH = BASE_DIR / "assets" / "auth_bg.jpg"
LOGO_CANDIDATES = (
    BASE_DIR / "hela_govi_logo.jpg",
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

DISTRICT_LOCATIONS = {
    "Ampara": (7.2975, 81.6820),
    "Anuradhapura": (8.3114, 80.4037),
    "Badulla": (6.9934, 81.0550),
    "Batticaloa": (7.7170, 81.7000),
    "Colombo": (6.9271, 79.8612),
    "Galle": (6.0535, 80.2210),
    "Gampaha": (7.0873, 80.0144),
    "Hambantota": (6.1429, 81.1212),
    "Jaffna": (9.6615, 80.0255),
    "Kalutara": (6.5854, 79.9607),
    "Kandy": (7.2906, 80.6337),
    "Kegalle": (7.2513, 80.3464),
    "Kilinochchi": (9.3803, 80.3770),
    "Kurunegala": (7.4863, 80.3623),
    "Mannar": (8.9810, 79.9044),
    "Matale": (7.4675, 80.6234),
    "Matara": (5.9549, 80.5550),
    "Monaragala": (6.8728, 81.3507),
    "Mullaitivu": (9.2671, 80.8142),
    "Nuwara Eliya": (6.9497, 80.7891),
    "Polonnaruwa": (7.9403, 81.0188),
    "Puttalam": (8.0362, 79.8283),
    "Ratnapura": (6.7056, 80.3847),
    "Trincomalee": (8.5874, 81.2152),
    "Vavuniya": (8.7514, 80.4971),
}

DISEASE_TOPICS = (
    "Rice blast",
    "Bacterial leaf blight",
    "Rice brown spot",
    "Sheath blight",
    "Chilli leaf curl",
    "Chilli anthracnose",
    "Chilli powdery mildew",
    "Chilli bacterial wilt",
    "Tea blister blight",
    "Tea red rust",
    "Tea grey blight",
    "Tea mosquito bug damage",
)

load_dotenv(BASE_DIR / ".env", override=True)
init_db()

st.set_page_config(
    page_title="Hela Govi | හෙළ ගොවි | ஹெல கொவி",
    page_icon=next(
        (str(path) for path in LOGO_CANDIDATES if path.is_file()),
        ":material/agriculture:",
    ),
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Global canvas & typography */
    .stApp {
        background: linear-gradient(180deg, #f2e7d8 0%, #fbf7f0 48%, #eee0ce 100%);
    }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #e8d8c2 0%, #f3e8d8 100%);
        border-right: 1px solid #d8c3a7;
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
    .hela-home-nav {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 0.8rem 1rem;
        border: 1px solid #e6e9df;
        border-radius: 18px;
        background: rgba(255, 253, 248, 0.92);
        box-shadow: 0 6px 22px rgba(34, 73, 48, 0.07);
        margin-bottom: 1.5rem;
    }
    .hela-home-nav-links {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: clamp(0.5rem, 2vw, 1.6rem);
        flex-wrap: wrap;
    }
    .hela-home-nav a {
        color: #315b43 !important;
        text-decoration: none !important;
        font-size: 0.91rem;
        font-weight: 700;
        padding: 0.55rem 0.7rem;
        border-radius: 10px;
        transition: background-color 0.15s ease, color 0.15s ease;
    }
    .hela-home-nav a:hover,
    .hela-home-nav a:focus-visible {
        color: #174b35 !important;
        background: #eaf2e5;
        outline: none;
    }
    .hela-home-brand {
        display: flex;
        align-items: center;
        gap: 0.65rem;
        color: #174b35;
        font-size: 1.45rem;
        font-weight: 800;
        letter-spacing: -0.04em;
        white-space: nowrap;
    }
    .hela-home-brand-logo {
        width: 46px;
        height: 46px;
        flex-shrink: 0;
        object-fit: contain;
        border: 1px solid #e6e9df;
        border-radius: 12px;
        background: #ffffff;
        padding: 2px;
    }
    .hela-home-brand-mark {
        font-size: 1.8rem;
    }
    .hela-home-brand-name b {
        color: #f2a21b;
    }
    .hela-home-hero {
        display: grid;
        grid-template-columns: minmax(0, 1.35fr) minmax(280px, 0.65fr);
        align-items: center;
        gap: clamp(1.25rem, 3vw, 3rem);
        padding: clamp(1.4rem, 5vw, 4rem);
        min-height: 360px;
        width: 100%;
        box-sizing: border-box;
        border-radius: 26px;
        background: radial-gradient(ellipse at 78% 12%, rgba(209, 181, 143, 0.36) 0, transparent 33%),
                    radial-gradient(ellipse at 0% 100%, rgba(244, 215, 164, 0.38) 0, transparent 34%),
                    linear-gradient(135deg, #fbf4e9 0%, #f0e2d0 100%);
        border: 1px solid #e2d1bc;
        margin-bottom: 1.5rem;
    }
    .hela-home-copy { min-width: 0; }
    .hela-home-kicker {
        color: #378461;
        font-weight: 700;
        letter-spacing: 0.04em;
        font-size: 0.9rem;
    }
    .hela-home-hero h1 {
        color: #174b35;
        font-family: Georgia, serif;
        font-size: clamp(2.1rem, 4.4vw, 3.8rem);
        line-height: 1.06;
        letter-spacing: -0.04em;
        margin: 0.75rem 0;
        overflow-wrap: normal;
        word-break: normal;
    }
    .hela-home-hero h1 span { color: #db9516; }
    .hela-home-hero p {
        color: #52665a;
        font-size: 1.05rem;
        line-height: 1.7;
        max-width: 650px;
    }
    .hela-live-card {
        min-width: 0;
        color: #fff;
        background: linear-gradient(145deg, #164b36, #286e4c);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 22px;
        padding: clamp(1rem, 2vw, 1.5rem);
        box-shadow: 0 20px 48px rgba(23, 75, 53, 0.2);
    }
    .hela-live-card h3 { color: #fff; margin: 0 0 1rem; }
    .hela-live-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 0.75rem 0.85rem;
        border-radius: 14px;
        background: rgba(255,255,255,0.13);
        margin-top: 0.55rem;
    }
    .hela-live-row span { font-size: 0.9rem; }
    .hela-live-row strong { font-size: 1.15rem; }
    .hela-home-section-title {
        color: #174b35;
        font-family: Georgia, serif;
        font-size: 2rem;
        margin: 2rem 0 0.35rem;
    }
    .hela-home-muted { color: #637268; margin-bottom: 1rem; }
    .hela-stat-strip {
        display: grid;
        grid-template-columns: repeat(6, minmax(0, 1fr));
        background: linear-gradient(110deg, #174b35 0%, #1c5a3f 58%, #315c3f 100%);
        border-radius: 18px;
        color: #fff;
        padding: 1rem 0.35rem;
        margin: 1.5rem 0 2.2rem;
        box-shadow: 0 12px 30px rgba(23, 75, 53, 0.14);
    }
    .hela-stat {
        text-align: center;
        padding: 0.35rem 0.25rem;
        border-right: 1px solid rgba(255,255,255,0.15);
    }
    .hela-stat:last-child { border-right: 0; }
    .hela-stat strong {
        color: #f2a21b;
        display: block;
        font-family: Georgia, serif;
        font-size: clamp(1.25rem, 2vw, 1.8rem);
        line-height: 1.1;
    }
    .hela-stat span {
        color: #d3e1d8;
        display: block;
        font-size: clamp(0.64rem, 0.9vw, 0.78rem);
        line-height: 1.3;
        margin-top: 0.25rem;
    }
    .hela-feature-card {
        min-height: 185px;
        border: 1px solid #e5e9df;
        background: #fffdf8;
        border-radius: 18px;
        padding: 1rem;
    }
    .hela-feature-card h3 { color: #174b35; margin: 0.35rem 0; font-size: 1.05rem; }
    .hela-feature-card p { color: #5a695f; min-height: 3.3rem; font-size: 0.88rem; line-height: 1.5; }
    .hela-process-panel {
        position: relative;
        overflow: hidden;
        background:
            radial-gradient(circle, rgba(226, 241, 220, 0.055) 0 15px, transparent 16px) 0 0 / 54px 54px,
            linear-gradient(135deg, #123f30, #1d5b3e);
        border-radius: 24px;
        padding: clamp(1.4rem, 4vw, 2.5rem);
        color: #fff;
        box-shadow: 0 16px 38px rgba(20, 67, 45, 0.18);
        margin: 1.25rem 0 2rem;
    }
    .hela-process-panel h2 { color: #fff; margin: 0; }
    .hela-process-panel > p { color: #d6e5d8; }
    .hela-process-grid {
        position: relative;
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.75rem;
        margin-top: 2rem;
    }
    .hela-process-grid::before {
        content: "";
        position: absolute;
        top: 26px;
        left: 12%;
        right: 12%;
        height: 2px;
        background: linear-gradient(90deg, #d9a83b, #b9d77c, #d9a83b);
        opacity: 0.8;
    }
    .hela-process-step {
        position: relative;
        z-index: 1;
        text-align: center;
        color: #d8e6db;
        padding: 0 0.5rem;
    }
    .hela-process-node {
        display: grid;
        place-items: center;
        width: 54px;
        height: 54px;
        margin: 0 auto 0.85rem;
        border-radius: 50%;
        background: linear-gradient(135deg, #f4d276, #75a94b);
        border: 5px solid #1b563b;
        box-shadow: 0 0 0 1px rgba(234, 239, 191, 0.35);
        font-size: 1.35rem;
    }
    .hela-process-step b { display: block; color: #fff; margin: 0.45rem 0; }
    .hela-process-step p { font-size: 0.84rem; line-height: 1.5; margin: 0; }
    .hela-offline-note {
        padding: 0.85rem 1rem;
        border: 1px solid #e8d9ad;
        border-radius: 12px;
        background: #fff8e4;
        color: #66542e;
        font-size: 0.86rem;
    }
    .hela-feature-card {
        min-height: 190px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        border-color: #e3e8d9;
        background: linear-gradient(150deg, #fffdf8, #f5f8ef);
        transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
    }
    .hela-feature-card:hover {
        transform: translateY(-3px);
        border-color: #b7cf9f;
        box-shadow: 0 10px 24px rgba(37, 83, 49, 0.1);
    }
    .hela-feature-card p { min-height: 3.3rem; }
    .hela-feature-icon {
        display: grid;
        place-items: center;
        width: 46px;
        height: 46px;
        border-radius: 14px;
        background: #e7f1df;
        font-size: 1.45rem;
    }
    .hela-whatsapp-heading {
        display: flex;
        align-items: center;
        gap: 0.85rem;
        padding: 0.9rem 1.1rem;
        margin: 0.8rem 0 0;
        color: #fff;
        background: linear-gradient(100deg, #145d49, #1b7659);
        border-radius: 18px 18px 0 0;
    }
    .hela-whatsapp-mark {
        display: grid;
        place-items: center;
        width: 42px;
        height: 42px;
        border-radius: 50%;
        background: #d9fdd3;
        color: #146c52;
        font-size: 1.25rem;
    }
    .hela-whatsapp-heading strong { display: block; }
    .hela-whatsapp-heading small { color: #d4eee2; }
    div[data-testid="stChatMessage"] {
        padding: 0.65rem 0.8rem;
        border-radius: 17px;
        margin: 0.55rem 0;
    }
    div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: #dff5d9;
        border: 1px solid #cce8c5;
        border-radius: 17px 5px 17px 17px;
        margin-left: 12%;
    }
    div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
        background: #fff;
        border: 1px solid #e7eadf;
        border-radius: 5px 17px 17px 17px;
        margin-right: 12%;
        box-shadow: 0 3px 12px rgba(34, 73, 48, 0.045);
    }
    div[data-testid="stChatInput"] textarea {
        border-radius: 18px !important;
        border-color: #c9dbc6 !important;
    }
    @media (max-width: 760px) {
        .hela-home-nav { align-items: flex-start; flex-direction: column; }
        .hela-home-nav-links { justify-content: flex-start; }
        .hela-home-hero { grid-template-columns: 1fr; }
        .hela-home-hero h1 { font-size: clamp(2rem, 8vw, 3rem); }
        .hela-live-card { max-width: none; }
        .hela-stat-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .hela-stat:nth-child(2n) { border-right: 0; }
        .hela-process-grid { grid-template-columns: 1fr 1fr; row-gap: 1.5rem; }
        .hela-process-grid::before { display: none; }
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

DARK_THEME_CSS = """
<style>
    :root { color-scheme: dark; }
    .stApp {
        --background-color: #111611;
        --secondary-background-color: #202820;
        --text-color: #e7efe8;
        --primary-color: #83bd62;
        background: #111611 !important;
        color: #e7efe8 !important;
    }
    header[data-testid="stHeader"] { background: #111611 !important; }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #18231b, #121812) !important;
        border-right-color: #344638 !important;
    }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp p, .stApp li, .stApp label,
    .stApp [data-testid="stWidgetLabel"],
    .stApp [data-testid="stMarkdownContainer"] {
        color: #e7efe8;
    }
    .stApp input, .stApp textarea,
    .stApp [data-baseweb="select"] > div,
    .stApp [data-testid="stChatInput"] textarea {
        background: #202820 !important;
        color: #e7efe8 !important;
        border-color: #465748 !important;
    }
    .stApp [data-testid="stExpander"],
    .stApp [data-testid="stForm"],
    .stApp [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #1a221b;
        border-color: #344638 !important;
    }
    .stButton > button {
        border-color: #58704f;
        color: #e7efe8;
    }
    .hela-home-hero {
        background:
            radial-gradient(ellipse at 78% 12%, rgba(86, 122, 76, 0.3) 0, transparent 33%),
            linear-gradient(135deg, #24271f, #1a241d) !important;
        border-color: #3a493b !important;
    }
    .hela-home-hero h1, .hela-home-section-title { color: #d7e8d4 !important; }
    .hela-home-hero p, .hela-home-muted { color: #bac8ba !important; }
    .hela-home-kicker { color: #9dc58b !important; }
    .hela-feature-card {
        background: linear-gradient(150deg, #222920, #1a231c) !important;
        border-color: #3a493b !important;
    }
    .hela-feature-card h3, .hela-feature-card p { color: #e0e9df !important; }
    .hela-feature-icon { background: #334534 !important; }
    .st-key-auth_lang_card, .st-key-auth_main_card, .st-key-auth_guest_card {
        background: rgba(25, 34, 27, 0.97) !important;
        border-color: rgba(104, 132, 105, 0.75) !important;
    }
    .st-key-auth_lang_card label, .st-key-auth_main_card label,
    .st-key-auth_main_card [data-baseweb="tab"] { color: #e7efe8 !important; }
</style>
"""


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


@st.cache_resource
def _get_tts_executor() -> ThreadPoolExecutor:
    return ThreadPoolExecutor(max_workers=2, thread_name_prefix="hela-govi-tts")


def _init_state() -> None:
    defaults = {
        "auth_status": "home",  # "home" | "landing" | "guest" | "authenticated"
        "theme": "light",
        "current_user": None,
        "active_conversation_id": None,
        "lang_code": "si",
        "crop_key": "paddy",
        "leaf_mode": "upload",  # Default to upload so the camera stays OFF at startup.
        "messages": [],
        "pending_tts_jobs": {},
        "interaction_id": None,
        "uploaded_files_cache": {},
        "synced_docs": [],
        "last_sent_audio_hash": None,
        "last_sent_image_hash": None,
        "photo_cleared_hash": None,
        "voice_transcript": None,
        "voice_transcript_key": None,
        "home_feature": None,
        "chili_prediction_hash": None,
        "chili_prediction_crop": None,
        "chili_prediction": None,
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
    st.session_state.auth_status = "home"
    st.session_state.current_user = None
    st.session_state.home_feature = None
    _reset_chat()


def _render_theme_toggle(lang_code: str, key: str) -> None:
    label_key = "theme_light" if st.session_state.theme == "dark" else "theme_dark"
    if st.button(get_home_text(lang_code, label_key), key=key, use_container_width=True):
        st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"
        st.rerun()


def _render_home_sidebar(logo_data_uri: str | None) -> None:
    side_badge_html = (
        f'<img src="{logo_data_uri}" alt="Hela Govi logo" />'
        if logo_data_uri
        else "HG"
    )
    with st.sidebar:
        st.markdown(
            f'<div class="hela-side-brand"><div class="hela-side-badge">{side_badge_html}</div>'
            '<div><div class="hela-side-title">Hela Govi</div>'
            '<div class="hela-side-sub">හෙළ ගොවි • ஹெல கொவி</div></div></div>',
            unsafe_allow_html=True,
        )
        lang_keys = list(LANGUAGES)
        selected_lang = st.selectbox(
            get_home_text(st.session_state.lang_code, "language_label"),
            options=lang_keys,
            index=lang_keys.index(st.session_state.lang_code),
            format_func=lambda key: LANGUAGES[key]["label"],
            key="home_language",
        )
        crop_keys = list(CROPS)
        selected_crop = st.selectbox(
            get_text(st.session_state.lang_code, "crop_label"),
            options=crop_keys,
            index=crop_keys.index(st.session_state.crop_key),
            format_func=lambda key: CROPS[key][st.session_state.lang_code],
            key="home_crop",
        )
        if selected_lang != st.session_state.lang_code:
            st.session_state.lang_code = selected_lang
            st.rerun()
        if selected_crop != st.session_state.crop_key:
            st.session_state.crop_key = selected_crop
            st.rerun()
        _render_theme_toggle(st.session_state.lang_code, "home_theme_toggle")
        st.caption(get_home_text(st.session_state.lang_code, "sidebar_hint"))


@st.cache_data(ttl=900, show_spinner=False)
def _fetch_weather(latitude: float, longitude: float) -> dict[str, Any]:
    """Fetch current conditions and a short forecast from Open-Meteo."""
    params = urlencode(
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "precipitation,weather_code,wind_speed_10m"
            ),
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_probability_max"
            ),
            "forecast_days": 3,
            "timezone": "Asia/Colombo",
        }
    )
    request = Request(
        f"https://api.open-meteo.com/v1/forecast?{params}",
        headers={"User-Agent": "HelaGovi/1.0"},
    )
    with urlopen(request, timeout=12) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if "current" not in payload or "daily" not in payload:
        raise ValueError("Weather provider returned an incomplete forecast.")
    return payload


def _weather_description(code: int, lang_code: str) -> str:
    if code == 0:
        key = "condition_clear"
    elif code in (1, 2, 3):
        key = "condition_cloudy"
    elif code in (45, 48):
        key = "condition_fog"
    elif code in (51, 53, 55, 56, 57):
        key = "condition_drizzle"
    elif code in (61, 63, 65, 66, 67):
        key = "condition_rain"
    elif code in (71, 73, 75, 77):
        key = "condition_snow"
    elif code in (80, 81, 82):
        key = "condition_showers"
    elif code in (85, 86):
        key = "condition_snow_showers"
    elif code in (95, 96, 99):
        key = "condition_thunder"
    else:
        key = "condition_unknown"
    return get_home_text(lang_code, key)


def _render_home_feature(feature: str, lang_code: str) -> None:
    if st.button(f"← {get_home_text(lang_code, 'back_home')}", key="home_feature_back"):
        st.session_state.home_feature = None
        st.rerun()

    feature_content = {
        "disease": (
            "feature_disease_title",
            "feature_disease_desc",
        ),
        "chat": (
            "feature_chat_title",
            "feature_chat_desc",
        ),
    }

    if feature in feature_content:
        title_key, description_key = feature_content[feature]
        st.markdown(
            f'<h2 class="hela-home-section-title">{html.escape(get_home_text(lang_code, title_key))}</h2>',
            unsafe_allow_html=True,
        )
        st.write(get_home_text(lang_code, description_key))
        if st.button(
            get_home_text(lang_code, "feature_get_started"),
            type="primary",
            key=f"start_{feature}",
        ):
            st.session_state.auth_status = "landing"
            st.session_state.home_feature = feature
            st.rerun()
        return

    if feature == "crops":
        st.markdown(
            f'<h2 class="hela-home-section-title">🌱 {html.escape(get_home_text(lang_code, "crop_page_title"))}</h2>'
            f'<p class="hela-home-muted">{html.escape(get_home_text(lang_code, "crop_page_desc"))}</p>',
            unsafe_allow_html=True,
        )
        columns = st.columns(3)
        crop_descriptions = {
            "paddy": get_home_text(lang_code, "crop_paddy_desc"),
            "chilli": get_home_text(lang_code, "crop_chilli_desc"),
            "tea": get_home_text(lang_code, "crop_tea_desc"),
        }
        for column, crop_key in zip(columns, CROPS):
            with column:
                with st.container(border=True):
                    st.subheader(CROPS[crop_key][lang_code])
                    st.write(crop_descriptions[crop_key])
                    if st.button(
                        f"{get_home_text(lang_code, 'select_crop')} {CROPS[crop_key][lang_code]}",
                        key=f"select_library_{crop_key}",
                        use_container_width=True,
                    ):
                        st.session_state.crop_key = crop_key
                        st.rerun()
        st.caption(get_home_text(lang_code, "crop_page_note"))
        return

    if feature == "weather":
        st.markdown(
            f'<h2 class="hela-home-section-title">🌦️ {html.escape(get_home_text(lang_code, "weather_title"))}</h2>'
            f'<p class="hela-home-muted">{html.escape(get_home_text(lang_code, "weather_desc"))}</p>',
            unsafe_allow_html=True,
        )
        district = st.selectbox(
            get_home_text(lang_code, "district"),
            options=sorted(DISTRICT_LOCATIONS),
            key="weather_district",
        )
        latitude, longitude = DISTRICT_LOCATIONS[district]
        try:
            with st.spinner(get_home_text(lang_code, "weather_loading")):
                forecast = _fetch_weather(latitude, longitude)
        except (URLError, TimeoutError, ValueError, KeyError) as exc:
            st.error(get_home_text(lang_code, "weather_error").format(err=exc))
            return

        current = forecast["current"]
        conditions = _weather_description(int(current["weather_code"]), lang_code)
        st.subheader(f"{district} · {conditions}")
        metric_columns = st.columns(4)
        metric_columns[0].metric(get_home_text(lang_code, "weather_temp"), f"{current['temperature_2m']} °C")
        metric_columns[1].metric(get_home_text(lang_code, "weather_feels"), f"{current['apparent_temperature']} °C")
        metric_columns[2].metric(get_home_text(lang_code, "weather_humidity"), f"{current['relative_humidity_2m']}%")
        metric_columns[3].metric(get_home_text(lang_code, "weather_wind"), f"{current['wind_speed_10m']} km/h")

        daily = forecast["daily"]
        st.markdown(f"#### {get_home_text(lang_code, 'weather_outlook')}")
        for index, forecast_date in enumerate(daily["time"]):
            rain_chance = daily["precipitation_probability_max"][index]
            st.write(
                f"**{forecast_date} · {_weather_description(int(daily['weather_code'][index]), lang_code)}** — "
                f"{daily['temperature_2m_min'][index]}–{daily['temperature_2m_max'][index]} °C; "
                f"{get_home_text(lang_code, 'weather_rain')} "
                f"{rain_chance if rain_chance is not None else '—'}%"
            )
        st.caption(get_home_text(lang_code, "weather_source"))
        return

    if feature == "news":
        st.markdown(
            f'<h2 class="hela-home-section-title">📣 {html.escape(get_home_text(lang_code, "news_title"))}</h2>'
            f'<p class="hela-home-muted">{html.escape(get_home_text(lang_code, "news_desc"))}</p>',
            unsafe_allow_html=True,
        )
        st.info(get_home_text(lang_code, "news_notice"))
        source_documents = (
            (
                "Pesticide management in Sri Lanka",
                "reference_pesticide_desc",
                "Office of the Registrar of Pesticides (DOA Sri Lanka) — Pesticide Management in Sri Lanka.pdf",
            ),
            (
                "Paddy blast disease",
                "reference_paddy_desc",
                "Sri Lanka DOA Research Paper on Paddy Blast Disease.pdf",
            ),
            (
                "Tea blister blight",
                "reference_tea_desc",
                "Tea Research Institute of Ceylon — Blister Blight Advisory Publication.pdf",
            ),
            (
                "Chilli leaf curl",
                "reference_chilli_desc",
                "Chili Leaf Curl Complex _Sri Lanka DOA  Plantwise Fact Sheet.pdf",
            ),
        )
        for title, description_key, filename in source_documents:
            path = DOCS_DIR / filename
            with st.container(border=True):
                st.subheader(title)
                st.write(get_home_text(lang_code, description_key))
                if path.is_file():
                    st.download_button(
                        get_home_text(lang_code, "download_reference"),
                        data=path.read_bytes(),
                        file_name=filename,
                        mime="application/pdf",
                        key=f"notice_{filename}",
                    )
                else:
                    st.warning(get_home_text(lang_code, "reference_missing").format(name=filename))

    if feature == "environment":
        st.markdown(
            f'<h2 class="hela-home-section-title">🌎 {html.escape(get_home_text(lang_code, "environment_title"))}</h2>'
            f'<p class="hela-home-muted">{html.escape(get_home_text(lang_code, "environment_desc"))}</p>',
            unsafe_allow_html=True,
        )
        tips = (
            ("🌱", "environment_soil", "environment_soil_body"),
            ("💧", "environment_water", "environment_water_body"),
            ("🐝", "environment_ipm", "environment_ipm_body"),
        )
        tip_columns = st.columns(3)
        for column, (icon, title_key, body_key) in zip(tip_columns, tips):
            with column:
                with st.container(border=True):
                    st.markdown(f"## {icon} {get_home_text(lang_code, title_key)}")
                    st.write(get_home_text(lang_code, body_key))
        st.info(get_home_text(lang_code, "environment_note"))


def _render_home_page(logo_data_uri: str | None) -> None:
    lang_code = st.session_state.lang_code
    text = lambda key: html.escape(get_home_text(lang_code, key))
    brand_logo_html = (
        f'<img class="hela-home-brand-logo" src="{logo_data_uri}" alt="Hela Govi logo" />'
        if logo_data_uri
        else '<span class="hela-home-brand-mark" aria-hidden="true">🌾</span>'
    )
    st.markdown(
        '<nav class="hela-home-nav">'
        f'<div class="hela-home-brand">{brand_logo_html}'
        '<span class="hela-home-brand-name">Hela Govi <b>AI</b></span></div>'
        '<div class="hela-home-nav-links">'
        f'<a href="#features">{text("nav_features")}</a>'
        f'<a href="#analytics">{text("nav_analytics")}</a>'
        f'<a href="#how-it-works">{text("nav_how")}</a>'
        '</div></nav>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<section class="hela-home-hero">'
        '<div class="hela-home-copy">'
        f'<div class="hela-home-kicker">{text("home_kicker")}</div>'
        f'<h1>{text("home_title")}</h1>'
        f'<p>{text("home_subtitle")}</p>'
        '</div>'
        '<div class="hela-live-card">'
        f'<h3>🌿 {text("assistant_title")}</h3>'
        f'<div class="hela-live-row"><span>🌱 {text("stat_crops")}</span><strong>{len(CROPS)}</strong></div>'
        f'<div class="hela-live-row"><span>🧠 {text("stat_diseases")}</span><strong>{len(DISEASE_TOPICS)}</strong></div>'
        f'<div class="hela-live-row"><span>📍 {text("stat_districts")}</span><strong>{len(DISTRICT_LOCATIONS)}</strong></div>'
        f'<div class="hela-live-row"><span>🌐 {text("stat_languages")}</span><strong>{len(LANGUAGES)}</strong></div>'
        '</div></section>',
        unsafe_allow_html=True,
    )
    start_col, _ = st.columns([1, 4])
    with start_col:
        if st.button(
            f"{get_home_text(lang_code, 'get_started')} →",
            type="primary",
            key="home_get_started",
            use_container_width=True,
        ):
            st.session_state.auth_status = "landing"
            st.session_state.home_feature = None
            st.rerun()

    if st.session_state.home_feature:
        _render_home_feature(st.session_state.home_feature, lang_code)
        return

    st.markdown('<div id="analytics"></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hela-stat-strip">'
        f'<div class="hela-stat"><strong>{len(CROPS)}</strong><span>{text("stat_crops")}</span></div>'
        f'<div class="hela-stat"><strong>{len(DISEASE_TOPICS)}</strong><span>{text("stat_diseases")}</span></div>'
        f'<div class="hela-stat"><strong>{len(DISTRICT_LOCATIONS)}</strong><span>{text("stat_districts")}</span></div>'
        f'<div class="hela-stat"><strong>{text("offline_value")}</strong><span>{text("stat_offline")}</span></div>'
        f'<div class="hela-stat"><strong>{len(LANGUAGES)}</strong><span>{text("stat_languages")}</span></div>'
        f'<div class="hela-stat"><strong>3</strong><span>{text("stat_methods")}</span></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div id="features"></div>', unsafe_allow_html=True)
    st.markdown(
        f'<h2 class="hela-home-section-title">{text("feature_heading")}</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<p class="hela-home-muted">{text("feature_subtitle")}</p>',
        unsafe_allow_html=True,
    )
    features = (
        ("disease", "🤖", "feature_disease_title", "feature_disease_desc"),
        ("chat", "💬", "feature_chat_title", "feature_chat_desc"),
        ("crops", "🌱", "feature_crops_title", "feature_crops_desc"),
        ("weather", "🌦️", "feature_weather_title", "feature_weather_desc"),
        ("news", "📣", "feature_news_title", "feature_news_desc"),
        ("environment", "🌎", "feature_environment_title", "feature_environment_desc"),
    )
    feature_columns = st.columns(3)
    for index, (feature_key, icon, title_key, description_key) in enumerate(features):
        title = get_home_text(lang_code, title_key)
        description = get_home_text(lang_code, description_key)
        with feature_columns[index % 3]:
            with st.container(border=True):
                st.markdown(
                    f'<div class="hela-feature-card"><div><div class="hela-feature-icon">{icon}</div>'
                    f'<h3>{html.escape(title)}</h3><p>{html.escape(description)}</p></div></div>',
                    unsafe_allow_html=True,
                )
                if st.button(
                    f"{get_home_text(lang_code, 'explore')} {title} →",
                    key=f"open_feature_{feature_key}",
                    use_container_width=True,
                ):
                    st.session_state.home_feature = feature_key
                    st.rerun()

    st.markdown('<div id="how-it-works"></div>', unsafe_allow_html=True)
    process_steps = (
        ("🌾", "process_crop_title", "process_crop_body"),
        ("📷", "process_share_title", "process_share_body"),
        ("🤖", "process_advice_title", "process_advice_body"),
        ("🌿", "process_action_title", "process_action_body"),
    )
    step_html = "".join(
        '<div class="hela-process-step">'
        f'<div class="hela-process-node">{icon}</div>'
        f'<b>{text(title_key)}</b><p>{text(body_key)}</p></div>'
        for icon, title_key, body_key in process_steps
    )
    st.markdown(
        '<section class="hela-process-panel">'
        f'<h2>{text("process_heading")}</h2>'
        f'<p>{text("process_intro")}</p>'
        f'<div class="hela-process-grid">{step_html}</div>'
        '</section>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="hela-offline-note">{text("home_account_note")}</div>',
        unsafe_allow_html=True,
    )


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
    client = get_client(api_key, timeout_ms=90_000)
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
) -> int | None:
    """Save chat messages to SQLite only when signed in (never in guest mode)."""
    if st.session_state.auth_status != "authenticated" or not st.session_state.current_user:
        return None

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
    assistant_message_id = add_message(
        conversation_id=conv_id,
        role="assistant",
        text=assistant_msg.get("text", ""),
        tts_bytes=assistant_msg.get("tts_bytes"),
        tts_error=assistant_msg.get("tts_error"),
    )
    if interaction_id:
        update_conversation_interaction(conv_id, interaction_id)
    return assistant_message_id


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
    chili_prediction: ChiliPrediction | None = None,
) -> None:
    if not api_key.strip():
        st.error(get_text(lang_code, "api_key_missing"))
        return

    if not user_text.strip() and not image_bytes and not audio_bytes:
        st.warning(get_text(lang_code, "need_input_warning"))
        return

    if crop_key == "chilli" and image_bytes and chili_prediction is None:
        st.error(
            get_text(lang_code, "chili_model_error").format(
                err="Please upload the chilli image again so it can be classified."
            )
        )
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
    if chili_prediction is not None:
        class_key = f"chili_class_{chili_prediction.label.casefold()}"
        condition = get_text(lang_code, class_key)
        if condition == class_key:
            condition = chili_prediction.label
        prediction_note = (
            get_text(lang_code, "chili_prediction").format(condition=condition)
            + " · "
            + get_text(lang_code, "chili_confidence").format(
                confidence=chili_prediction.confidence * 100
            )
        )
        display_text = f"{display_text}\n{prediction_note}" if display_text else prediction_note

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
            if crop_key == "chilli" and image_bytes and chili_prediction is not None:
                reply_text, new_interaction_id = ask_chili_disease_advice(
                    client,
                    lang_code=lang_code,
                    uploaded_docs=docs,
                    predicted_class=chili_prediction.label,
                    confidence=chili_prediction.confidence,
                    uncertain=chili_prediction.uncertain,
                    user_text=user_text,
                    conversation_history=conversation_history,
                )
            else:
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

    assistant_msg = {
        "role": "assistant",
        "text": reply_text,
        "tts_bytes": None,
        "tts_error": None,
        "_local_id": uuid4().hex,
    }
    st.session_state.messages.append(assistant_msg)

    db_message_id = _persist_turn_if_logged_in(
        crop_key=crop_key,
        lang_code=lang_code,
        user_msg=user_msg,
        assistant_msg=assistant_msg,
        raw_user_text=user_text,
        interaction_id=st.session_state.interaction_id,
    )
    try:
        future = _get_tts_executor().submit(synthesize_speech, reply_text, lang_code)
    except Exception as exc:
        assistant_msg["tts_error"] = str(exc)
        if db_message_id is not None:
            update_message_tts(db_message_id, tts_bytes=None, tts_error=str(exc))
    else:
        st.session_state.pending_tts_jobs[assistant_msg["_local_id"]] = {
            "future": future,
            "db_message_id": db_message_id,
        }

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
    auth_card_background = (
        "rgba(25, 34, 27, 0.97)"
        if st.session_state.theme == "dark"
        else "rgba(255, 255, 255, 0.97)"
    )
    auth_card_border = (
        "rgba(104, 132, 105, 0.75)"
        if st.session_state.theme == "dark"
        else "rgba(255, 255, 255, 0.92)"
    )
    auth_label_color = "#e7efe8" if st.session_state.theme == "dark" else "#163d24"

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
                background: {auth_card_background} !important;
                border: 1px solid {auth_card_border} !important;
                border-radius: 20px !important;
                box-shadow: 0 18px 44px rgba(8, 28, 14, 0.34) !important;
                padding: 0.45rem 0.55rem !important;
            }}
            .st-key-auth_lang_card label,
            .st-key-auth_main_card label,
            .st-key-auth_main_card [data-baseweb="tab"] {{
                color: {auth_label_color} !important;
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
                get_home_text(st.session_state.lang_code, "language_label"),
                options=lang_keys,
                index=lang_keys.index(st.session_state.lang_code),
                format_func=lambda k: LANGUAGES[k]["label"],
                key="auth_lang_select",
            )
            if chosen_lang != st.session_state.lang_code:
                st.session_state.lang_code = chosen_lang
                st.rerun()
            _render_theme_toggle(st.session_state.lang_code, "auth_theme_toggle")

    if st.button(f"← {get_home_text(lang_code, 'back_home')}", key="auth_back_home"):
        st.session_state.auth_status = "home"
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
                [
                    get_home_text(lang_code, "signin_tab"),
                    get_home_text(lang_code, "signup_tab"),
                ]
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
                                preferred_crop=st.session_state.crop_key,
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
if st.session_state.theme == "dark":
    st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)
effective_api_key = os.getenv("GEMINI_API_KEY", "").strip()
logo_data_uri = _find_logo_data_uri()

if st.session_state.auth_status == "home":
    _render_home_sidebar(logo_data_uri)
    _render_home_page(logo_data_uri)
    st.stop()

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
                <div class="hela-account-label">{html.escape(get_home_text(lang_code, 'guest_mode'))}</div>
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
        get_home_text(st.session_state.lang_code, "language_label"),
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
    _render_theme_toggle(lang_code, "app_theme_toggle")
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
    else get_home_text(lang_code, "guest_mode")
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
active_chili_prediction: ChiliPrediction | None = None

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
            st.session_state.chili_prediction_hash = None
            st.session_state.chili_prediction_crop = None
            st.session_state.chili_prediction = None
        else:
            raw_img_bytes = chosen_img.getvalue()
            img_hash = _bytes_hash(raw_img_bytes)
            if img_hash != st.session_state.photo_cleared_hash:
                active_image_bytes = raw_img_bytes
                active_image_mime = _detect_mime(chosen_img, "image/jpeg")
                st.image(active_image_bytes, use_container_width=True)
                st.success(get_text(lang_code, "photo_ready"))
                if crop_key == "chilli":
                    cached_prediction = st.session_state.chili_prediction
                    if (
                        st.session_state.chili_prediction_hash == img_hash
                        and st.session_state.chili_prediction_crop == crop_key
                        and isinstance(cached_prediction, ChiliPrediction)
                    ):
                        active_chili_prediction = cached_prediction
                    else:
                        try:
                            with st.spinner(get_text(lang_code, "analyzing")):
                                active_chili_prediction = predict_chili_condition(
                                    active_image_bytes
                                )
                        except ChiliModelError as exc:
                            st.session_state.chili_prediction_hash = None
                            st.session_state.chili_prediction_crop = None
                            st.session_state.chili_prediction = None
                            st.error(
                                get_text(lang_code, "chili_model_error").format(err=exc)
                            )
                        else:
                            st.session_state.chili_prediction_hash = img_hash
                            st.session_state.chili_prediction_crop = crop_key
                            st.session_state.chili_prediction = active_chili_prediction

                    if active_chili_prediction is not None:
                        class_key = (
                            "chili_class_" + active_chili_prediction.label.casefold()
                        )
                        condition = get_text(lang_code, class_key)
                        if condition == class_key:
                            condition = active_chili_prediction.label
                        st.info(
                            get_text(lang_code, "chili_prediction").format(
                                condition=condition
                            )
                        )
                        st.caption(
                            get_text(lang_code, "chili_confidence").format(
                                confidence=active_chili_prediction.confidence * 100
                            )
                        )
                        if active_chili_prediction.uncertain:
                            st.warning(get_text(lang_code, "chili_low_confidence"))
                if st.button(get_text(lang_code, "clear_photo"), key="clear_photo_btn"):
                    st.session_state.photo_cleared_hash = img_hash
                    st.session_state.chili_prediction_hash = None
                    st.session_state.chili_prediction_crop = None
                    st.session_state.chili_prediction = None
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
                    st.audio(test_audio, format="audio/wav")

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
        chili_prediction=active_chili_prediction,
    )
    st.rerun()

# --- Chatbot Mode ---
st.markdown(
    '<div class="hela-whatsapp-heading">'
    '<div class="hela-whatsapp-mark">🌿</div><div>'
    f'<strong>{html.escape(get_text(lang_code, "chat_section_title"))}</strong>'
    f'<small>{html.escape(get_home_text(lang_code, "chat_online_label"))}</small>'
    '</div></div>',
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
                    chili_prediction=active_chili_prediction,
                )
                st.rerun()

@st.fragment(run_every=1.0 if st.session_state.pending_tts_jobs else None)
def _render_chat_messages() -> None:
    pending_jobs = st.session_state.pending_tts_jobs
    completed_job = False
    for local_id, job in list(pending_jobs.items()):
        future = job["future"]
        if not future.done():
            continue
        try:
            tts_bytes = future.result()
            tts_error = None
        except Exception as exc:
            tts_bytes = None
            tts_error = str(exc)

        message = next(
            (
                item
                for item in st.session_state.messages
                if item.get("_local_id") == local_id
            ),
            None,
        )
        if message is not None:
            message["tts_bytes"] = tts_bytes
            message["tts_error"] = tts_error

        db_message_id = job["db_message_id"]
        if db_message_id is not None:
            update_message_tts(
                db_message_id,
                tts_bytes=tts_bytes,
                tts_error=tts_error,
            )
        del pending_jobs[local_id]
        completed_job = True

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
                    audio_format = (
                        "audio/wav"
                        if msg["tts_bytes"].startswith(b"RIFF")
                        else "audio/mp3"
                    )
                    st.audio(msg["tts_bytes"], format=audio_format)
                elif msg.get("tts_error"):
                    st.warning(get_text(lang_code, "tts_error").format(err=msg["tts_error"]))

    if completed_job and not pending_jobs:
        st.rerun()


_render_chat_messages()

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
        chili_prediction=active_chili_prediction,
    )
    st.rerun()

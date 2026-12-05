"""Localization strings and crop metadata for Hela Govi."""

LANGUAGES = {
    "si": {
        "label": "සිංහල (Sinhala)",
        "short_label": "සිංහල",
        "tts_lang": "si",
        "llm_name": "simple, natural spoken Sinhala (සරල කථන සිංහල)",
    },
    "ta": {
        "label": "தமிழ் (Tamil)",
        "short_label": "தமிழ்",
        "tts_lang": "ta",
        "llm_name": "simple, natural spoken Tamil (எளிய பேச்சுத் தமிழ்)",
    },
    "en": {
        "label": "English",
        "short_label": "English",
        "tts_lang": "en",
        "llm_name": "simple, farmer-friendly English",
    },
}

CROPS = {
    "paddy": {
        "en": "Paddy (Rice)",
        "si": "වී (Paddy)",
        "ta": "நெல் (Paddy)",
        "icon": "🌾",
    },
    "chilli": {
        "en": "Chilli",
        "si": "මිරිස් (Chilli)",
        "ta": "மிளகாய் (Chilli)",
        "icon": "🌶️",
    },
    "tea": {
        "en": "Tea",
        "si": "තේ (Tea)",
        "ta": "தேயிலை (Tea)",
        "icon": "🍃",
    },
}

UI_TEXT = {
    "en": {
        "app_title": "Hela Govi — Smart Crop Advisor",
        "app_subtitle": "Sri Lanka Department of Agriculture & TRI Guided Crop Assistant",
        "sidebar_settings": "Farmer Settings",
        "language_label": "Language / භාෂාව / மொழி",
        "crop_label": "Select Crop Type",
        "api_key_missing": "Gemini API key is not configured. Please add GEMINI_API_KEY to hela-govi/.env.",
        "new_chat_btn": "New Conversation",
        "guide_title": "How to Use",
        "guide_steps": [
            "Choose your language and crop type.",
            "Upload a leaf photo, scan with camera, or record a voice question.",
            "Read or listen to step-by-step advice.",
        ],
        "leaf_section": "Upload or Scan Leaf",
        "leaf_tip": "Use a clear, well-lit close-up of the affected leaf for accurate diagnosis.",
        "tab_upload": "Upload Photo",
        "tab_camera": "Scan with Camera",
        "camera_hint": "Camera stays off until you choose Scan with Camera.",
        "upload_label": "Upload a diseased leaf photo",
        "camera_label": "Take a photo of the crop leaf",
        "photo_ready": "Leaf photo attached for analysis",
        "clear_photo": "Remove Photo",
        "voice_section": "Voice Question",
        "voice_tip": "Speak naturally about leaf spots, pests, yellowing, or field symptoms.",
        "voice_label": "Record your question in Sinhala, Tamil, or English",
        "voice_ready": "Voice recording ready to send",
        "send_media_btn": "Analyze Leaf / Send Voice",
        "chat_section_title": "Crop Advisor Conversation",
        "chat_placeholder": "Ask a question... (e.g., I have a problem with leaf spots)",
        "welcome_title": "Ayubowan! Vanakkam! How can I help your farm today?",
        "welcome_body": (
            "Select your crop, attach a leaf photo or record your voice above, "
            "or tap a quick question below."
        ),
        "quick_prompts": [
            "I have a problem with my crop leaves",
            "What disease does this leaf show and how do I treat it?",
            "What safe pesticide practices does the DOA recommend?",
        ],
        "voice_only_label": "[Voice Question]",
        "photo_only_label": "[Leaf Photo Submitted]",
        "analyzing": "Consulting Sri Lanka DOA manuals...",
        "tts_caption": "Listen to Spoken Advice",
        "tts_error": "Could not generate audio playback: {err}",
        "need_input_warning": "Please attach a leaf photo, record a voice message, or type a question first.",
    },
    "si": {
        "app_title": "හෙළ ගොවි — කෘෂි උපදේශක",
        "app_subtitle": "ශ්‍රී ලංකා කෘෂිකර්ම දෙපාර්තමේන්තු උපදෙස් අනුව බෝග රෝග හඳුනාගැනීම",
        "sidebar_settings": "ගොවි සැකසුම්",
        "language_label": "භාෂාව / Language / மொழி",
        "crop_label": "බෝග වර්ගය තෝරන්න",
        "api_key_missing": "Gemini API යතුර සකසා නැත. කරුණාකර hela-govi/.env ගොනුවේ GEMINI_API_KEY එක් කරන්න.",
        "new_chat_btn": "නව සංවාදයක් අරඹන්න",
        "guide_title": "භාවිතා කරන ආකාරය",
        "guide_steps": [
            "ඔබේ භාෂාව සහ බෝග වර්ගය තෝරන්න.",
            "රෝගී පත්‍රයක ඡායාරූපයක් එක් කරන්න, කැමරාවෙන් ස්කෑන් කරන්න, හෝ හඬින් අසන්න.",
            "ලැබෙන උපදෙස් කියවන්න හෝ හඬින් අසන්න.",
        ],
        "leaf_section": "පත්‍ර ඡායාරූපය (උඩුගත හෝ ස්කෑන්)",
        "leaf_tip": "නිවැරදි හඳුනාගැනීම සඳහා හොඳ ආලෝකයකදී පැහැදිලි පත්‍ර ඡායාරූපයක් භාවිතා කරන්න.",
        "tab_upload": "ඡායාරූපය උඩුගත කරන්න",
        "tab_camera": "කැමරාවෙන් ස්කෑන් කරන්න",
        "camera_hint": "ඔබ 'කැමරාවෙන් ස්කෑන් කරන්න' තෝරන තුරු කැමරාව ක්‍රියාත්මක නොවේ.",
        "upload_label": "රෝගී පත්‍රයේ ඡායාරූපයක් තෝරන්න",
        "camera_label": "බෝග පත්‍රයේ ඡායාරූපයක් ගන්න",
        "photo_ready": "පත්‍ර ඡායාරූපය විශ්ලේෂණයට සූදානම්",
        "clear_photo": "ඡායාරූපය ඉවත් කරන්න",
        "voice_section": "හඬ පණිවිඩය",
        "voice_tip": "පත්‍ර කහ වීම, ලප, හෝ පළිබෝධ ගැටලු ගැන සරලව කතා කර විමසන්න.",
        "voice_label": "ඔබේ ගැටලුව සිංහල, දෙමළ හෝ ඉංග්‍රීසි භාෂාවෙන් පටිගත කරන්න",
        "voice_ready": "හඬ පණිවිඩය යැවීමට සූදානම්",
        "send_media_btn": "පත්‍රය / හඬ පණිවිඩය විමසන්න",
        "chat_section_title": "කෘෂි උපදේශක සංවාදය",
        "chat_placeholder": "ප්‍රශ්නයක් අසන්න... (උදා: මගේ වගාවේ ගැටලුවක් තියෙනවා)",
        "welcome_title": "ආයුබෝවන්! අද ඔබේ වගාවට උදව් කළ හැක්කේ කෙසේද?",
        "welcome_body": (
            "ඔබේ බෝගය තෝරා, ඉහතින් රෝගී පත්‍රයේ ඡායාරූපයක් හෝ හඬ පණිවිඩයක් එක් කරන්න, "
            "නැතහොත් පහත ප්‍රශ්නයක් තෝරන්න."
        ),
        "quick_prompts": [
            "මගේ වගාවේ පත්‍රවල ගැටලුවක් තියෙනවා",
            "මෙම පත්‍රයේ රෝගය කුමක්ද සහ එයට ප්‍රතිකාර මොනවාද?",
            "ආරක්ෂිත පළිබෝධනාශක භාවිතය ගැන කෘෂිකර්ම උපදෙස් මොනවාද?",
        ],
        "voice_only_label": "[හඬ පණිවිඩය]",
        "photo_only_label": "[පත්‍ර ඡායාරූපය යොමු කළා]",
        "analyzing": "කෘෂිකර්ම දෙපාර්තමේන්තු උපදෙස් පරීක්ෂා කරමින්...",
        "tts_caption": "හඬ පිළිතුර අසන්න",
        "tts_error": "හඬ පිළිතුර සෑදීමට නොහැකි විය: {err}",
        "need_input_warning": "කරුණාකර පත්‍ර ඡායාරූපයක්, හඬ පණිවිඩයක් හෝ ප්‍රශ්නයක් ඇතුළත් කරන්න.",
    },
    "ta": {
        "app_title": "ஹெல கொவி — பயிர் ஆலோசகர்",
        "app_subtitle": "இலங்கை விவசாயத் திணைக்கள வழிகாட்டலின் கீழ் பயிர் நோய் ஆலோசனை",
        "sidebar_settings": "விவசாயி அமைப்புகள்",
        "language_label": "மொழி / Language / භාෂාව",
        "crop_label": "பயிர் வகையைத் தேர்ந்தெடுக்கவும்",
        "api_key_missing": "Gemini API திறவுகோல் அமைக்கப்படவில்லை. hela-govi/.env கோப்பில் GEMINI_API_KEY ஐச் சேர்க்கவும்.",
        "new_chat_btn": "புதிய உரையாடல்",
        "guide_title": "பயன்படுத்தும் முறை",
        "guide_steps": [
            "உங்கள் மொழி மற்றும் பயிர் வகையைத் தேர்ந்தெடுக்கவும்.",
            "இலைப் புகைப்படத்தைப் பதிவேற்றவும், கேமராவில் ஸ்கேன் செய்யவும் அல்லது குரலில் கேட்கவும்.",
            "ஆலோசனையைப் படிக்கவும் அல்லது குரலாகக் கேட்கவும்.",
        ],
        "leaf_section": "இலை பதிவேற்றம் / ஸ்கேன்",
        "leaf_tip": "சரியான ஆலோசனைக்கு நல்ல வெளிச்சத்தில் தெளிவான இலைப் படத்தைப் பயன்படுத்தவும்.",
        "tab_upload": "புகைப்படம் பதிவேற்றுக",
        "tab_camera": "கேமராவில் ஸ்கேன் செய்க",
        "camera_hint": "நீங்கள் 'கேமராவில் ஸ்கேன் செய்க' என்பதைத் தேர்ந்தெடுக்கும் வரை கேமரா இயங்காது.",
        "upload_label": "நோயுற்ற இலையின் புகைப்படத்தைத் தேர்ந்தெடுக்கவும்",
        "camera_label": "பயிர் இலையின் புகைப்படத்தை எடுக்கவும்",
        "photo_ready": "இலை புகைப்படம் பகுப்பாய்விற்கு தயாராக உள்ளது",
        "clear_photo": "புகைப்படத்தை நீக்கு",
        "voice_section": "குரல் கேள்வி",
        "voice_tip": "இலைப் புள்ளிகள், மஞ்சள் நிறம் அல்லது பூச்சித் தாக்கம் பற்றி இயல்பாகப் பேசுங்கள்.",
        "voice_label": "உங்கள் கேள்வியை சிங்களம், தமிழ் அல்லது ஆங்கிலத்தில் பதிவு செய்யுங்கள்",
        "voice_ready": "குரல் பதிவு அனுப்பத் தயாராக உள்ளது",
        "send_media_btn": "புகைப்படம் / குரல் மூலம் கேளுங்கள்",
        "chat_section_title": "பயிர் ஆலோசகர் உரையாடல்",
        "chat_placeholder": "கேள்வி கேளுங்கள்... (எ.கா: என் பயிரில் ஒரு பிரச்சனை உள்ளது)",
        "welcome_title": "வணக்கம்! இன்று உங்கள் விவசாயத்திற்கு நான் எவ்வாறு உதவலாம்?",
        "welcome_body": (
            "உங்கள் பயிரைத் தேர்ந்தெடுத்து, மேலே இலைப் புகைப்படம் அல்லது குரல் பதிவைச் சேர்க்கவும், "
            "அல்லது கீழே உள்ள கேள்வியைத் தட்டவும்."
        ),
        "quick_prompts": [
            "என் பயிர் இலைகளில் ஒரு பிரச்சனை உள்ளது",
            "இந்த இலையில் உள்ள நோய் என்ன, அதற்கு என்ன சிகிச்சை செய்ய வேண்டும்?",
            "பாதுகாப்பான பூச்சிக்கொல்லி பயன்பாடு பற்றி விவசாயத் திணைக்கள ஆலோசனை என்ன?",
        ],
        "voice_only_label": "[குரல் கேள்வி]",
        "photo_only_label": "[இலை புகைப்படம் சமர்ப்பிக்கப்பட்டது]",
        "analyzing": "இலங்கை விவசாயத் திணைக்கள கையேடுகளை ஆராய்கிறது...",
        "tts_caption": "குரல் பதிலைக் கேளுங்கள்",
        "tts_error": "குரல் பதிலை உருவாக்க முடியவில்லை: {err}",
        "need_input_warning": "தயவுசெய்து இலைப் புகைப்படம், குரல் பதிவு அல்லது கேள்வியை உள்ளிடவும்.",
    },
}


def get_text(lang_code: str, key: str) -> str:
    """Return localized UI text with English fallback."""
    lang_map = UI_TEXT.get(lang_code, UI_TEXT["en"])
    return lang_map.get(key, UI_TEXT["en"].get(key, key))

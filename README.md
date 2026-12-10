# Hela Govi

Hela Govi is a Streamlit farming assistant for Sri Lankan farmers. It combines crop-specific guidance, leaf-image analysis, voice and text chat, local reference documents, weather information, and Sinhala, Tamil, and English support.

## What the application does

- **Crop advice:** Ask questions about paddy, chilli, or tea by typing, recording a voice question, or sharing a leaf photo.
- **Chilli leaf classifier:** A local TensorFlow Lite model analyzes chilli images and predicts one of five labels: `Curl`, `Healthy`, `Spot`, `Whitefly`, or `Yellowish`. It shows a model score and flags some results as uncertain. The score is not a calibrated accuracy measure.
- **Gemini advice:** After a chilli prediction, Gemini uses the predicted label and the available agriculture reference PDFs to generate farmer-friendly guidance. Gemini also handles general chat and image questions for the supported crops.
- **Voice:** Gemini transcribes recorded questions and generates spoken replies using Gemini text-to-speech (TTS).
- **Crop library:** Browse the three crops currently supported by the app: paddy, chilli, and tea.
- **Weather:** View current conditions and a three-day forecast for 25 Sri Lankan districts, using [Open-Meteo](https://open-meteo.com/).
- **Farming references and notices:** Browse and download selected local agriculture documents.
- **Environmental guidance:** Read practical reminders about soil, water, and beneficial insects.
- **Accounts and history:** Sign in to save conversations in the local database, or continue as a guest. Guest conversations are not written to the database.
- **Languages:** English, Sinhala, and Tamil.

### Home page and navigation

The home page keeps language and crop selectors in the left sidebar. **Get Started** opens the sign-in/create-account page, where users can also continue as a guest. The header links jump to Features, Analytics, and How it works.

The six feature cards open:

1. AI Disease Detector
2. AI Farming Chatbot
3. Crop Library
4. Live Weather
5. Farming Notices
6. Eco Farming Tips

The “From farm to decision” section summarizes the workflow: choose a crop, share a photo or voice recording or type a question, receive guidance, and choose a next step. A theme button switches between light and dark themes from the home, sign-in, and main-app sidebars.

### Important model scope

The on-device classifier is **only for chilli images**. It does not classify paddy or tea, and it does not identify every possible chilli problem. The model and `labels.txt` must be present in their expected locations. Model inference runs locally; Gemini explanations, voice transcription, and weather data require an internet connection. Gemini responses are AI-generated guidance, not a confirmed diagnosis or a substitute for advice from a local Agriculture Instructor.

## How image advice works

1. Select chilli and upload or capture a leaf image.
2. The local model resizes the image to 224 × 224, converts it to RGB `float32`, and preserves the 0–255 pixel range expected by the trained model.
3. Hela Govi displays the predicted label and model score. A low score or a small gap between the top two scores triggers an uncertainty warning.
4. When you submit the image, the app sends the prediction to Gemini along with the relevant conversation and the available reference PDFs.
5. Gemini is instructed to explain symptoms, possible causes, management, and prevention in the selected language, to avoid unsupported pesticide or treatment claims, and to recommend expert verification when appropriate.

The current uncertainty cutoffs are advisory heuristics, not thresholds established by a clinical or agricultural benchmark. No validated model-accuracy benchmark is currently reported.

## Reference documents and RAG

PDFs in `docs/` are used as document context for Gemini. When an advice request is made, the app uploads local PDFs through the Gemini File API and supplies them to the model as references. Active uploads are reused where possible.

This is **file-based document grounding**, not a local vector database or a separately maintained embeddings index. The app supplies its available PDFs as context and asks Gemini to base agricultural claims on them; this does not guarantee that every answer is correct or that every document is equally relevant.

The repository currently includes references covering:

- Chilli leaf curl complex, chilli leaf-curl management, and detection of chilli leaf curl virus.
- Pesticide management in Sri Lanka.
- Paddy blast.
- Tea blister blight.

You do **not** need to add more PDFs for the existing RAG flow to work. Add more only when you have reliable, current material that fills a real coverage gap—for example, official Department of Agriculture or Tea Research Institute guidance on a supported crop or chilli condition not adequately covered by the current references. Prefer authoritative, readable, non-duplicate documents; remove outdated or conflicting material. Adding PDFs can increase upload and model context usage, and more documents do not automatically improve answer quality.

To add references, place PDF files in `docs/`. They will be picked up by the app on a later Gemini advice request. Do not put secrets or private documents in this folder.

## Requirements

- Python 3.11 is recommended.
- A Gemini API key for chat, voice transcription, spoken replies, and PDF grounding.
- The supplied chilli model and labels:
  - `models/chili_model.tflite`
  - `labels/labels.txt`
- An internet connection for Gemini services, PDF uploads, and live weather.

## Run locally (Windows PowerShell)

From the repository root:

```powershell
py -3.11 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set your Gemini API key:

```dotenv
GEMINI_API_KEY=your_gemini_api_key_here
```

Keep `.env` and all credentials out of version control. Start the app with:

```powershell
.\venv\Scripts\python.exe -m streamlit run app.py
```

Open the URL printed by Streamlit (by default, `http://localhost:8501`) in your browser. Stop the local server with **Ctrl+C** in the PowerShell window.

Spoken replies use Gemini TTS with the same `GEMINI_API_KEY`; a separate Google Cloud service account is not required. The app generates WAV audio in the selected response language.

## Try the main workflows

1. Open Hela Govi and choose English, Sinhala, or Tamil.
2. Choose a crop from the selector or crop library.
3. For chilli, upload or capture a leaf photo to see the local model prediction. Submit it to request Gemini guidance.
4. For paddy or tea, use typed or recorded questions, or submit a crop image for Gemini-based advice. These crops do not use the on-device chilli classifier.
5. Open Weather to select a district and view its forecast.
6. Sign in if you want conversations saved in `data/hela_govi.db`; guest chats remain in the current app session.

## Run tests

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests
```

The tests cover service behavior, including chilli image preprocessing/inference and Gemini request construction. They do not measure real-world disease-classification accuracy or validate the agronomic correctness of Gemini responses.

## Project layout

```text
app.py                  Streamlit interface and application workflow
db.py                   Local SQLite users and signed-in conversation history
gemini_service.py       Gemini chat, chilli advice, and PDF File API integration
ml_service.py           Local LiteRT chilli image classifier
stt_service.py          Gemini speech transcription
tts_service.py          Gemini text-to-speech audio generation
i18n.py                 English, Sinhala, and Tamil interface text
hela_govi_logo.jpg      Hela Govi logo used in the app and browser tab
docs/                   Agriculture reference PDFs supplied to Gemini
models/                 Chilli TensorFlow Lite model
labels/                 Model class labels
tests/                  Automated service tests
```

## Notes

- Weather is supplied by Open-Meteo and is a forecast aid, not a substitute for official weather warnings.
- Model confidence is uncalibrated; always verify uncertain or serious crop problems with a qualified local agriculture officer.
- Never rely on AI-generated pesticide instructions without checking current Sri Lankan regulations and official guidance.

## Useful links

- [Open-Meteo](https://open-meteo.com/)
- [Gemini text-to-speech documentation](https://ai.google.dev/gemini-api/docs/speech-generation)

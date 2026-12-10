# Hela Govi

Hela Govi is a Streamlit crop-advice app with a public home page, account sign-in, guest access, and voice support.

## Home page features

- AI-assisted crop advice for paddy, chilli, and tea, using a leaf scan/photo, recorded voice question, or typed question.
- Crop library with the three crops currently configured in the app.
- Live current conditions and a three-day forecast for Sri Lanka's 25 districts, provided by [Open-Meteo](https://open-meteo.com/). Weather requires an internet connection.
- Farming notices with downloadable local Department of Agriculture and Tea Research Institute references.
- Eco-farming reminders for soil, water, and beneficial-insect care.
- Sinhala, Tamil, and English language options.

AI advice requires an internet connection and a configured `GEMINI_API_KEY`. Offline chilli disease detection is planned and will only work after a trained model is provided and integrated; it is not available yet. The app has no validated AI-accuracy benchmark. Weather is a forecast aid, not a substitute for official warnings.

## Run locally

From the repository folder in PowerShell:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `GEMINI_API_KEY` in `.env`. Recorded questions are transcribed by Gemini and do not require Google Cloud Speech-to-Text credentials. To enable Google Cloud Text-to-Speech playback, also:

1. Select a Google Cloud project, enable the Cloud Text-to-Speech API, and enable billing for the project.
2. Create a service-account JSON key with permission to call the Text-to-Speech API. Store the JSON file outside this repository.
3. Set `GOOGLE_APPLICATION_CREDENTIALS` in `.env` to the absolute path of that JSON file.

Then start the app:

```powershell
.\venv\Scripts\streamlit.exe run app.py
```

The app uses Google Application Default Credentials only for speech playback. If the credentials or API are unavailable, the speech test control shows the service error.

## Test voice support

In the app, select Sinhala, Tamil, or English in the language selector. In the voice-question panel, record a question. Gemini transcribes it automatically, and the transcript appears below the recording before you send it. Open **Test speech services** to retry transcription or test speech playback:

- **Retry transcription** asks Gemini to transcribe the recording again.
- **Play text with Google TTS** checks Text-to-Speech using the sample text for the selected language. The sample can be edited.

Voice questions sent to the crop advisor use the displayed Gemini transcript. Gemini replies are played using Google Cloud Text-to-Speech.

- [Cloud Text-to-Speech supported voices](https://cloud.google.com/text-to-speech/docs/list-voices-and-types)

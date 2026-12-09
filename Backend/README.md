# Text-to-Speech backend

Speech generation uses the `edge-tts` Python package to access Microsoft Edge's online text-to-speech service. It requires an internet connection but no Google Cloud account, API key, or billing setup. Text submitted for speech synthesis is sent to the online service.

The voice list is loaded dynamically and shows one selected male and one female voice per supported language, using only the person's name and gender in the selector. Availability can change with the online service.

## Install and run

From the `Backend` directory:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn main:app --reload
```

Keep the backend running while using speech generation. Open `http://127.0.0.1:8000/` to use the frontend served by the backend, or open the frontend file separately for local development.

## Deploy to Render

The root `render.yaml` defines a single web service that serves both the frontend and API. Push the project to a Git repository, then create a Blueprint in Render and select that repository. Render will use the build and start commands in `render.yaml`; the `/health` endpoint is configured as the health check.

The service needs outbound internet access for Edge TTS. The generated audio is stored on the service's local filesystem, so it is temporary and may be removed when Render restarts or redeploys the service.

# Text-to-Speech API Documentation

## Base URLs

| Environment | Base URL |
| --- | --- |
| Local | `http://127.0.0.1:8000` |
| Render | `https://text-to-speech-application-1-t2p2.onrender.com` |

Interactive API documentation is available at `/docs`, and the OpenAPI schema is at `/openapi.json`.

## Authentication

No API key or authentication is required. The service needs an internet connection to access Edge TTS. Text submitted for synthesis is sent to Microsoft's online speech service.

## `GET /api/voices`

Returns the currently available voice choices for supported languages. Voice availability comes from Edge TTS and may change.

### Success response

HTTP `200 OK`

```json
{
  "voices": [
    {
      "language": "en-US",
      "label": "English (US)",
      "voices": [
        {
          "id": "en-US-AndrewNeural",
          "name": "Andrew (Male)",
          "gender": "Male"
        },
        {
          "id": "en-US-AnaNeural",
          "name": "Ana (Female)",
          "gender": "Female"
        }
      ]
    }
  ]
}
```

The configured language codes are `en-US`, `hi-IN`, `gu-IN`, `mr-IN`, `es-ES`, `fr-FR`, and `de-DE`. Use the returned voice `id` in `POST /api/tts`; do not assume voice IDs are permanently fixed.

### Provider/network failure

HTTP `502 Bad Gateway`

```json
{
  "detail": "Could not load voices from Edge TTS. Check your internet connection and try again."
}
```

## `POST /api/tts`

Validates the text, language, and voice, then generates an MP3 file.

### Request body

Content type: `application/json`

```json
{
  "text": "Hello from the Text-to-Speech application.",
  "language": "en-US",
  "voice": "en-US-AndrewNeural"
}
```

All fields are required.

| Field | Type | Constraints |
| --- | --- | --- |
| `text` | string | 1-500 characters; cannot be blank or whitespace only |
| `language` | string | 2-20 characters; must be a supported language code |
| `voice` | string | 1-100 characters; must be available for the selected language |

### Success response

HTTP `200 OK`

```json
{
  "success": true,
  "audio_url": "/audio/0123456789abcdef0123456789abcdef.mp3",
  "message": "Audio generated successfully."
}
```

`audio_url` is a path relative to the same base URL. Fetch it to retrieve the generated audio.

### Errors

| Status | Meaning | Example response |
| --- | --- | --- |
| `400 Bad Request` | Unsupported language or voice not valid for the language | `{"detail":"Unsupported language: 'xx-XX'."}` |
| `422 Unprocessable Entity` | Missing fields, invalid field lengths, blank text, or text over 500 characters | FastAPI validation error response |
| `502 Bad Gateway` | Edge TTS provider or network failure | `{"detail":"Edge TTS could not generate the audio. Check your internet connection and try again."}` |

## `GET /audio/{filename}`

Fetches an MP3 using the path returned in the `audio_url` field.

Example: `GET /audio/0123456789abcdef0123456789abcdef.mp3`

Successful responses contain `audio/mpeg`. Generated audio is stored on the service's local filesystem and may be removed when Render restarts or redeploys the service.

## `GET /health`

Health check used by Render.

### Success response

HTTP `200 OK`

```json
{
  "status": "ok"
}
```

The implemented path is `/health` (not `/api/health`).

## PowerShell example

```powershell
$BaseUrl = "https://text-to-speech-application-1-t2p2.onrender.com"

# List voices and select a voice ID returned by the response.
$voices = Invoke-RestMethod -Uri "$BaseUrl/api/voices"

# Generate audio.
$body = @{
    text = "Hello from the Text-to-Speech application."
    language = "en-US"
    voice = "en-US-AndrewNeural"
} | ConvertTo-Json

$result = Invoke-RestMethod `
    -Uri "$BaseUrl/api/tts" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body

# Download the generated MP3.
Invoke-WebRequest `
    -UseBasicParsing `
    -Uri "$BaseUrl$($result.audio_url)" `
    -OutFile ".\speech.mp3"
```

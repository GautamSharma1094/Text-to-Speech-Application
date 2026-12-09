import os
import uuid
from pathlib import Path
from typing import Any

import edge_tts


BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = BASE_DIR / os.getenv("AUDIO_DIR", "generated_audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

SUPPORTED_LANGUAGES = {
    "en-US": "English (US)",
    "hi-IN": "Hindi (India)",
    "gu-IN": "Gujarati (India)",
    "mr-IN": "Marathi (India)",
    "es-ES": "Spanish (Spain)",
    "fr-FR": "French (France)",
    "de-DE": "German (Germany)",
}

_voice_cache: tuple[dict[str, Any], ...] | None = None


async def _get_edge_voices() -> tuple[dict[str, Any], ...]:
    global _voice_cache
    if _voice_cache is None:
        _voice_cache = tuple(await edge_tts.list_voices())
    return _voice_cache


def _gender_label(voice: dict[str, Any]) -> str | None:
    gender = voice.get("Gender")
    return gender if gender in {"Female", "Male"} else None


def _voices_for_language(
    language: str,
    edge_voices: tuple[dict[str, Any], ...],
) -> list[dict[str, str]]:
    selected_voices = []
    for gender in ("Male", "Female"):
        candidates = [
            voice
            for voice in edge_voices
            if voice.get("Locale") == language
            and _gender_label(voice) == gender
            and voice.get("ShortName")
        ]
        if not candidates:
            continue

        voice = min(
            candidates,
            key=lambda candidate: (
                "Multilingual" in candidate["ShortName"],
                candidate["ShortName"],
            ),
        )
        voice_id = voice["ShortName"]
        display_name = voice_id[len(language) + 1:] if voice_id.startswith(f"{language}-") else voice_id
        for suffix in ("MultilingualNeural", "Neural"):
            if display_name.endswith(suffix):
                display_name = display_name[:-len(suffix)]
                break

        selected_voices.append({
            "id": voice_id,
            "name": f"{display_name} ({gender})",
            "gender": gender,
        })

    return selected_voices


async def get_available_voices() -> list[dict]:
    result = []
    edge_voices = await _get_edge_voices()

    for language, label in SUPPORTED_LANGUAGES.items():
        voices = _voices_for_language(language, edge_voices)
        if voices:
            result.append({
                "language": language,
                "label": label,
                "voices": voices,
            })

    return result


async def validate_language_and_voice(language: str, voice: str) -> tuple[bool, str]:
    if language not in SUPPORTED_LANGUAGES:
        return False, f"Unsupported language: '{language}'."
    selected_voices = _voices_for_language(language, await _get_edge_voices())
    if voice not in {candidate["id"] for candidate in selected_voices}:
        return False, f"Voice '{voice}' is not valid for language '{language}'."
    return True, ""


async def generate_speech_file(text: str, voice: str) -> str:
    filename = f"{uuid.uuid4().hex}.mp3"
    output_path = AUDIO_DIR / filename

    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(output_path))

    return f"/audio/{filename}"

from aiohttp import ClientError
from edge_tts.exceptions import EdgeTTSException
from fastapi import APIRouter, HTTPException, status
from schemas.tts_schema import TTSRequest, TTSResponse
from services.tts_service import (
    generate_speech_file,
    get_available_voices,
    validate_language_and_voice,
)

router = APIRouter(prefix="/api", tags=["Text-to-Speech"])


@router.get("/voices")
async def list_voices() -> dict:
    try:
        return {"voices": await get_available_voices()}
    except (EdgeTTSException, ClientError, TimeoutError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not load voices from Edge TTS. Check your internet connection and try again.",
        ) from exc


@router.post("/tts", response_model=TTSResponse, status_code=status.HTTP_200_OK)
async def create_speech(payload: TTSRequest) -> TTSResponse:
    try:
        is_valid, error_message = await validate_language_and_voice(
            language=payload.language,
            voice=payload.voice,
        )
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_message,
            )

        audio_url = await generate_speech_file(
            text=payload.text,
            voice=payload.voice,
        )
    except (EdgeTTSException, ClientError, TimeoutError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Edge TTS could not generate the audio. Check your internet connection and try again.",
        ) from exc

    return TTSResponse(
        success=True,
        audio_url=audio_url,
        message="Audio generated successfully.",
    )

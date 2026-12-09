import unittest
from unittest.mock import AsyncMock, patch

from aiohttp import ClientError
from edge_tts.exceptions import NoAudioReceived
from fastapi import HTTPException
from pydantic import ValidationError

from routers import tts as tts_router
from schemas.tts_schema import TTSRequest


class TtsRequestTests(unittest.TestCase):
    def test_text_limit_accepts_500_and_rejects_501_characters(self):
        valid = TTSRequest(
            text="a" * 500,
            language="en-US",
            voice="en-US-AvaNeural",
        )
        self.assertEqual(len(valid.text), 500)

        with self.assertRaises(ValidationError):
            TTSRequest(
                text="a" * 501,
                language="en-US",
                voice="en-US-AvaNeural",
            )

    def test_blank_text_is_rejected(self):
        with self.assertRaises(ValidationError):
            TTSRequest(
                text="   ",
                language="en-US",
                voice="en-US-AvaNeural",
            )


class TtsRouterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.payload = TTSRequest(
            text="Hello",
            language="en-US",
            voice="en-US-AvaNeural",
        )

    async def test_successful_request_returns_audio_url(self):
        with (
            patch.object(
                tts_router,
                "validate_language_and_voice",
                new=AsyncMock(return_value=(True, "")),
            ),
            patch.object(
                tts_router,
                "generate_speech_file",
                new=AsyncMock(return_value="/audio/test.mp3"),
            ),
        ):
            response = await tts_router.create_speech(self.payload)

        self.assertTrue(response.success)
        self.assertEqual(response.audio_url, "/audio/test.mp3")

    async def test_invalid_voice_returns_bad_request(self):
        with patch.object(
            tts_router,
            "validate_language_and_voice",
            new=AsyncMock(return_value=(False, "Invalid voice.")),
        ):
            with self.assertRaises(HTTPException) as raised:
                await tts_router.create_speech(self.payload)

        self.assertEqual(raised.exception.status_code, 400)
        self.assertEqual(raised.exception.detail, "Invalid voice.")

    async def test_provider_failure_returns_gateway_error(self):
        with (
            patch.object(
                tts_router,
                "validate_language_and_voice",
                new=AsyncMock(return_value=(True, "")),
            ),
            patch.object(
                tts_router,
                "generate_speech_file",
                new=AsyncMock(side_effect=NoAudioReceived("No audio received.")),
            ),
        ):
            with self.assertRaises(HTTPException) as raised:
                await tts_router.create_speech(self.payload)

        self.assertEqual(raised.exception.status_code, 502)
        self.assertIn("Edge TTS could not generate", raised.exception.detail)

    async def test_voice_discovery_network_error_returns_gateway_error(self):
        with patch.object(
            tts_router,
            "get_available_voices",
            new=AsyncMock(side_effect=ClientError("offline")),
        ):
            with self.assertRaises(HTTPException) as raised:
                await tts_router.list_voices()

        self.assertEqual(raised.exception.status_code, 502)
        self.assertIn("Check your internet connection", raised.exception.detail)


if __name__ == "__main__":
    unittest.main()

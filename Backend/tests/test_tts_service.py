import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from services import tts_service


class TtsServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.female_voice = {
            "Locale": "en-US",
            "ShortName": "en-US-AvaNeural",
            "Gender": "Female",
        }
        self.male_voice = {
            "Locale": "en-US",
            "ShortName": "en-US-AndrewNeural",
            "Gender": "Male",
        }
        self.multilingual_male_voice = {
            "Locale": "en-US",
            "ShortName": "en-US-AndrewMultilingualNeural",
            "Gender": "Male",
        }
        self.alternate_female_voice = {
            "Locale": "en-US",
            "ShortName": "en-US-ZoeNeural",
            "Gender": "Female",
        }
        self.neutral_voice = {
            "Locale": "en-US",
            "ShortName": "en-US-NeutralVoice",
            "Gender": "Neutral",
        }

    async def test_available_voices_use_service_names_and_reported_gender(self):
        with patch.object(
            tts_service,
            "_get_edge_voices",
            new=AsyncMock(
                return_value=(
                    self.female_voice,
                    self.male_voice,
                    self.multilingual_male_voice,
                    self.alternate_female_voice,
                    self.neutral_voice,
                )
            ),
        ):
            voices = await tts_service.get_available_voices()

        english = next(item for item in voices if item["language"] == "en-US")
        self.assertEqual(
            english["voices"],
            [
                {
                    "id": "en-US-AndrewNeural",
                    "name": "Andrew (Male)",
                    "gender": "Male",
                },
                {
                    "id": "en-US-AvaNeural",
                    "name": "Ava (Female)",
                    "gender": "Female",
                },
            ],
        )

    async def test_voice_validation_rejects_a_voice_from_another_language(self):
        with patch.object(
            tts_service,
            "_get_edge_voices",
            new=AsyncMock(return_value=(self.female_voice,)),
        ):
            valid, message = await tts_service.validate_language_and_voice(
                "fr-FR",
                "en-US-AvaNeural",
            )

        self.assertFalse(valid)
        self.assertIn("not valid", message)

    async def test_voice_validation_rejects_additional_gender_variants(self):
        with patch.object(
            tts_service,
            "_get_edge_voices",
            new=AsyncMock(
                return_value=(self.female_voice, self.alternate_female_voice)
            ),
        ):
            valid, message = await tts_service.validate_language_and_voice(
                "en-US",
                "en-US-ZoeNeural",
            )

        self.assertFalse(valid)
        self.assertIn("not valid", message)

    async def test_synthesis_saves_mp3_bytes_using_selected_voice(self):
        communicate = Mock()

        async def save_audio(path):
            Path(path).write_bytes(b"mp3-audio")

        communicate.save = AsyncMock(side_effect=save_audio)
        with tempfile.TemporaryDirectory() as temp_dir:
            with (
                patch.object(
                    tts_service.edge_tts,
                    "Communicate",
                    return_value=communicate,
                ) as communicate_factory,
                patch.object(tts_service, "AUDIO_DIR", Path(temp_dir)),
            ):
                audio_url = await tts_service.generate_speech_file(
                    "Hello",
                    "en-US-AvaNeural",
                )

            audio_path = Path(temp_dir) / audio_url.rsplit("/", 1)[-1]
            self.assertTrue(audio_path.is_file())
            self.assertEqual(audio_path.read_bytes(), b"mp3-audio")

        communicate_factory.assert_called_once_with("Hello", "en-US-AvaNeural")
        communicate.save.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()

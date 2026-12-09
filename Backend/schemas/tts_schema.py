from pydantic import BaseModel, Field, field_validator


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    language: str = Field(..., min_length=2, max_length=20)
    voice: str = Field(..., min_length=1, max_length=100)

    @field_validator("text")
    @classmethod
    def validate_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(
                "Text cannot be empty or contain only whitespace.")
        return cleaned


class TTSResponse(BaseModel):
    success: bool
    audio_url: str
    message: str | None = None

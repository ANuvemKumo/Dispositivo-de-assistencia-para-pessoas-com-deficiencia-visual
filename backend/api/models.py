from datetime import datetime
from pydantic import BaseModel, Field


class AnalysisResult(BaseModel):
    success: bool = True
    timestamp: datetime
    people_detected: int
    faces_detected: int
    identities: list[dict] = Field(default_factory=list)
    colors: list[str]
    text_detected: list[str]
    message: str
    image_url: str | None = None
    processed_image_url: str | None = None
    audio_url: str | None = None
    processing_ms: float

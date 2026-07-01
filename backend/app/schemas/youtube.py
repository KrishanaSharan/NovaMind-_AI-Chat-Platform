from pydantic import BaseModel


class YouTubeSummarizeRequest(BaseModel):
    youtube_url: str
    user_requirement: str = "Summarize this video in simple English with key points"
    model: str = "gemini"
    ai_model: str = "gemini-2.5-flash"


class YouTubeSummarizeResponse(BaseModel):
    title: str
    summary: str
    key_points: list[str] = []
    timestamps: list[str] = []
    frame_timestamps: list[int] = []
    raw_summary: str = ""


class YouTubeCaptureRequest(BaseModel):
    youtube_url: str
    timestamps: list[int]


class FrameImage(BaseModel):
    time: int
    image: str


class YouTubeCaptureResponse(BaseModel):
    success: bool
    images: list[FrameImage] = []

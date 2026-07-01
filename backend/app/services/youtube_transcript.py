import re
from youtube_transcript_api import YouTubeTranscriptApi
from fastapi import HTTPException


def extract_video_id(url: str) -> str:
    patterns = [
        r"(?:v=|/v/|youtu\.be/|/embed/|/shorts/)([A-Za-z0-9_-]{11})",
        r"^([A-Za-z0-9_-]{11})$",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise HTTPException(status_code=400, detail="Invalid YouTube URL. Could not extract video ID.")


_api = YouTubeTranscriptApi()


def get_transcript(video_id: str) -> tuple[str, list[dict]]:
    try:
        transcript_list = _api.list(video_id)
        transcript = transcript_list.find_transcript(["hi", "en", "auto"])
        fetched = transcript.fetch()
        segments = [
            {
                "text": s.text,
                "start": s.start,
                "duration": s.duration,
            }
            for s in fetched.snippets
        ]
        full_text = " ".join(s["text"] for s in segments)
        return full_text, segments
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not fetch transcript for this video. It may not have captions available. ({str(exc)})",
        )

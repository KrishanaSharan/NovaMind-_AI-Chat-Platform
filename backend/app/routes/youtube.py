from fastapi import APIRouter, HTTPException, Request
from app.schemas.youtube import (
    YouTubeSummarizeRequest,
    YouTubeSummarizeResponse,
    YouTubeCaptureRequest,
    YouTubeCaptureResponse,
)
from app.services.youtube_transcript import extract_video_id, get_transcript
from app.services.youtube_summary import generate_summary, parse_frame_timestamps
from app.services.youtube_downloader import download_video, cleanup_video
from app.services.frame_capture import capture_frames

router = APIRouter()


@router.post("/summarize", response_model=YouTubeSummarizeResponse)
async def summarize_video(req: YouTubeSummarizeRequest):
    video_id = extract_video_id(req.youtube_url)
    transcript_text, segments = get_transcript(video_id)

    if not transcript_text.strip():
        raise HTTPException(status_code=400, detail="No transcript text found for this video.")

    transcript_for_ai = transcript_text[:25000]

    raw_summary = await generate_summary(
        transcript=transcript_for_ai,
        user_requirement=req.user_requirement,
        provider=req.model,
        model=req.ai_model,
    )

    key_points = []
    timestamps = []
    for line in raw_summary.split("\n"):
        stripped = line.strip().lstrip("-*")
        if stripped and stripped[0].isdigit() and ":" in stripped[:10]:
            timestamps.append(stripped)
        elif stripped.startswith(("- ", "* ", "•")):
            key_points.append(stripped.lstrip("-* •").strip())

    frame_timestamps = parse_frame_timestamps(raw_summary)

    title = f"YouTube Video ({video_id})"

    return YouTubeSummarizeResponse(
        title=title,
        summary=raw_summary[:1000],
        key_points=key_points[:15],
        timestamps=timestamps[:20],
        frame_timestamps=frame_timestamps,
        raw_summary=raw_summary,
    )


@router.post("/capture-frames", response_model=YouTubeCaptureResponse)
async def capture_youtube_frames(req: YouTubeCaptureRequest, request: Request):
    extract_video_id(req.youtube_url)

    if not req.timestamps:
        raise HTTPException(status_code=400, detail="No timestamps provided.")

    base_url = str(request.base_url).rstrip("/")

    video_path = None
    try:
        video_path = download_video(req.youtube_url)
        frames = capture_frames(video_path, req.timestamps)

        images = []
        for f in frames:
            images.append({
                "time": f["time"],
                "image": f"{base_url}/static/youtube_frames/{f['image_name']}",
            })

        return YouTubeCaptureResponse(success=True, images=images)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Frame capture failed: {str(exc)}")
    finally:
        if video_path:
            cleanup_video(video_path)

import cv2
import uuid
from pathlib import Path

FRAMES_DIR = Path("static") / "youtube_frames"


def capture_frames(video_path: str, timestamps: list[int]) -> list[dict]:
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)

    video = cv2.VideoCapture(video_path)
    results = []

    for sec in timestamps:
        image_name = f"frame_{uuid.uuid4().hex}.jpg"
        output_path = str(FRAMES_DIR / image_name)

        video.set(cv2.CAP_PROP_POS_MSEC, sec * 1000)
        success, frame = video.read()

        if success:
            cv2.imwrite(output_path, frame)
            results.append({"time": sec, "image_name": image_name})

    video.release()
    return results

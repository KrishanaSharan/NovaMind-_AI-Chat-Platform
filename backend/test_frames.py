import sys
sys.path.insert(0, ".")
from app.services.youtube_downloader import download_video, cleanup_video
from app.services.frame_capture import capture_frames, FRAMES_DIR
import os

video_path = None
try:
    video_path = download_video("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    print(f"Downloaded to {video_path}")
    print(f"File size: {os.path.getsize(video_path)} bytes")

    timestamps = [10, 30, 60]
    frames = capture_frames(video_path, timestamps)
    print(f"Captured {len(frames)} frames:")
    for f in frames:
        full_path = FRAMES_DIR / f["image_name"]
        print(f"  time={f['time']}s -> {f['image_name']} ({full_path.exists()}, {os.path.getsize(str(full_path))} bytes)")

except Exception as e:
    print(f"ERROR: {e}")
finally:
    if video_path:
        cleanup_video(video_path)
        print("Cleaned up video file")

# Run inside backend directory
import sys
sys.path.insert(0, ".")
from app.services.youtube_downloader import download_video, cleanup_video

try:
    path = download_video("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    print(f"SUCCESS: {path}")
    cleanup_video(path)
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")

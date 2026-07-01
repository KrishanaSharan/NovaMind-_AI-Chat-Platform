import sys
sys.path.insert(0, ".")
from app.services.youtube_downloader import download_video, cleanup_video
import os

try:
    path = download_video("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    print(f"SUCCESS: Downloaded to {path}")
    print(f"File size: {os.path.getsize(path)} bytes")
    cleanup_video(path)
except Exception as e:
    print(f"ERROR: {e}")

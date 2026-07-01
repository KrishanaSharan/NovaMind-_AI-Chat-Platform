import yt_dlp
import uuid
import os
from pathlib import Path

DENO_PATH = (
    os.environ.get("DENO_EXECUTABLE")
    or str(
        Path(
            os.environ.get("LOCALAPPDATA", "")
        ) / "Microsoft" / "WinGet" / "Packages" / "DenoLand.Deno_Microsoft.Winget.Source_8wekyb3d8bbwe" / "deno.exe"
    )
)

TEMP_DIR = Path(__file__).resolve().parent.parent / "temp" / "videos"


def download_video(url: str) -> str:
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    video_id = uuid.uuid4().hex
    output_path = str(TEMP_DIR / f"{video_id}.mp4")

    ydl_opts = {
        "format": "best[ext=mp4]",
        "outtmpl": output_path,
        "quiet": True,
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Charset": "ISO-8859-1,utf-8;q=0.7,*;q=0.7",
        },
        "extractor_args": {
            "youtube": {
                "player_client": ["android"],
                "player_skip": ["webpage"],
            }
        },
        "js_runtimes": {
            "deno": {
                "executable": [DENO_PATH],
            }
        },
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    return output_path


def cleanup_video(path: str):
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass

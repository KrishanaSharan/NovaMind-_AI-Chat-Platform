import os
from dotenv import load_dotenv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "ai_chat_platform")
DATABASE_URL = os.getenv("DATABASE_URL", "")

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

SMTP_HOST = os.getenv("SMTP_HOST") or os.getenv("MAIL_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT") or os.getenv("MAIL_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER") or os.getenv("MAIL_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD") or os.getenv("MAIL_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM") or os.getenv("MAIL_FROM_ADDRESS", "no-reply@example.com")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME") or os.getenv("MAIL_FROM_NAME", "")
SMTP_ENCRYPTION = (os.getenv("SMTP_ENCRYPTION") or os.getenv("MAIL_ENCRYPTION", "tls")).lower()
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5500")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
SEEDREAM_API_KEY = os.getenv("SEEDREAM_API_KEY", "").strip()
POLLINATIONS_API_KEY = (os.getenv("POLLINATIONS_API_KEY") or SEEDREAM_API_KEY).strip()

UPLOAD_DIR = os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads"))
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

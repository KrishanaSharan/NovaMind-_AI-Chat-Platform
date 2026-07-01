from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError
from sqlalchemy import inspect, text

from app.database import Base, engine, SessionLocal
from app.routes import auth, chats, admin, pdfs, images, voice, health, youtube
from app.middleware.security import setup_security
from app.models.user import AdminUser
from app.utils.auth_utils import get_password_hash

app = FastAPI(title="AI Chat Platform", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

setup_security(app)

try:
    Base.metadata.create_all(bind=engine)
except OperationalError as exc:
    print(f"Database unavailable at startup: {exc}")


def ensure_user_security_columns():
    try:
        inspector = inspect(engine)
        columns = {column["name"] for column in inspector.get_columns("users")}
        with engine.begin() as connection:
            if "two_factor_secret" not in columns:
                connection.execute(text("ALTER TABLE users ADD COLUMN two_factor_secret VARCHAR(64)"))
            if "two_factor_enabled" not in columns:
                if engine.dialect.name == "sqlite":
                    connection.execute(text("ALTER TABLE users ADD COLUMN two_factor_enabled BOOLEAN DEFAULT 0"))
                else:
                    connection.execute(text("ALTER TABLE users ADD COLUMN two_factor_enabled BOOLEAN DEFAULT FALSE"))
    except Exception as exc:
        print(f"2FA column bootstrap skipped: {exc}")


ensure_user_security_columns()


@app.on_event("startup")
def create_default_admin():
    db: Session = SessionLocal()
    try:
        admin = db.query(AdminUser).first()
        if not admin:
            db.add(AdminUser(username="admin", password_hash=get_password_hash("admin123")))
            db.commit()
    except OperationalError as exc:
        print(f"Admin bootstrap skipped because database is unavailable: {exc}")
    finally:
        db.close()


app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(chats.router, prefix="/api/chats", tags=["chats"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(pdfs.router, prefix="/api/pdfs", tags=["pdfs"])
app.include_router(images.router, prefix="/api/images", tags=["images"])
app.include_router(voice.router, prefix="/api/voice", tags=["voice"])
app.include_router(health.router, prefix="/api/health", tags=["health"])
app.include_router(youtube.router, prefix="/api/youtube", tags=["youtube"])

@app.get("/", response_class=HTMLResponse)
def root():
    return "AI Chat Platform API"

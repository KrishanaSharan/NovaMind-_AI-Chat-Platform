from collections import defaultdict

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from app.database import get_db
from app.models.user import Chat, Message, ModelUsage
from app.schemas.chat import ChatCreate, MessageCreate, MessageOut
from app.utils.auth_utils import decode_access_token
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.services.ai_service import get_ai_response

router = APIRouter()
security = HTTPBearer()
GUEST_MESSAGE_LIMIT = 20
guest_message_counts = defaultdict(int)
AVAILABLE_MODELS = {
    "gemini": {
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.5-pro",
    },
    "groq": {
        "llama-3.1-8b-instant",
        "llama-3.3-70b-versatile",
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
    },
    "openrouter": {
        "openrouter/free",
    },
    "ollama": {
        "llama3.2",
        "mistral:latest",
        "qwen2.5",
        "mistral",
    },
}


def resolve_model(payload: MessageCreate):
    provider = (payload.provider or "gemini").lower()
    model = payload.model or "gemini-2.5-flash"
    if provider not in AVAILABLE_MODELS or model not in AVAILABLE_MODELS[provider]:
        raise HTTPException(status_code=400, detail="Unsupported AI provider or model.")
    return provider, model


@router.post("/guest/messages")
async def send_guest_message(
    payload: MessageCreate,
    x_guest_id: str = Header(..., min_length=8, max_length=100),
):
    if guest_message_counts[x_guest_id] >= GUEST_MESSAGE_LIMIT:
        raise HTTPException(
            status_code=401,
            detail="Guest message limit reached. Please log in to continue.",
        )

    provider, model = resolve_model(payload)
    ai_reply = await get_ai_response(provider, model, payload.content)
    guest_message_counts[x_guest_id] += 1
    return {
        "reply": ai_reply,
        "messages_used": guest_message_counts[x_guest_id],
        "messages_remaining": GUEST_MESSAGE_LIMIT - guest_message_counts[x_guest_id],
    }


@router.get("/")
def list_chats(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload = decode_access_token(credentials.credentials)
    return db.query(Chat).filter(Chat.user_id == payload.get("user_id")).order_by(Chat.updated_at.desc()).all()


@router.post("/", response_model=dict)
def create_chat(payload: ChatCreate, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload_data = decode_access_token(credentials.credentials)
    chat = Chat(user_id=payload_data.get("user_id"), title=payload.title or "New Chat")
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return {"id": chat.id, "title": chat.title}


@router.post("/{chat_id}/messages")
async def send_message(chat_id: int, payload: MessageCreate, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload_data = decode_access_token(credentials.credentials)
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == payload_data.get("user_id")).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    user_message = Message(chat_id=chat_id, role="user", content=payload.content)
    if not chat.title or chat.title == "New Chat":
        clean_title = " ".join(payload.content.strip().split())
        chat.title = clean_title[:48] + ("…" if len(clean_title) > 48 else "")
    chat.updated_at = func.now()
    db.add(user_message)
    db.commit()
    provider, model = resolve_model(payload)
    ai_reply = await get_ai_response(provider, model, payload.content)
    assistant_message = Message(chat_id=chat_id, role="assistant", content=ai_reply)
    db.add(assistant_message)
    db.add(ModelUsage(user_id=payload_data.get("user_id"), provider=provider, model_name=model, tokens=100))
    db.commit()
    return {"reply": ai_reply, "chat_id": chat.id, "title": chat.title}


@router.get("/{chat_id}/messages")
def get_messages(chat_id: int, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload_data = decode_access_token(credentials.credentials)
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == payload_data.get("user_id")).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return db.query(Message).filter(Message.chat_id == chat_id).order_by(Message.created_at.asc()).all()


@router.put("/{chat_id}")
def rename_chat(chat_id: int, payload: dict, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload_data = decode_access_token(credentials.credentials)
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == payload_data.get("user_id")).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    chat.title = payload.get("title", chat.title)
    db.commit()
    return {"message": "Chat renamed"}


@router.delete("/{chat_id}")
def delete_chat(chat_id: int, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload_data = decode_access_token(credentials.credentials)
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == payload_data.get("user_id")).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    db.query(Message).filter(Message.chat_id == chat_id).delete()
    db.delete(chat)
    db.commit()
    return {"message": "Chat deleted"}

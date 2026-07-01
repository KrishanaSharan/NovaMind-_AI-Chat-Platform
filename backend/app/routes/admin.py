from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, LoginLog, ModelUsage
from app.utils.auth_utils import get_password_hash, verify_password
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.utils.auth_utils import decode_access_token

router = APIRouter()
security = HTTPBearer()


@router.post("/login")
def admin_login(payload: dict, db: Session = Depends(get_db)):
    username = payload.get("username")
    password = payload.get("password")
    admin = db.query(User).filter(User.is_admin == True, User.email == username).first()
    if not admin or not verify_password(password, admin.password_hash or ""):
        raise HTTPException(status_code=401, detail="Invalid admin credentials")
    return {"message": "Admin login success"}


@router.get("/users")
def list_users(db: Session = Depends(get_db)):
    return db.query(User).all()


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    users = db.query(User).count()
    verified = db.query(User).filter(User.is_verified == True).count()
    unverified = users - verified
    chats = db.query(User).count()
    usage = db.query(ModelUsage).count()
    return {"users": users, "verified": verified, "unverified": unverified, "chat_count": chats, "api_usage": usage}


@router.post("/users/{user_id}/toggle")
def toggle_user(user_id: int, payload: dict, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = payload.get("is_active", user.is_active)
    db.commit()
    return {"message": "User updated"}


@router.get("/logs")
def logs(db: Session = Depends(get_db)):
    return db.query(LoginLog).order_by(LoginLog.created_at.desc()).all()

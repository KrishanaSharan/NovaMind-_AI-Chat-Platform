from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from urllib.parse import urlencode
from html import escape
from app.database import get_db
from app.models.user import (
    ApiKey,
    Chat,
    EmailVerification,
    GeneratedImage,
    LoginLog,
    Message,
    ModelUsage,
    PasswordReset,
    UploadedFile,
    User,
)
from app.schemas.auth import SignupRequest, LoginRequest, TokenResponse, UserOut, ForgotPasswordRequest, ResetPasswordRequest, TwoFactorVerifyRequest
from app.utils.auth_utils import get_password_hash, verify_password, create_access_token, decode_access_token
from app.utils.email_utils import send_email, create_token, verify_token
from app.utils.totp_utils import build_otpauth_uri, build_qr_code_url, create_totp_secret, verify_totp
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import (
    FRONTEND_URL,
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_REDIRECT_URI,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_USER,
)
import httpx
from pathlib import Path

router = APIRouter()
security = HTTPBearer()


def build_welcome_email(name: str) -> tuple[str, str]:
    first_name = name.strip().split()[0] if name.strip() else "there"
    chat_url = f"{FRONTEND_URL}/chat.html"
    text_body = (
        f"Hi {first_name},\n\n"
        "Welcome to Nova AI!\n\n"
        "Your account has been created successfully. You can now chat with AI, work with documents, generate images, and keep your ideas organized.\n\n"
        f"Open Nova AI: {chat_url}\n\n"
        "Thanks,\n"
        "The Nova AI Team"
    )
    safe_name = escape(first_name)
    safe_chat_url = escape(chat_url, quote=True)
    html_body = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Welcome to Nova AI</title>
  </head>
  <body style="margin:0;background:#f4f7fb;color:#111827;font-family:Inter,Segoe UI,Arial,sans-serif;">
    <div style="display:none;max-height:0;overflow:hidden;opacity:0;">Your Nova AI account is ready. Start chatting, creating, and working with documents.</div>
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f4f7fb;padding:32px 12px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:640px;background:#ffffff;border-radius:24px;overflow:hidden;border:1px solid #e6eaf2;box-shadow:0 18px 50px rgba(15,23,42,.10);">
            <tr>
              <td style="padding:34px 34px 28px;background:linear-gradient(135deg,#111a44 0%,#5d35f2 55%,#4385ff 100%);color:#ffffff;">
                <div style="display:inline-block;padding:8px 12px;border-radius:999px;background:rgba(255,255,255,.14);font-size:13px;font-weight:700;letter-spacing:.02em;">Nova AI</div>
                <h1 style="margin:22px 0 10px;font-size:34px;line-height:1.12;font-weight:800;letter-spacing:-.03em;">Welcome, {safe_name}.</h1>
                <p style="margin:0;max-width:500px;color:#e8ecff;font-size:16px;line-height:1.6;">Your AI workspace is ready for focused chat, document Q&amp;A, image ideas, and creative work.</p>
              </td>
            </tr>
            <tr>
              <td style="padding:30px 34px 10px;">
                <p style="margin:0 0 18px;color:#374151;font-size:16px;line-height:1.65;">Thanks for joining Nova AI. Start with a question, upload a document, or turn a rough idea into something useful.</p>
                <a href="{safe_chat_url}" style="display:inline-block;margin:4px 0 22px;padding:14px 22px;border-radius:14px;background:linear-gradient(135deg,#a238f2,#4385ff);color:#ffffff;text-decoration:none;font-weight:800;font-size:15px;">Open Nova AI</a>
              </td>
            </tr>
            <tr>
              <td style="padding:0 34px 28px;">
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                  <tr>
                    <td style="padding:16px;border:1px solid #e6eaf2;border-radius:16px;background:#fbfcff;">
                      <strong style="display:block;margin-bottom:6px;color:#111827;font-size:15px;">Chat smarter</strong>
                      <span style="color:#6b7280;font-size:13px;line-height:1.5;">Ask, refine, and continue your ideas in one clean workspace.</span>
                    </td>
                  </tr>
                  <tr><td height="10"></td></tr>
                  <tr>
                    <td style="padding:16px;border:1px solid #e6eaf2;border-radius:16px;background:#fbfcff;">
                      <strong style="display:block;margin-bottom:6px;color:#111827;font-size:15px;">Work with files</strong>
                      <span style="color:#6b7280;font-size:13px;line-height:1.5;">Upload PDFs and ask questions from your own documents.</span>
                    </td>
                  </tr>
                  <tr><td height="10"></td></tr>
                  <tr>
                    <td style="padding:16px;border:1px solid #e6eaf2;border-radius:16px;background:#fbfcff;">
                      <strong style="display:block;margin-bottom:6px;color:#111827;font-size:15px;">Create faster</strong>
                      <span style="color:#6b7280;font-size:13px;line-height:1.5;">Generate images, draft content, and shape better answers quickly.</span>
                    </td>
                  </tr>
                </table>
              </td>
            </tr>
            <tr>
              <td style="padding:22px 34px;background:#f8fafc;border-top:1px solid #e6eaf2;">
                <p style="margin:0;color:#7b8495;font-size:12px;line-height:1.6;">You received this email because you created a Nova AI account. If the button does not work, open this link: <a href="{safe_chat_url}" style="color:#4f46e5;">{safe_chat_url}</a></p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>"""
    return text_body, html_body


@router.post("/signup", response_model=TokenResponse)
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    email_enabled = bool(SMTP_HOST and SMTP_USER and SMTP_PASSWORD)
    user = User(
        name=payload.name.strip(),
        email=payload.email.lower(),
        password_hash=get_password_hash(payload.password),
        provider="local",
        is_verified=not email_enabled,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    if email_enabled:
        token = create_token(str(user.id))
        verification = EmailVerification(user_id=user.id, token=token, expires_at=datetime.utcnow() + timedelta(days=1))
        db.add(verification)
        db.commit()
        link = f"{FRONTEND_URL}/verify-email.html?token={token}"
        if not send_email("Verify your email", user.email, f"Click to verify: {link}"):
            raise HTTPException(status_code=503, detail="Account created, but the verification email could not be sent.")
        welcome_text, welcome_html = build_welcome_email(user.name)
        if not send_email("Welcome to Nova AI", user.email, welcome_text, welcome_html):
            raise HTTPException(status_code=503, detail="Account created and verification email sent, but the welcome email could not be sent.")
    access_token = create_access_token({"sub": user.email, "user_id": user.id})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "requires_verification": email_enabled,
    }


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash or ""):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your email before logging in")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")
    if user.two_factor_enabled:
        if not payload.otp_code:
            return {"token_type": "bearer", "requires_2fa": True}
        if not user.two_factor_secret or not verify_totp(user.two_factor_secret, payload.otp_code):
            raise HTTPException(status_code=401, detail="Invalid two-factor authentication code")
    access_token = create_access_token({"sub": user.email, "user_id": user.id})
    db.add(LoginLog(user_id=user.id, email=user.email, ip_address=request.client.host if request.client else None, success=True))
    db.commit()
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/verify-email")
def verify_email(token: str, db: Session = Depends(get_db)):
    try:
        user_id = int(verify_token(token))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid token")
    verification = db.query(EmailVerification).filter(EmailVerification.token == token).first()
    if not verification or verification.used or verification.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Verification link expired")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_verified = True
    verification.used = True
    db.commit()
    return {"message": "Email verified successfully"}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    token = create_token(str(user.id))
    reset = PasswordReset(user_id=user.id, token=token, expires_at=datetime.utcnow() + timedelta(hours=1))
    db.add(reset)
    db.commit()
    link = f"{FRONTEND_URL}/reset-password.html?token={token}"
    sent = send_email("Reset password", user.email, f"Reset link: {link}\n\nReset code: {token}")
    if not sent:
        return {
            "message": "Email could not be sent. SMTP is not configured or failed, so use the reset link below for local testing.",
            "reset_link": link,
            "reset_code": token,
            "email_sent": False,
        }
    return {"message": "Reset link sent. Check your email.", "email_sent": True}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    record = db.query(PasswordReset).filter(PasswordReset.token == payload.token).first()
    if not record or record.used or record.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Reset link expired")
    user = db.query(User).filter(User.id == record.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = get_password_hash(payload.new_password)
    record.used = True
    db.commit()
    return {"message": "Password updated"}


@router.get("/me", response_model=UserOut)
def get_me(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token = credentials.credentials
    payload = decode_access_token(token)
    user = db.query(User).filter(User.email == payload.get("sub")).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: dict,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    token_data = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.email == token_data.get("sub")).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    name = str(payload.get("name", "")).strip()
    if len(name) < 2 or len(name) > 80:
        raise HTTPException(status_code=400, detail="Name must be between 2 and 80 characters.")
    user.name = name
    db.commit()
    db.refresh(user)
    return user


@router.post("/2fa/setup")
def setup_two_factor(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token_data = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.email == token_data.get("sub")).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.two_factor_enabled:
        raise HTTPException(status_code=400, detail="Two-factor authentication is already enabled")
    user.two_factor_secret = create_totp_secret()
    db.commit()
    otpauth_uri = build_otpauth_uri(user.two_factor_secret, user.email)
    return {
        "secret": user.two_factor_secret,
        "otpauth_uri": otpauth_uri,
        "qr_code_url": build_qr_code_url(otpauth_uri),
    }


@router.post("/2fa/verify")
def verify_two_factor(payload: TwoFactorVerifyRequest, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token_data = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.email == token_data.get("sub")).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.two_factor_secret:
        raise HTTPException(status_code=400, detail="Start two-factor setup first")
    if not verify_totp(user.two_factor_secret, payload.code):
        raise HTTPException(status_code=400, detail="Invalid authentication code")
    user.two_factor_enabled = True
    db.commit()
    return {"message": "Two-factor authentication enabled", "two_factor_enabled": True}


@router.delete("/2fa")
def disable_two_factor(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token_data = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.email == token_data.get("sub")).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.two_factor_enabled = False
    user.two_factor_secret = None
    db.commit()
    return {"message": "Two-factor authentication disabled", "two_factor_enabled": False}


@router.delete("/me")
def delete_me(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token_data = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.email == token_data.get("sub")).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    chat_ids = [chat.id for chat in db.query(Chat.id).filter(Chat.user_id == user.id).all()]
    if chat_ids:
        db.query(Message).filter(Message.chat_id.in_(chat_ids)).delete(synchronize_session=False)
    uploaded_files = db.query(UploadedFile).filter(UploadedFile.user_id == user.id).all()
    for uploaded_file in uploaded_files:
        if uploaded_file.file_path:
            try:
                Path(uploaded_file.file_path).unlink(missing_ok=True)
            except OSError:
                pass

    db.query(Chat).filter(Chat.user_id == user.id).delete(synchronize_session=False)
    db.query(UploadedFile).filter(UploadedFile.user_id == user.id).delete(synchronize_session=False)
    db.query(GeneratedImage).filter(GeneratedImage.user_id == user.id).delete(synchronize_session=False)
    db.query(ModelUsage).filter(ModelUsage.user_id == user.id).delete(synchronize_session=False)
    db.query(ApiKey).filter(ApiKey.user_id == user.id).delete(synchronize_session=False)
    db.query(LoginLog).filter(LoginLog.user_id == user.id).delete(synchronize_session=False)
    db.query(EmailVerification).filter(EmailVerification.user_id == user.id).delete(synchronize_session=False)
    db.query(PasswordReset).filter(PasswordReset.user_id == user.id).delete(synchronize_session=False)
    db.delete(user)
    db.commit()
    return {"message": "Account deleted"}


@router.post("/logout")
def logout():
    return {"message": "Logged out successfully"}


@router.get("/google")
def google_login():
    if not GOOGLE_CLIENT_ID or not GOOGLE_REDIRECT_URI:
        raise HTTPException(status_code=500, detail="Google OAuth not configured")
    params = urlencode({
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "online",
        "prompt": "select_account",
    })
    return {"auth_url": f"https://accounts.google.com/o/oauth2/v2/auth?{params}"}


@router.get("/google/callback")
async def google_callback(
    code: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
):
    if error:
        return RedirectResponse(
            f"{FRONTEND_URL}/oauth-callback.html?error="
            f"{urlencode({'message': 'Google sign-in was cancelled or denied.'})[8:]}"
        )
    if not code:
        return RedirectResponse(
            f"{FRONTEND_URL}/oauth-callback.html?error="
            f"{urlencode({'message': 'Start Google sign-in from the login page.'})[8:]}"
        )
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET or not GOOGLE_REDIRECT_URI:
        raise HTTPException(status_code=500, detail="Google OAuth not configured")
    async with httpx.AsyncClient() as client:
        token_response = await client.post("https://oauth2.googleapis.com/token", data={
            "code": code,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "redirect_uri": GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        })
        token_data = token_response.json()
        if "access_token" not in token_data:
            error = token_data.get("error_description") or token_data.get("error") or "Google authentication failed"
            return RedirectResponse(f"{FRONTEND_URL}/oauth-callback.html?error={urlencode({'message': error})[8:]}")
        userinfo = await client.get("https://www.googleapis.com/oauth2/v3/userinfo", headers={"Authorization": f"Bearer {token_data['access_token']}"})
        userinfo = userinfo.json()
    user = db.query(User).filter(User.email == userinfo["email"]).first()
    if not user:
        user = User(name=userinfo.get("name", "Google User"), email=userinfo["email"], provider="google", is_verified=True)
        db.add(user)
        db.commit()
        db.refresh(user)
    access_token = create_access_token({"sub": user.email, "user_id": user.id})
    return RedirectResponse(f"{FRONTEND_URL}/oauth-callback.html#access_token={access_token}")

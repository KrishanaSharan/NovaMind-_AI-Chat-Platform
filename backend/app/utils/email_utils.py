import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from app.config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMTP_FROM_NAME, SMTP_ENCRYPTION
from itsdangerous import URLSafeTimedSerializer
from app.config import SECRET_KEY

serializer = URLSafeTimedSerializer(SECRET_KEY)


def send_email(subject: str, to_email: str, body: str, html_body: str | None = None):
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD:
        return False
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((SMTP_FROM_NAME, SMTP_FROM)) if SMTP_FROM_NAME else SMTP_FROM
    msg["To"] = to_email
    msg.set_content(body)
    if html_body:
        msg.add_alternative(html_body, subtype="html")
    try:
        smtp_class = smtplib.SMTP_SSL if SMTP_ENCRYPTION == "ssl" else smtplib.SMTP
        with smtp_class(SMTP_HOST, SMTP_PORT) as smtp:
            if SMTP_ENCRYPTION == "tls":
                smtp.starttls()
            smtp.login(SMTP_USER, SMTP_PASSWORD)
            smtp.send_message(msg)
        return True
    except Exception as exc:
        print(f"Email send failed for {to_email}: {exc}")
        return False


def create_token(data: str) -> str:
    return serializer.dumps(data)


def verify_token(token: str, max_age: int = 3600) -> str:
    return serializer.loads(token, max_age=max_age)

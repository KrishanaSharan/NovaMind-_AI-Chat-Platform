from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import UploadedFile
from app.utils.auth_utils import decode_access_token
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pathlib import Path
import os
from pypdf import PdfReader
from app.services.ai_service import get_ai_response
from uuid import uuid4

router = APIRouter()
security = HTTPBearer()


@router.get("/")
def list_pdfs(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload = decode_access_token(credentials.credentials)
    return db.query(UploadedFile).filter(
        UploadedFile.user_id == payload.get("user_id")
    ).order_by(UploadedFile.created_at.desc()).all()


@router.post("/upload")
def upload_pdf(file: UploadFile = File(...), credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload = decode_access_token(credentials.credentials)
    upload_dir = Path(__file__).resolve().parents[2] / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = Path(file.filename or "upload.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    save_path = upload_dir / f"{uuid4().hex}-{filename}"
    with save_path.open("wb") as f:
        f.write(file.file.read())
    reader = PdfReader(str(save_path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    record = UploadedFile(user_id=payload.get("user_id"), filename=filename, file_path=str(save_path), content_text=text)
    db.add(record)
    db.commit()
    return {"message": "PDF uploaded", "id": record.id}


@router.delete("/{file_id}")
def delete_pdf(file_id: int, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload = decode_access_token(credentials.credentials)
    record = db.query(UploadedFile).filter(
        UploadedFile.id == file_id,
        UploadedFile.user_id == payload.get("user_id"),
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="PDF not found")
    path = Path(record.file_path)
    if path.exists():
        path.unlink()
    db.delete(record)
    db.commit()
    return {"message": "PDF deleted"}


@router.post("/{file_id}/ask")
async def ask_pdf(file_id: int, payload: dict, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload_data = decode_access_token(credentials.credentials)
    record = db.query(UploadedFile).filter(UploadedFile.id == file_id, UploadedFile.user_id == payload_data.get("user_id")).first()
    if not record:
        raise HTTPException(status_code=404, detail="PDF not found")
    question = str(payload.get("question", "")).strip()
    if not question:
        raise HTTPException(status_code=400, detail="Please enter a question")
    context = (record.content_text or "")[:12000]
    if not context:
        raise HTTPException(status_code=400, detail="No readable text was found in this PDF")
    provider = payload.get("provider", "ollama")
    model = payload.get("model", "mistral:latest")
    prompt = (
        "You are a PDF reading assistant powered by Ollama Mistral. "
        "Answer the user's question using only the PDF context below. "
        "If the answer is not present in the PDF, say that it is not present. "
        "Keep the answer clear and helpful.\n\n"
        f"PDF context:\n{context}\n\nQuestion: {question}"
    )
    answer = await get_ai_response(provider, model, prompt)
    return {"answer": answer}

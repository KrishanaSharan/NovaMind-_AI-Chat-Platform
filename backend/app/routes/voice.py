from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def voice_status():
    return {"message": "Voice APIs are available via browser Web Speech API"}

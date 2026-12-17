
from fastapi import APIRouter

router = APIRouter()


@router.get("/")
def health_check():
    return {
        "status": "success",
        "project": "MotoGuard AI",
        "message": "Backend is running successfully"
    }

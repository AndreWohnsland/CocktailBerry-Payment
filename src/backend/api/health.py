from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Cheap liveness check; sits behind the API key, so it also validates the caller's token."""
    return {"status": "ok"}

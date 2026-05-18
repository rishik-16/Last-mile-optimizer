from fastapi import APIRouter, HTTPException, status
from api.db.schemas import LoginRequest, TokenResponse
from api.middleware.auth import create_access_token
from api.config import get_settings

router = APIRouter()
settings = get_settings()

# Demo users — plain text passwords (fine for a demo/dev project)
DEMO_USERS = {
    "operator": {"password": "secret", "role": "operator"},
    "admin":    {"password": "secret", "role": "admin"},
}


@router.post("/token", response_model=TokenResponse)
async def login(body: LoginRequest):
    user = DEMO_USERS.get(body.username)
    if not user or body.password != user["password"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    token = create_access_token(subject=body.username, role=user["role"])
    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
    )

from pydantic import BaseModel

class GoogleTokenRequest(BaseModel):
    credential: str

@router.post("/google", response_model=TokenResponse)
async def google_login(body: GoogleTokenRequest):
    """Verify Google ID token and issue app JWT."""
    try:
        import urllib.request, json
        # Decode JWT payload (without full verification — add google-auth lib for production)
        import base64
        parts = body.credential.split(".")
        payload = json.loads(base64.b64decode(parts[1] + "==").decode())
        email = payload.get("email", "")
        name  = payload.get("name", email)
        if not email:
            raise ValueError("No email in token")
        token = create_access_token(subject=email, role="operator")
        return TokenResponse(access_token=token, expires_in=settings.access_token_expire_minutes * 60)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid Google token")
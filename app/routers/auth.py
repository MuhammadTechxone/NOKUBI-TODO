from pathlib import Path
from typing import Optional
from urllib.parse import quote

from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_optional_user
from app.models import User

router = APIRouter()

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

password_hash = PasswordHash.recommended()

oauth = OAuth()
if settings.google_oauth_configured:
    oauth.register(
        name="google",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )


def _is_valid_email(email: str) -> bool:
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        return False
    local, _, domain = email.partition("@")
    return bool(local) and "." in domain and not domain.startswith(".") and not domain.endswith(".")


@router.get("/signup")
def signup_page(
    request: Request,
    current_user: Optional[User] = Depends(get_optional_user),
):
    if current_user:
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        request=request,
        name="signup.html",
        context={
            "error": None,
            "email": "",
            "google_enabled": settings.google_oauth_configured,
        },
    )


@router.post("/signup")
def signup_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    db: Session = Depends(get_db),
):
    clean_email = email.strip().lower()

    def _error_response(message: str, status_code: int = status.HTTP_400_BAD_REQUEST):
        return templates.TemplateResponse(
            request=request,
            name="signup.html",
            context={
                "error": message,
                "email": clean_email,
                "google_enabled": settings.google_oauth_configured,
            },
            status_code=status_code,
        )

    if not clean_email or not password:
        return _error_response("Please enter both an email address and a password.")

    if not _is_valid_email(clean_email):
        return _error_response("Please enter a valid email address.")

    if len(password) < 6:
        return _error_response("Password must be at least 6 characters long.")

    existing_user = db.query(User).filter(User.email == clean_email).first()
    if existing_user:
        return _error_response("An account with this email already exists. Please log in instead.")

    user = User(
        email=clean_email,
        hashed_password=password_hash.hash(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/login")
def login_page(
    request: Request,
    error: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_user),
):
    if current_user:
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "error": error,
            "email": "",
            "google_enabled": settings.google_oauth_configured,
        },
    )


@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    db: Session = Depends(get_db),
):
    clean_email = email.strip().lower()

    def _error_response(message: str, status_code: int = status.HTTP_400_BAD_REQUEST):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": message,
                "email": clean_email,
                "google_enabled": settings.google_oauth_configured,
            },
            status_code=status_code,
        )

    if not clean_email or not password:
        return _error_response("Please enter both your email and password.")

    user = db.query(User).filter(User.email == clean_email).first()
    if not user:
        return _error_response("Invalid email or password.")

    if user.hashed_password is None:
        return _error_response(
            "This account was created with Google Sign-In. Please click 'Continue with Google' to log in."
        )

    if not password_hash.verify(password, user.hashed_password):
        return _error_response("Invalid email or password.")

    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/login/google")
async def login_google(request: Request):
    if not settings.google_oauth_configured:
        msg = quote("Google Sign-In is not configured yet. Please set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.")
        return RedirectResponse(url=f"/login?error={msg}", status_code=status.HTTP_303_SEE_OTHER)

    redirect_uri = request.url_for("auth_google")
    return await oauth.google.authorize_redirect(request, str(redirect_uri))


@router.get("/auth/google", name="auth_google")
async def auth_google(request: Request, db: Session = Depends(get_db)):
    if not settings.google_oauth_configured:
        msg = quote("Google Sign-In is not configured.")
        return RedirectResponse(url=f"/login?error={msg}", status_code=status.HTTP_303_SEE_OTHER)

    try:
        token = await oauth.google.authorize_access_token(request)
    except OAuthError:
        msg = quote("Google authentication failed or was cancelled. Please try again.")
        return RedirectResponse(url=f"/login?error={msg}", status_code=status.HTTP_303_SEE_OTHER)

    userinfo = token.get("userinfo")
    if not userinfo:
        try:
            userinfo = await oauth.google.userinfo(token=token)
        except Exception:
            userinfo = None

    email = (userinfo or {}).get("email", "").strip().lower()
    if not email:
        msg = quote("Could not retrieve an email address from Google.")
        return RedirectResponse(url=f"/login?error={msg}", status_code=status.HTTP_303_SEE_OTHER)

    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(email=email, hashed_password=None)
        db.add(user)
        db.commit()
        db.refresh(user)

    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/logout")
@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

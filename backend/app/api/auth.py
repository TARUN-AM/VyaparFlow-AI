import re
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models import Store, User, UserRole

router = APIRouter(prefix="/auth", tags=["auth"])

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str
    store_id: int
    store_name: str
    store_slug: str | None

class RegisterRequest(BaseModel):
    store_name: str = Field(min_length=1, max_length=160)
    full_name: str = Field(min_length=1, max_length=160)
    email: str = Field(min_length=5, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=12, max_length=128)

    @field_validator("store_name", "full_name")
    @classmethod
    def trim_nonempty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if not user or not user.is_active or not verify_password(form.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    return TokenResponse(access_token=create_access_token(str(user.id), user.role.value))

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with that email already exists")
    base_slug = re.sub(r"[^a-z0-9]+", "-", payload.store_name.lower()).strip("-")[:56] or "my-shop"
    store = Store(name=payload.store_name, timezone="Asia/Kolkata")
    db.add(store)
    db.flush()
    store.slug = f"{base_slug}-{store.id}"
    user = User(store_id=store.id, email=email, full_name=payload.full_name, password_hash=hash_password(payload.password), role=UserRole.OWNER)
    db.add(user)
    db.commit()
    return TokenResponse(access_token=create_access_token(str(user.id), user.role.value))

@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role.value, "store_id": user.store_id, "store_name": user.store.name, "store_slug": user.store.slug}

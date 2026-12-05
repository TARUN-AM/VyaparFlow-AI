from fastapi import APIRouter, Depends, HTTPException
import re
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_owner
from app.db.session import get_db
from app.models import Store, User, WhatsAppMessage
from app.core.config import settings
from app.services.whatsapp import whatsapp_ready
from app.services.torture import run_safety_simulation

router = APIRouter(tags=["settings"])


class StoreUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    whatsapp_phone_number_id: str | None = Field(default=None, max_length=80)
    whatsapp_business_phone: str | None = Field(default=None, max_length=32)
    whatsapp_owner_phone: str | None = Field(default=None, max_length=32)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Store name cannot be blank")
        return value

    @field_validator("whatsapp_phone_number_id")
    @classmethod
    def clean_phone_number_id(cls, value: str | None) -> str | None:
        value = (value or "").strip()
        return value or None

    @field_validator("whatsapp_business_phone", "whatsapp_owner_phone")
    @classmethod
    def clean_wa_phone(cls, value: str | None) -> str | None:
        digits = re.sub(r"\D", "", value or "")
        if digits and not 7 <= len(digits) <= 15:
            raise ValueError("Enter a WhatsApp number with country code")
        return digits or None


@router.get("/settings/store")
def get_store_settings(user: User = Depends(require_owner), db: Session = Depends(get_db)):
    store = db.get(Store, user.store_id)
    return {"name": store.name, "slug": store.slug, "whatsapp_phone_number_id": store.whatsapp_phone_number_id, "whatsapp_business_phone": store.whatsapp_business_phone, "whatsapp_owner_phone": store.whatsapp_owner_phone}


@router.patch("/settings/store")
def update_store_settings(payload: StoreUpdate, user: User = Depends(require_owner), db: Session = Depends(get_db)):
    store = db.get(Store, user.store_id)
    updates = payload.model_dump(exclude_unset=True)
    number_id = updates.get("whatsapp_phone_number_id")
    if number_id and db.scalar(select(Store.id).where(Store.whatsapp_phone_number_id == number_id, Store.id != store.id)) is not None:
        raise HTTPException(status_code=409, detail="This WhatsApp phone number ID is already connected to another shop")
    for key, value in updates.items():
        setattr(store, key, value)
    db.flush()
    return {"name": store.name, "slug": store.slug, "whatsapp_phone_number_id": store.whatsapp_phone_number_id, "whatsapp_business_phone": store.whatsapp_business_phone, "whatsapp_owner_phone": store.whatsapp_owner_phone}


@router.get("/settings/whatsapp")
def get_whatsapp_settings(user: User = Depends(require_owner), db: Session = Depends(get_db)):
    store = db.get(Store, user.store_id)
    webhook_base_url = settings.whatsapp_webhook_base_url or settings.public_base_url
    webhook_url = f"{webhook_base_url.rstrip('/')}/api/v1/webhooks/whatsapp" if webhook_base_url else None
    return {
        "configured": whatsapp_ready(store),
        "phone_number_id": store.whatsapp_phone_number_id,
        "business_phone": store.whatsapp_business_phone,
        "owner_phone": store.whatsapp_owner_phone,
        "webhook_url": webhook_url,
        "verify_token_ready": bool(settings.whatsapp_verify_token),
        "app_secret_ready": bool(settings.whatsapp_app_secret),
        "access_token_ready": bool(settings.whatsapp_access_token),
    }


@router.get("/settings/whatsapp/messages")
def list_whatsapp_messages(user: User = Depends(require_owner), db: Session = Depends(get_db)):
    rows = db.scalars(select(WhatsAppMessage).where(WhatsAppMessage.store_id == user.store_id).order_by(WhatsAppMessage.created_at.desc(), WhatsAppMessage.id.desc()).limit(50)).all()
    return [{"id": row.id, "sender_phone": row.sender_phone, "body": row.body, "status": row.status, "error": row.error, "approval_id": row.order_approval_id, "created_at": row.created_at.isoformat()} for row in rows]


@router.post("/settings/torture-test")
def torture_test(user: User = Depends(require_owner)):
    return run_safety_simulation()

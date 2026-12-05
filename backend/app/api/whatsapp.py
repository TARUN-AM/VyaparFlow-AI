import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models import Customer, Store, WhatsAppMessage
from app.services.whatsapp import process_whatsapp_message, signature_is_valid

router = APIRouter(prefix="/webhooks", tags=["WhatsApp"])


@router.get("/whatsapp", response_class=PlainTextResponse)
def verify_webhook(
    mode: str | None = Query(default=None, alias="hub.mode"),
    verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if not settings.whatsapp_verify_token:
        raise HTTPException(status_code=503, detail="WhatsApp verify token is not configured")
    if mode == "subscribe" and verify_token == settings.whatsapp_verify_token and challenge:
        return challenge
    raise HTTPException(status_code=403, detail="WhatsApp webhook verification failed")


@router.post("/whatsapp")
async def receive_webhook(request: Request, background: BackgroundTasks, db: Session = Depends(get_db)):
    raw_body = await request.body()
    if not signature_is_valid(raw_body, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=401, detail="Invalid WhatsApp webhook signature")
    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Webhook body must be valid JSON") from exc

    queued = 0
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            number_id = str(value.get("metadata", {}).get("phone_number_id", ""))
            store = db.scalar(select(Store).where(Store.whatsapp_phone_number_id == number_id)) if number_id else None
            if store is None:
                continue
            for incoming in value.get("messages", []):
                message_id = str(incoming.get("id", ""))
                sender = str(incoming.get("from", ""))
                if not message_id or not sender:
                    continue
                if db.scalar(select(WhatsAppMessage.id).where(WhatsAppMessage.message_id == message_id)) is not None:
                    continue
                message_type = incoming.get("type", "unknown")
                if message_type == "text":
                    body = str(incoming.get("text", {}).get("body", "")).strip()
                elif message_type == "interactive":
                    interactive = incoming.get("interactive", {})
                    body = str(interactive.get("button_reply", {}).get("title") or interactive.get("list_reply", {}).get("title") or "").strip()
                else:
                    body = ""
                customer = db.scalar(select(Customer).where(Customer.store_id == store.id, Customer.phone == sender))
                if customer is None:
                    customer = Customer(store_id=store.id, name=sender, phone=sender, preferred_language="en")
                    db.add(customer)
                    db.flush()
                row = WhatsAppMessage(
                    store_id=store.id,
                    customer_id=customer.id,
                    message_id=message_id,
                    sender_phone=sender,
                    body=body or f"[Unsupported WhatsApp message type: {message_type}]",
                    status="RECEIVED",
                )
                db.add(row)
                db.flush()
                background.add_task(process_whatsapp_message, row.id)
                queued += 1
    db.commit()
    return {"status": "received", "queued": queued}

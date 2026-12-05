import hashlib
import hmac
import logging
from decimal import Decimal
from uuid import uuid4

import httpx
from sqlalchemy import select

from app.agents.orchestrator import run_order_workflow
from app.core.config import settings
from app.db.session import SessionLocal
from app.models import AgentRun, ApprovalRequest, Customer, Product, Quotation, Store, User, UserRole, WhatsAppMessage
from app.services.approvals import ApprovalError, create_order_approval

logger = logging.getLogger(__name__)


def signature_is_valid(raw_body: bytes, signature: str | None) -> bool:
    if not settings.whatsapp_app_secret or not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(settings.whatsapp_app_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def whatsapp_ready(store: Store) -> bool:
    return bool(store.whatsapp_phone_number_id and settings.whatsapp_access_token and settings.whatsapp_app_secret and settings.whatsapp_verify_token)


def send_text_message(phone_number_id: str, recipient: str, text: str) -> str:
    if not settings.whatsapp_access_token:
        raise RuntimeError("WhatsApp access token is not configured")
    url = f"https://graph.facebook.com/{settings.whatsapp_api_version}/{phone_number_id}/messages"
    response = httpx.post(
        url,
        headers={"Authorization": f"Bearer {settings.whatsapp_access_token}"},
        json={"messaging_product": "whatsapp", "recipient_type": "individual", "to": recipient, "type": "text", "text": {"preview_url": False, "body": text[:4000]}},
        timeout=20,
    )
    if response.is_error:
        raise RuntimeError(f"WhatsApp send failed ({response.status_code}): {response.text[:400]}")
    body = response.json()
    return str((body.get("messages") or [{}])[0].get("id", ""))


def _shop_link(store: Store) -> str:
    if not settings.public_base_url or not store.slug:
        return ""
    return f"{settings.public_base_url.rstrip('/')}/shop/{store.slug}"


def process_whatsapp_message(message_row_id: int) -> None:
    with SessionLocal() as db:
        message = db.get(WhatsAppMessage, message_row_id)
        if message is None or message.status not in {"RECEIVED", "RETRY"}:
            return
        store = db.get(Store, message.store_id)
        customer = db.get(Customer, message.customer_id) if message.customer_id else None
        owner = db.scalar(select(User).where(User.store_id == message.store_id, User.role == UserRole.OWNER, User.is_active.is_(True)).order_by(User.id))
        if store is None or owner is None:
            message.status = "FAILED"
            message.error = "Store owner is unavailable"
            db.commit()
            return
        run = AgentRun(run_id=str(uuid4()), store_id=store.id, task="whatsapp_customer_order", status="QUEUED", input_payload={"message": message.body, "channel": "whatsapp", "customer_phone": message.sender_phone})
        db.add(run)
        message.status = "PROCESSING"
        db.commit()
        run_id = run.run_id

    run_order_workflow(run_id)

    with SessionLocal() as db:
        message = db.get(WhatsAppMessage, message_row_id)
        run = db.scalar(select(AgentRun).where(AgentRun.run_id == run_id))
        store = db.get(Store, message.store_id)
        customer = db.get(Customer, message.customer_id) if message.customer_id else None
        owner = db.scalar(select(User).where(User.store_id == store.id, User.role == UserRole.OWNER, User.is_active.is_(True)).order_by(User.id))
        whatsapp_phone_number_id = store.whatsapp_phone_number_id
        whatsapp_owner_phone = store.whatsapp_owner_phone
        sender_phone = message.sender_phone
        message_external_id = message.message_id
        customer_name = customer.name if customer else sender_phone
        shop_link = _shop_link(store)
        output = run.output_payload if run else None
        if not output or run.status != "DONE":
            message.status = "FAILED"
            message.error = run.error if run else "Order workflow did not return a result"
            db.commit()
            reply = "Sorry, I could not read that order. Please send the product names and quantities again, for example: 2 kg rice."
            approval_id = None
        elif output.get("needs_clarification"):
            if customer:
                customer.preferred_language = output.get("language", "en")
            message.status = "NEEDS_CLARIFICATION"
            question = output.get("clarification_question") or "Please send the product name and quantity more clearly."
            reply = str(question)
            approval_id = None
            db.commit()
        else:
            if customer:
                customer.preferred_language = output.get("language", "en")
            checks = output.get("stock_checks", [])
            shortages = [row for row in checks if Decimal(str(row.get("short_by", "0"))) > 0]
            if shortages:
                reply_lines = [f"Thanks {customer_name}. I checked the shop stock:".strip()]
                for row in shortages:
                    reply_lines.append(f"- {row['product_name']}: requested {row['requested']} {row['unit']}, available {row['available']} {row['unit']}.")
                    if Decimal(str(row["available"])) > 0:
                        reply_lines.append(f"  Option: take {row['available']} {row['unit']} now.")
                    alternatives = row.get("alternatives", [])
                    if alternatives:
                        reply_lines.append("  Available alternatives: " + ", ".join(f"{alt['name']} ({alt['available']} {alt['unit']})" for alt in alternatives[:3]) + ".")
                if shop_link:
                    reply_lines.append(f"You can choose an available option here: {shop_link}")
                reply = "\n".join(reply_lines)
                message.status = "NEEDS_RECOVERY"
                approval_id = None
                db.commit()
            else:
                items = [{"product_id": row["selected_product_id"], "quantity": str(row["extracted"]["quantity"])} for row in output.get("matched_items", [])]
                request_token = "public-wa-" + hashlib.sha256(message_external_id.encode()).hexdigest()
                try:
                    approval, quote = create_order_approval(db, user=owner, customer_id=customer.id if customer else None, items=items, idempotency_key=request_token)
                    approval.payload = {**approval.payload, "source": "whatsapp", "customer_name": customer_name, "customer_phone": sender_phone, "request_token": request_token}
                    quote.payload = approval.payload
                    message.order_approval_id = approval.id
                    message.status = "APPROVAL_CREATED"
                    approval_id = approval.id
                    tracking = f"{settings.public_base_url.rstrip('/')}/customer-order/{request_token}" if settings.public_base_url else ""
                    reply = f"Your quotation {quote.quote_no} is ready. Total including GST: INR {quote.total_paise / 100:.2f}. The shop owner will review it before confirming."
                    if tracking:
                        reply += f" Track it here: {tracking}"
                    db.commit()
                except ApprovalError as exc:
                    db.rollback()
                    message = db.get(WhatsAppMessage, message_row_id)
                    message.status = "NEEDS_RECOVERY"
                    message.error = str(exc)
                    db.commit()
                    reply = f"Stock changed while I prepared your quotation: {exc}. Please contact the shop or choose available stock from {shop_link}".strip()
                    approval_id = None

    try:
        send_text_message(whatsapp_phone_number_id or "", sender_phone, reply)
    except Exception as exc:
        logger.warning("Could not reply to WhatsApp customer message %s: %s", message_external_id, exc)
        with SessionLocal.begin() as db:
            current = db.get(WhatsAppMessage, message_row_id)
            if current:
                current.error = ((current.error + " | ") if current.error else "") + f"Reply failed: {str(exc)[:400]}"
    if approval_id and whatsapp_owner_phone:
        try:
            quote_no = ""
            with SessionLocal() as db:
                quote = db.scalar(select(Quotation).where(Quotation.approval_id == approval_id))
                quote_no = quote.quote_no if quote else ""
            send_text_message(whatsapp_phone_number_id or "", whatsapp_owner_phone, f"New WhatsApp order request from {customer_name} ({sender_phone}). Quotation {quote_no} is waiting in VyaparFlow Approvals.")
        except Exception as exc:
            logger.warning("Could not notify shop owner about WhatsApp approval %s: %s", approval_id, exc)


def notify_whatsapp_decision(approval_id: int, approved: bool, order_id: int | None = None) -> None:
    with SessionLocal() as db:
        approval = db.get(ApprovalRequest, approval_id)
        if approval is None or approval.payload.get("source") != "whatsapp":
            return
        store = db.get(Store, approval.store_id)
        recipient = approval.payload.get("customer_phone")
        tracking = f"{settings.public_base_url.rstrip('/')}/customer-order/{approval.payload.get('request_token', '')}" if settings.public_base_url else ""
        if approved:
            invoice = f"VF-ORD-{order_id:06d}" if order_id else "your order"
            text = f"Your order {invoice} is approved by {store.name}."
        else:
            text = f"Your order request to {store.name} was not approved. Please contact the shop to discuss available options."
        if tracking:
            text += f" Details: {tracking}"
        phone_number_id = store.whatsapp_phone_number_id
    if recipient and phone_number_id:
        try:
            send_text_message(phone_number_id, recipient, text)
        except Exception as exc:
            logger.warning("Could not send WhatsApp approval update %s: %s", approval_id, exc)
            with SessionLocal.begin() as db:
                message = db.scalar(select(WhatsAppMessage).where(WhatsAppMessage.order_approval_id == approval_id).order_by(WhatsAppMessage.id.desc()))
                if message:
                    message.error = ((message.error + " | ") if message.error else "") + f"Approval update failed: {str(exc)[:400]}"

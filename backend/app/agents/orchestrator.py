from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.agents.order import OrderAgent
from app.db.session import SessionLocal
from app.llm.client import LLMError
from app.models import AgentRun, AgentRunStep, Product
from app.services.inventory import check_stock
from app.services.product_matching import match_product
from app.services.inventory import find_alternatives

def _record_step(db: Session, run: AgentRun, sequence: int, agent: str, task: str, action) -> dict:
    step = AgentRunStep(agent_run_id=run.id, sequence=sequence, agent=agent, task=task, status="RUNNING")
    db.add(step)
    db.commit()
    try:
        result = action()
        step.status = "DONE"
        step.output_payload = result
        step.ended_at = datetime.now(timezone.utc)
        db.commit()
        return result
    except Exception as exc:
        step.status = "FAILED"
        step.error = str(exc)[:1000]
        step.ended_at = datetime.now(timezone.utc)
        db.commit()
        raise

def run_order_workflow(run_id: str) -> None:
    db = SessionLocal()
    try:
        run = db.scalar(select(AgentRun).where(AgentRun.run_id == run_id))
        if run is None:
            return
        run.status = "RUNNING"
        run.started_at = datetime.now(timezone.utc)
        db.commit()
        message = str(run.input_payload["message"])
        extracted = _record_step(
            db, run, 1, "Order Agent", "Extract products and quantities",
            lambda: OrderAgent().extract(message).model_dump(mode="json"),
        )

        def match_items() -> dict:
            matches = []
            needs_clarification = bool(extracted["needs_clarification"])
            for item in extracted["items"]:
                result = match_product(db, run.store_id, item["product_text"])
                selected = None
                if result["status"] == "matched":
                    selected = db.get(Product, result["candidates"][0]["product_id"])
                    requested_unit = item.get("unit")
                    if requested_unit and selected and requested_unit.casefold() != selected.unit.casefold():
                        result["status"] = "unit_mismatch"
                        result["expected_unit"] = selected.unit
                        selected = None
                if result["status"] != "matched":
                    needs_clarification = True
                matches.append({"extracted": item, **result, "selected_product_id": selected.id if selected else None})
            return {"items": matches, "needs_clarification": needs_clarification, "clarification_question": extracted.get("clarification_question")}

        matched = _record_step(db, run, 2, "Product Matching", "Match order items to this store's catalogue", match_items)
        stock_facts = []
        if not matched["needs_clarification"]:
            def check_inventory() -> dict:
                for item in matched["items"]:
                    product = db.get(Product, item["selected_product_id"])
                    facts = check_stock(db, product.id, Decimal(item["extracted"]["quantity"]))
                    stock_facts.append({
                        "product_id": product.id,
                        "product_name": product.name,
                        "unit": product.unit,
                        **{key: str(value) for key, value in facts.items()},
                        "alternatives": [{"product_id": alt["product_id"], "name": alt["name"], "unit": alt["unit"], "available": str(alt["available"]), "price_paise": alt["price_paise"]} for alt in find_alternatives(db, product.id, Decimal(item["extracted"]["quantity"]))],
                    })
                return {"items": stock_facts}
            _record_step(db, run, 3, "Inventory Service", "Check unexpired FEFO stock", check_inventory)

        output = {
            "language": extracted["language"],
            "extracted_items": extracted["items"],
            "matched_items": matched["items"],
            "stock_checks": stock_facts,
            "needs_clarification": matched["needs_clarification"],
            "clarification_question": matched["clarification_question"],
            "ready_for_recovery": bool(stock_facts) and not matched["needs_clarification"] and any(Decimal(row["short_by"]) > 0 for row in stock_facts),
        }
        run.output_payload = output
        run.status = "DONE"
        run.ended_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        db.rollback()
        run = db.scalar(select(AgentRun).where(AgentRun.run_id == run_id))
        if run is not None:
            run.status = "FAILED"
            run.error = str(exc)[:1000] if isinstance(exc, LLMError) else "The order workflow could not complete. Retry the run."
            run.ended_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()

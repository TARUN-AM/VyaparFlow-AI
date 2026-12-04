import json
import time
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.agents.orchestrator import run_order_workflow
from app.api.deps import get_current_user
from app.db.session import SessionLocal, get_db
from app.llm.client import llm_status
from app.models import AgentRun, AgentRunStep, User

router = APIRouter(tags=["assistant"])

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

@router.get("/settings/llm")
def get_llm_status(user: User = Depends(get_current_user)):
    return llm_status()

@router.post("/assistant/chat", status_code=202)
def start_order_run(payload: ChatRequest, background: BackgroundTasks, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    run = AgentRun(run_id=str(uuid4()), store_id=user.store_id, task="customer_order", status="QUEUED", input_payload={"message": payload.message})
    db.add(run)
    db.commit()
    background.add_task(run_order_workflow, run.run_id)
    return {"run_id": run.run_id, "status": run.status}

@router.get("/runs/{run_id}")
def get_run(run_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    run = db.scalar(select(AgentRun).where(AgentRun.run_id == run_id, AgentRun.store_id == user.store_id))
    if run is None:
        raise HTTPException(status_code=404, detail="Agent run not found")
    steps = db.scalars(select(AgentRunStep).where(AgentRunStep.agent_run_id == run.id).order_by(AgentRunStep.sequence)).all()
    return {
        "run_id": run.run_id,
        "task": run.task,
        "status": run.status,
        "output": run.output_payload,
        "error": run.error,
        "steps": [{"sequence": step.sequence, "agent": step.agent, "task": step.task, "status": step.status, "output": step.output_payload, "error": step.error} for step in steps],
    }

@router.get("/runs/{run_id}/stream")
def stream_run(run_id: str, user: User = Depends(get_current_user)):
    with SessionLocal() as db:
        run = db.scalar(select(AgentRun).where(AgentRun.run_id == run_id, AgentRun.store_id == user.store_id))
        if run is None:
            raise HTTPException(status_code=404, detail="Agent run not found")
        run_pk = run.id

    def events():
        seen: dict[int, tuple] = {}
        expires = time.monotonic() + 120
        while time.monotonic() < expires:
            with SessionLocal() as db:
                run = db.get(AgentRun, run_pk)
                steps = db.scalars(select(AgentRunStep).where(AgentRunStep.agent_run_id == run_pk).order_by(AgentRunStep.sequence)).all()
                for step in steps:
                    signature = (step.status, json.dumps(step.output_payload, ensure_ascii=False, sort_keys=True, default=str), step.error)
                    if seen.get(step.sequence) == signature:
                        continue
                    seen[step.sequence] = signature
                    item = {"sequence": step.sequence, "agent": step.agent, "task": step.task, "status": step.status, "output": step.output_payload, "error": step.error}
                    yield f"event: step\ndata: {json.dumps(item, ensure_ascii=False, default=str)}\n\n"
                if run and run.status in {"DONE", "FAILED", "WAITING_FOR_OWNER"}:
                    result = {"status": run.status, "output": run.output_payload, "error": run.error}
                    yield f"event: complete\ndata: {json.dumps(result, ensure_ascii=False, default=str)}\n\n"
                    return
            yield ": keep-alive\n\n"
            time.sleep(0.35)
        yield "event: timeout\ndata: {\"error\":\"The live run stream timed out. Refresh the run status.\"}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

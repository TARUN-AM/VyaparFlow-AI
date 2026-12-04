from sqlalchemy import select
from sqlalchemy.orm import Session
from app.agents import orchestrator
from app.models import AgentRun, AgentRunStep

def test_order_workflow_persists_steps_and_deterministic_stock_facts(db_session, inventory_records, monkeypatch):
    run = AgentRun(run_id="test-run-1", store_id=inventory_records["store"].id, task="customer_order", status="QUEUED", input_payload={"message": "12 L oil a"})
    db_session.add(run)
    db_session.commit()
    monkeypatch.setattr(orchestrator, "SessionLocal", lambda: Session(db_session.bind, expire_on_commit=False))

    orchestrator.run_order_workflow("test-run-1")

    db_session.expire_all()
    persisted = db_session.scalar(select(AgentRun).where(AgentRun.run_id == "test-run-1"))
    steps = db_session.scalars(select(AgentRunStep).where(AgentRunStep.agent_run_id == persisted.id).order_by(AgentRunStep.sequence)).all()
    assert persisted.status == "DONE"
    assert [step.agent for step in steps] == ["Order Agent", "Product Matching", "Inventory Service"]
    assert all(step.status == "DONE" for step in steps)
    assert persisted.output_payload["stock_checks"][0]["available"] == "10.000"
    assert persisted.output_payload["stock_checks"][0]["short_by"] == "2.000"
    assert persisted.output_payload["ready_for_recovery"] is True

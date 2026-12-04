from app.services.torture import run_safety_simulation

def test_isolated_safety_simulation_proves_idempotency_and_rollback():
    result=run_safety_simulation()
    assert result["passed"] is True
    assert result["isolated"] is True

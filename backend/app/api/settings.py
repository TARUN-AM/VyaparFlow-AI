from fastapi import APIRouter, Depends
from app.api.deps import require_owner
from app.models import User
from app.services.torture import run_safety_simulation
router=APIRouter(tags=["settings"])
@router.post("/settings/torture-test")
def torture_test(user:User=Depends(require_owner)):
    return run_safety_simulation()

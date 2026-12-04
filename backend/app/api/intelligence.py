from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, require_owner
from app.db.session import get_db
from app.models import AuditLog, Expense, Sale, User, AgentRun, AgentRunStep, SupplierProduct
from app.services.watcher import forecast, run_watcher
router=APIRouter(tags=["intelligence"])

@router.post("/watcher/run-now")
def watcher_now(db:Session=Depends(get_db),user:User=Depends(require_owner)):
    return run_watcher(db,user.store_id)

@router.get("/analytics/forecast")
def forecast_data(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return forecast(db,user.store_id)

@router.get("/finance/summary")
def finance_summary(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    revenue=db.scalar(select(func.coalesce(func.sum(Sale.total_paise),0)).where(Sale.store_id==user.store_id)) or 0
    costs=db.scalar(select(func.coalesce(func.sum(Expense.amount_paise),0)).where(Expense.store_id==user.store_id)) or 0
    sales_count=db.scalar(select(func.count(Sale.id)).where(Sale.store_id==user.store_id)) or 0
    sale_rows=db.scalars(select(Sale).where(Sale.store_id==user.store_id)).all()
    estimated_cogs=0; missing_costs=0
    for sale in sale_rows:
        cost=db.scalar(select(func.min(SupplierProduct.price_paise)).where(SupplierProduct.product_id==sale.product_id))
        if cost is None: missing_costs+=1
        else: estimated_cogs+=int((sale.qty*cost).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
    gross_margin=int(revenue)-estimated_cogs
    return {"revenue_paise":int(revenue),"expenses_paise":int(costs),"estimated_cogs_paise":estimated_cogs,"gross_margin_paise":gross_margin,"net_before_inventory_cost_paise":gross_margin-int(costs),"sales_count":int(sales_count),"sales_missing_cost_count":missing_costs,"note":"COGS uses the lowest current supplier quote per product; net subtracts recorded expenses. These are estimates, not accounting entries."}

@router.get("/agent-runs")
def agent_runs(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    runs=db.scalars(select(AgentRun).where(AgentRun.store_id==user.store_id).order_by(AgentRun.created_at.desc()).limit(100)).all()
    return [{"run_id":r.run_id,"task":r.task,"status":r.status,"error":r.error,"created_at":r.created_at.isoformat() if r.created_at else None,"output":r.output_payload} for r in runs]

@router.get("/audit-logs")
def audit_logs(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    rows=db.scalars(select(AuditLog).where(AuditLog.store_id==user.store_id).order_by(AuditLog.created_at.desc(),AuditLog.id.desc()).limit(100)).all()
    return [{"id":r.id,"actor_id":r.actor_id,"action":r.action,"entity_type":r.entity_type,"entity_id":r.entity_id,"details":r.details,"at":r.created_at.isoformat()} for r in rows]

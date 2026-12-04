from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import Store
from app.services.watcher import run_watcher

scheduler=BackgroundScheduler(timezone="Asia/Kolkata")
def _watch_all_stores():
    with SessionLocal() as db:
        store_ids=db.scalars(select(Store.id)).all()
    for store_id in store_ids:
        try:
            with SessionLocal() as db: run_watcher(db,store_id)
        except Exception:
            continue

def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(_watch_all_stores,"interval",seconds=60,id="vyaparflow-watcher",replace_existing=True,max_instances=1,coalesce=True)
        scheduler.start()
def stop_scheduler():
    if scheduler.running: scheduler.shutdown(wait=False)

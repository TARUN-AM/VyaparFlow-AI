from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.auth import router as auth_router
from app.api.inventory import router as inventory_router
from app.api.dashboard import router as dashboard_router
from app.api.assistant import router as assistant_router
from app.api.approvals import router as approvals_router
from app.api.intelligence import router as intelligence_router
from app.api.settings import router as settings_router
from app.api.operations import router as operations_router
from app.api.public_shop import router as public_shop_router
from app.api.whatsapp import router as whatsapp_router
from app.api.demo import router as demo_router
from app.core.config import settings

from app.scheduler import start_scheduler, stop_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()

app = FastAPI(title="VyaparFlow AI API", version="0.1.0", description="AI suggests; deterministic backend code executes; the owner approves.", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "environment": settings.app_env}

app.include_router(auth_router, prefix="/api/v1")
app.include_router(inventory_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(assistant_router, prefix="/api/v1")
app.include_router(approvals_router, prefix="/api/v1")
app.include_router(intelligence_router, prefix="/api/v1")
app.include_router(settings_router, prefix="/api/v1")
app.include_router(operations_router, prefix="/api/v1")
app.include_router(public_shop_router, prefix="/api/v1")
app.include_router(whatsapp_router, prefix="/api/v1")
app.include_router(demo_router, prefix="/api/v1")

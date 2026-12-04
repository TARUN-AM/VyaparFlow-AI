from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.auth import router as auth_router
from app.api.inventory import router as inventory_router
from app.api.dashboard import router as dashboard_router
from app.core.config import settings

app = FastAPI(title="VyaparFlow AI API", version="0.1.0", description="AI suggests; deterministic backend code executes; the owner approves.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "environment": settings.app_env}

app.include_router(auth_router, prefix="/api/v1")
app.include_router(inventory_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")

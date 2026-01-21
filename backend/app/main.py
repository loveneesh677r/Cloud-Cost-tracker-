from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database.db import ensure_indexes
from .routes.routes_auth import router as auth_router
from .routes.routes_costs import router as costs_router
from .routes.routes_budgets import router as budgets_router
from .routes.routes_analytics import router as analytics_router

app = FastAPI(title="Cloud Cost Tracker (MongoDB)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(costs_router)
app.include_router(budgets_router)
app.include_router(analytics_router)

@app.on_event("startup")
async def startup():
    await ensure_indexes()

@app.get("/health")
async def health():
    return {"ok": True}

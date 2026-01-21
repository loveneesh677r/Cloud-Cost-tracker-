from fastapi import APIRouter, Depends, Query
from datetime import datetime, timezone
from ..src.deps import get_user_payload
from ..database.db import db
from ..models.models import BudgetUpsert, Service
from app.src.rbac import require_roles

router = APIRouter(prefix="", tags=["budgets"])

@router.put("/budgets")
async def upsert_budget(
    payload: BudgetUpsert,
    user=Depends(require_roles("admin"))  # ✅ admin only
):
    q = {"user_id": user["sub"], "service": payload.service, "month": payload.month}
    update = {
        "$set": {
            "limit": float(payload.limit),
            "currency": payload.currency,
            "updated_at": datetime.now(timezone.utc),
        },
        "$setOnInsert": {"created_at": datetime.now(timezone.utc), **q},
    }
    await db.budgets.update_one(q, update, upsert=True)
    return {"status": "ok"}

@router.get("/budgets")
async def get_budgets(
    month: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    user=Depends(get_user_payload)  # user/admin both can view their own
):
    cursor = db.budgets.find({"user_id": user["sub"], "month": month}).sort("service", 1)
    items = []
    async for it in cursor:
        it["id"] = str(it["_id"])
        it.pop("_id", None)
        items.append(it)
    return {"items": items}

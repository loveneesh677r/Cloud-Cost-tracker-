from fastapi import APIRouter, Depends, Query, HTTPException
from datetime import date
from ..src.deps import get_user_payload
from ..database.db import db
from ..models.models import Service

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/trend")
async def trend(
    user=Depends(get_user_payload),
    service: Service = Query(default="overall"),
    granularity: str = Query(default="daily", pattern="^(daily|weekly|monthly)$"),
    from_date: date = Query(...),
    to_date: date = Query(...),
):
    if from_date > to_date:
        raise HTTPException(status_code=400, detail="from_date must be <= to_date")

    match = {
        "user_id": user["sub"],
        "date": {"$gte": from_date.isoformat(), "$lte": to_date.isoformat()},
    }
    if service != "overall":
        match["service"] = service

    # Convert string date -> date for grouping
    add_fields = {"dt": {"$dateFromString": {"dateString": "$date"}}}

    if granularity == "daily":
        group_id = {"$dateToString": {"format": "%Y-%m-%d", "date": "$dt"}}
    elif granularity == "weekly":
        # ISO week
        group_id = {
            "$concat": [
                {"$toString": {"$isoWeekYear": "$dt"}},
                "-W",
                {"$toString": {"$isoWeek": "$dt"}},
            ]
        }
    else:  # monthly
        group_id = {"$dateToString": {"format": "%Y-%m", "date": "$dt"}}

    pipeline = [
        {"$match": match},
        {"$addFields": add_fields},
        {"$group": {"_id": group_id, "total": {"$sum": "$amount"}}},
        {"$sort": {"_id": 1}},
    ]

    rows = []
    async for r in db.cost_entries.aggregate(pipeline):
        rows.append({"bucket": r["_id"], "total": round(float(r["total"]), 2)})

    return {"service": service, "granularity": granularity, "data": rows}

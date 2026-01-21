
from fastapi import APIRouter, Depends, Query, UploadFile, File, HTTPException
from datetime import datetime, timezone, date

import csv
import io
from ..src.deps import get_user_payload
from ..database.db import db
from ..models.models import CostCreate

router = APIRouter(prefix="/costs", tags=["costs"])

@router.post("")
async def add_cost(entry: CostCreate, user=Depends(get_user_payload)):
    doc = {
        "user_id": user["sub"],
        "service": entry.service,
        "date": entry.date.isoformat(),
        "amount": float(entry.amount),
        "currency": entry.currency,
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.cost_entries.insert_one(doc)
    return {"id": str(res.inserted_id), "status": "created"}


@router.post("/upload-csv")
async def upload_csv(
    file: UploadFile = File(...),
    user=Depends(get_user_payload),
):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files allowed")

    content = await file.read()
    try:
        text = content.decode("utf-8-sig")  # handles BOM also
    except Exception:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded")

    reader = csv.DictReader(io.StringIO(text))
    required = {"service", "date", "amount"}
    if not reader.fieldnames or not required.issubset(set([h.strip() for h in reader.fieldnames])):
        raise HTTPException(status_code=400, detail="CSV headers must include service,date,amount (currency optional)")

    docs = []
    row_num = 1
    for row in reader:
        row_num += 1
        try:
            service = (row.get("service") or "").strip().lower()
            dt = (row.get("date") or "").strip()
            amt = float((row.get("amount") or "").strip())
            currency = ((row.get("currency") or "USD").strip() or "USD").upper()

            if service not in {"aws", "gcp", "azure", "databricks", "snowflake"}:
                raise ValueError("invalid service")

            # validate YYYY-MM-DD
            _ = date.fromisoformat(dt)
            if amt <= 0:
                raise ValueError("amount must be > 0")

            docs.append({
                "user_id": user["sub"],
                "service": service,
                "date": dt,
                "amount": amt,
                "currency": currency,
                "created_at": datetime.now(timezone.utc),
            })
        except Exception:
            raise HTTPException(status_code=400, detail=f"Invalid row at line {row_num}")

    if not docs:
        return {"inserted": 0, "status": "no rows"}

    res = await db.cost_entries.insert_many(docs)
    return {"inserted": len(res.inserted_ids), "status": "ok"}

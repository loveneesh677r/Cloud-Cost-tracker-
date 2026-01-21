import logging
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from bson import ObjectId
from ..database.db import db
from ..models.models import RegisterIn, LoginIn, TokenOut
from ..src.security import hash_password, verify_password, create_access_token
from app.config import ADMIN_BOOTSTRAP_KEY

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=TokenOut)
async def register(payload: RegisterIn):
    existing = await db.users.find_one({"email": payload.email})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    role = payload.role
    if role == "admin":
        if not ADMIN_BOOTSTRAP_KEY or payload.admin_key != ADMIN_BOOTSTRAP_KEY:
            logging.warning(f"Failed admin registration attempt for email: {ADMIN_BOOTSTRAP_KEY}")
            raise HTTPException(status_code=403, detail="Invalid admin_key")

    doc = {
        "email": payload.email,
        "password_hash": hash_password(payload.password),
        "role": role,
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.users.insert_one(doc)
    token = create_access_token(str(res.inserted_id), payload.email, role)
    await db.users.update_one({"_id": res.inserted_id}, {"$set": {"access_token": str(token)}})
    return {"access_token": token}

@router.post("/login", response_model=TokenOut)
async def login(payload: LoginIn):
    user = await db.users.find_one({"email": payload.email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    role = user.get("role", "user")
    token = create_access_token(str(user["_id"]), user["email"], role)
    await db.users.update_one({"email": user["email"]}, {"$set": {"access_token": str(token)}})
    return {"access_token": token}

from fastapi import Depends, HTTPException
from typing import Iterable
from .deps import get_user_payload

def require_roles(*allowed: str):
    allowed_set = set(allowed)

    def _checker(user=Depends(get_user_payload)):
        role = user.get("role")
        if role not in allowed_set:
            raise HTTPException(status_code=403, detail="Forbidden: insufficient role")
        return user

    return _checker

from pydantic import BaseModel, EmailStr, Field
from typing import Literal
from datetime import date

Role = Literal["admin", "user"]
Service = Literal["aws", "gcp", "azure", "databricks", "snowflake", "overall"]

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    role: Role = "user"             # default user
    admin_key: str | None = None    # used only if role=admin

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str

class CostCreate(BaseModel):
    service: Service
    date: date
    amount: float = Field(gt=0)
    currency: str = "USD"

class BudgetUpsert(BaseModel):
    service: Service
    month: str = Field(pattern=r"^\d{4}-\d{2}$")
    limit: float = Field(gt=0)
    currency: str = "USD"

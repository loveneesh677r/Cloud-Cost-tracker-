from motor.motor_asyncio import AsyncIOMotorClient
from ..config import MONGO_URI, DB_NAME

client = AsyncIOMotorClient(MONGO_URI)
db = client[DB_NAME]

async def ensure_indexes():
    await db.users.create_index("email", unique=True)
    await db.cost_entries.create_index([("user_id", 1), ("service", 1), ("date", 1)])
    await db.budgets.create_index([("user_id", 1), ("service", 1), ("month", 1)], unique=True)

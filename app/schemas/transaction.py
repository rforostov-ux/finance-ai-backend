from pydantic import BaseModel
from datetime import datetime
from app.models.transaction import TransactionType

class TransactionCreate(BaseModel):
    amount: float
    type: TransactionType
    category: str
    description: str | None = None
    date: datetime | None = None

class TransactionResponse(BaseModel):
    id: int
    amount: float
    type: TransactionType
    category: str
    description: str | None
    date: datetime

    class Config:
        from_attributes = True
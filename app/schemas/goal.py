from pydantic import BaseModel
from datetime import datetime

class GoalCreate(BaseModel):
    title: str
    target_amount: float
    deadline: datetime | None = None

class GoalUpdate(BaseModel):
    current_amount: float

class GoalResponse(BaseModel):
    id: int
    title: str
    target_amount: float
    current_amount: float
    is_completed: bool
    deadline: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True
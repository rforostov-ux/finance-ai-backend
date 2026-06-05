from fastapi import FastAPI
from app.database import Base, engine
from app.models.user import User
from app.models.transaction import Transaction
from app.models.goal import Goal
from app.models.category import Category
from app.routers import auth, transactions, categories, goals, analytics, ai

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Finance AI API")

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(transactions.router, prefix="/transactions", tags=["transactions"])
app.include_router(categories.router, prefix="/categories", tags=["categories"])
app.include_router(goals.router, prefix="/goals", tags=["goals"])
app.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
app.include_router(ai.router, prefix="/ai", tags=["ai"])


@app.get("/")
def root():
    return {"status": "ok"}
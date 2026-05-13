from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from collections import defaultdict
from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction, TransactionType
from app.services.gemini import analyze_finances, chat_with_assistant
from app.services.auth_service import get_current_user
from pydantic import BaseModel

router = APIRouter()

class ChatMessage(BaseModel):
    message: str
    history: list = []

@router.get("/analyze")
def analyze(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        since = datetime.utcnow() - timedelta(days=30)

        transactions = db.query(Transaction).filter(
            Transaction.user_id == current_user.id,
            Transaction.date >= since
        ).all()

        if not transactions:
            return {"analysis": "Добавь транзакции за последние 30 дней чтобы получить анализ"}

        income = sum(t.amount for t in transactions if t.type == TransactionType.income)
        expense = sum(t.amount for t in transactions if t.type == TransactionType.expense)
        summary = {
            "total_income": round(income, 2),
            "total_expense": round(expense, 2),
            "balance": round(income - expense, 2),
        }

        cat_totals: dict[str, float] = defaultdict(float)
        for t in transactions:
            if t.type == TransactionType.expense:
                cat_totals[t.category] += t.amount

        total_exp = sum(cat_totals.values()) or 1
        by_category = [
            {
                "category": cat,
                "amount": round(amt, 2),
                "percentage": round((amt / total_exp) * 100, 1),
            }
            for cat, amt in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)
        ]

        data = [
            {
                "type": t.type.value,
                "amount": t.amount,
                "category": t.category,
                "date": t.date.strftime("%d.%m.%Y"),
            }
            for t in transactions
        ]

        result = analyze_finances(data, summary, by_category)
        return {"analysis": result}

    except Exception as e:
        return {"analysis": f"Ошибка: {str(e)[:200]}"}


@router.post("/chat")
def chat(
    body: ChatMessage,
    current_user: User = Depends(get_current_user)
):
    try:
        response = chat_with_assistant(body.message, body.history)
        return {"response": response}
    except Exception as e:
        return {"response": "AI временно недоступен. Попробуйте позже."}
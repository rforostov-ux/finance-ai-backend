from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from collections import defaultdict
from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction, TransactionType
from app.services.gemini import analyze_finances, chat_with_assistant, parse_transaction
from app.services.auth_service import get_current_user
from app.schemas.transaction import TransactionCreate
from pydantic import BaseModel
import json

router = APIRouter()

class ChatMessage(BaseModel):
    message: str
    history: list = []

class TransactionResult(BaseModel):
    detected: bool
    amount: float | None = None
    type: str | None = None
    category: str | None = None
    description: str | None = None

class ChatResponse(BaseModel):
    response: str
    transaction: TransactionResult | None = None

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        transaction_data = parse_transaction(body.message)
        print(f"DEBUG parse_transaction result: {transaction_data}")  # добавь эту строку

        created_transaction = None

        if transaction_data and transaction_data.get("detected"):
            t = Transaction(
                amount=transaction_data["amount"],
                type=TransactionType(transaction_data["type"]),
                category=transaction_data["category"],
                description=transaction_data.get("description"),
                user_id=current_user.id
            )
            db.add(t)
            db.commit()
            db.refresh(t)
            created_transaction = TransactionResult(
                detected=True,
                amount=transaction_data["amount"],
                type=transaction_data["type"],
                category=transaction_data["category"],
                description=transaction_data.get("description")
            )

        response = chat_with_assistant(body.message, body.history)

        return ChatResponse(
            response=response,
            transaction=created_transaction
        )

    except Exception as e:
        print(f"DEBUG chat error: {e}")  # добавь эту строку
        return ChatResponse(response=f"Ошибка: {str(e)[:200]}")
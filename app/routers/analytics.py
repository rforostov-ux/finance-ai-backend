from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from datetime import datetime, timedelta
from collections import defaultdict
from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction, TransactionType
from app.services.auth_service import get_current_user

router = APIRouter()


# GET /analytics/summary
# Общий баланс: сколько заработал, сколько потратил, разница
@router.get("/summary")
def get_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # func.sum() — это SQL функция SUM()
    # filter по типу транзакции — берём только доходы
    total_income = db.query(
        func.sum(Transaction.amount)
    ).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == TransactionType.income
    ).scalar()  # scalar() возвращает одно значение, а не список

    # То же самое но для расходов
    total_expense = db.query(
        func.sum(Transaction.amount)
    ).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == TransactionType.expense
    ).scalar()

    # Если транзакций нет — func.sum() вернёт None, заменяем на 0.0
    income = total_income or 0.0
    expense = total_expense or 0.0

    return {
        "total_income": income,           # всего доходов
        "total_expense": expense,         # всего расходов
        "balance": income - expense,      # текущий баланс
    }


# GET /analytics/categories?days=30
# Расходы по категориям за последние N дней с процентами
# Query(30) означает что параметр необязательный, по умолчанию 30
@router.get("/categories")
def get_by_categories(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Вычисляем дату начала периода
    # Например, если сегодня 25 апреля и days=30, то since = 26 марта
    since = datetime.utcnow() - timedelta(days=days)

    # Берём все расходы за период
    expenses = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == TransactionType.expense,
        Transaction.date >= since
    ).all()

    # Если расходов нет — возвращаем пустой список
    if not expenses:
        return []

    # Считаем сумму по каждой категории
    # defaultdict(float) — словарь где значение по умолчанию 0.0
    # Это удобнее чем проверять category_totals.get(cat, 0)
    category_totals: dict[str, float] = defaultdict(float)
    for expense in expenses:
        category_totals[expense.category] += expense.amount

    # Считаем общую сумму всех расходов за период
    total = sum(category_totals.values())

    # Формируем результат с процентами
    # sorted() сортирует по сумме от большего к меньшему
    result = sorted([
        {
            "category": category,           # название категории
            "amount": round(amount, 2),     # сумма, округляем до копеек
            "percentage": round((amount / total) * 100, 1),  # процент от общего
        }
        for category, amount in category_totals.items()
    ], key=lambda x: x["amount"], reverse=True)  # сортировка по убыванию суммы

    return result


# GET /analytics/monthly?months=6
# Расходы и доходы по месяцам
@router.get("/monthly")
def get_monthly(
    months: int = Query(default=6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Дата начала периода
    since = datetime.utcnow() - timedelta(days=months * 30)

    # Достаём все транзакции за период одним запросом
    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.date >= since
    ).all()

    # Группируем по месяцам вручную
    # Ключ — строка "2024-03" (год-месяц)
    monthly: dict[str, dict] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})

    for t in transactions:
        # Формируем ключ из года и месяца
        # Например: datetime(2024, 3, 15) → "2024-03"
        month_key = t.date.strftime("%Y-%m")

        # Добавляем сумму в нужную колонку
        if t.type == TransactionType.income:
            monthly[month_key]["income"] += t.amount
        else:
            monthly[month_key]["expense"] += t.amount

    # Сортируем по дате (ключ "2024-03" сортируется как строка — это работает)
    result = [
        {
            "month": month,                               # "2024-03"
            "income": round(data["income"], 2),
            "expense": round(data["expense"], 2),
            "balance": round(data["income"] - data["expense"], 2),  # разница за месяц
        }
        for month, data in sorted(monthly.items())  # от старых к новым
    ]

    return result


# GET /analytics/top_expenses?limit=5
# Топ самых крупных расходов
@router.get("/top_expenses")
def get_top_expenses(
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Запрос с сортировкой по сумме и лимитом
    # order_by(Transaction.amount.desc()) — от большего к меньшему
    top = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == TransactionType.expense
    ).order_by(
        Transaction.amount.desc()  # сортировка по убыванию суммы
    ).limit(limit).all()           # берём только первые N записей

    return [
        {
            "id": t.id,
            "amount": t.amount,
            "category": t.category,
            "description": t.description,
            "date": t.date.strftime("%d.%m.%Y"),  # форматируем дату для фронта
        }
        for t in top
    ]
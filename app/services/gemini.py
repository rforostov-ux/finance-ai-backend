import httpx
import json
from app.config import settings

CATEGORIES = [
    "Еда и продукты", "Кафе и рестораны", "Транспорт",
    "Здоровье", "Развлечения", "Одежда", "Жильё и ЖКХ",
    "Образование", "Спорт", "Накопления", "Зарплата", "Прочее"
]


def _call_openrouter(messages: list, max_tokens: int = 1000) -> str:
    with httpx.Client(verify=False, timeout=60) as client:
        response = client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "google/gemini-2.5-flash-lite",
                "messages": messages,
                "max_tokens": max_tokens
            }
        )
        return response.json()["choices"][0]["message"]["content"]


def parse_transaction(message: str) -> dict:
    categories_str = ", ".join(CATEGORIES)

    lines = [
        "Ты анализируешь сообщения пользователя и определяешь наличие финансовой операции.",
        "",
        "Сообщение:",
        f'"{message}"',
        "",
        "Доступные категории:",
        categories_str,
        "",
        "Верни ТОЛЬКО валидный JSON.",
        "",
        "Если обнаружена транзакция:",
        '{"detected": true, "amount": 1500, "type": "expense", "category": "Еда и продукты", "description": "покупка продуктов"}',
        "",
        "Если транзакции нет:",
        '{"detected": false}',
        "",
        "ПРАВИЛА:",
        "1. amount - только число без валюты",
        "2. type - expense (трата) или income (доход)",
        "3. category - обязательно из списка выше",
        "4. description - 2-5 слов на русском",
        "5. detected=false если нет суммы или финансового действия",
        "",
        "Ответ:",
    ]
    prompt = "\n".join(lines)

    try:
        result = _call_openrouter([{"role": "user", "content": prompt}], max_tokens=150)
        result = result.strip()
        if result.startswith("```"):
            result = result.split("```")[1]
            if result.startswith("json"):
                result = result[4:]
        data = json.loads(result)
        return data
    except Exception:
        return {"detected": False}


def analyze_finances(transactions: list, summary: dict, by_category: list) -> str:
    categories_text = "\n".join([
        f"- {c['category']}: {c['amount']}рублей ({c['percentage']}%)"
        for c in by_category
    ])

    lines = [
        "Ты — AI-финансовый консультант приложения Finance AI.",
        "",
        "Проанализируй данные пользователя и дай максимально полезные рекомендации.",
        "",
        "ПРАВИЛА:",
        "- Отвечай только на русском.",
        "- Не пиши воду.",
        "- Не пересказывай все цифры.",
        "- Используй реальные расчёты.",
        "- Указывай проценты от общих расходов.",
        "- Давай только конкретные рекомендации.",
        "- Максимум 250 слов.",
        "",
        "ДАННЫЕ:",
        "",
        f"Доходы: {summary.get('total_income', 0)} рублей",
        f"Расходы: {summary.get('total_expense', 0)} рублей",
        f"Баланс: {summary.get('balance', 0)} рублей",
        "",
        "Категории расходов:",
        categories_text,
        "",
        "Формат ответа:",
        "",
        "📊 Общая картина",
        "Кратко оцени финансовое состояние.",
        "",
        "⚠️ Основные утечки денег",
        "Назови до 3 категорий с наибольшими расходами.",
        "Для каждой укажи сумму и долю от всех расходов.",
        "",
        "💡 Что можно улучшить",
        "Дай 3 конкретных совета с примерной экономией в рублях.",
        "",
        "🎯 Прогноз",
        "Оцени ситуацию через месяц если ничего не менять и если следовать советам.",
    ]
    prompt = "\n".join(lines)

    return _call_openrouter([{"role": "user", "content": prompt}])


def chat_with_assistant(message: str, history: list) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "Ты финансовый AI ассистент. Отвечай на русском языке. "
                "Давай конкретные практические советы по финансам. "
                "Если пользователь написал о трате или получении денег — "
                "подтверди что транзакция добавлена и дай краткий комментарий."
            )
        },
        {"role": "user", "content": message}
    ]

    return _call_openrouter(messages)
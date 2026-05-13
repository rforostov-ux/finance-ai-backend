from google import genai
from app.config import settings

client = genai.Client(api_key=settings.GEMINI_API_KEY)

def analyze_finances(transactions: list, summary: dict, by_category: list) -> str:
    transactions_text = "\n".join([
        f"- {t['type']}: {t['amount']}₽, категория: {t['category']}, {t['date']}"
        for t in transactions[:50]
    ])

    categories_text = "\n".join([
        f"- {c['category']}: {c['amount']}₽ ({c['percentage']}%)"
        for c in by_category
    ])

    prompt = f"""
    Ты финансовый помощник. Проанализируй данные и дай конкретные советы на русском языке.

    СТАТИСТИКА ЗА МЕСЯЦ:
    - Доходы: {summary.get('total_income', 0)}₽
    - Расходы: {summary.get('total_expense', 0)}₽
    - Баланс: {summary.get('balance', 0)}₽

    РАСХОДЫ ПО КАТЕГОРИЯМ:
    {categories_text}

    ТРАНЗАКЦИИ:
    {transactions_text}

    Ответ в формате:
    📊 ОБЩАЯ КАРТИНА
    ⚠️ СЛАБЫЕ МЕСТА
    💡 СОВЕТЫ (3 конкретных)
    🎯 ПРОГНОЗ
    """

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=prompt
    )
    return response.text

def chat_with_assistant(message: str, history: list) -> str:
    system = "Ты финансовый AI ассистент. Отвечай на русском языке. Давай конкретные практические советы по финансам."

    if not history:
        message = f"{system}\n\nПользователь: {message}"

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=message
    )
    return response.text
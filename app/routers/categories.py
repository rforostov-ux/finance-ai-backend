from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryResponse
from app.services.auth_service import get_current_user

router = APIRouter()

# Список стандартных категорий которые видят все пользователи
# Они не хранятся в БД — просто возвращаются как есть
STANDARD_CATEGORIES = [
    {"id": -1,  "name": "Еда и продукты",    "icon": "shopping_cart",  "color": "#4CAF50", "is_custom": False},
    {"id": -2,  "name": "Кафе и рестораны",  "icon": "coffee",         "color": "#FF9800", "is_custom": False},
    {"id": -3,  "name": "Транспорт",          "icon": "directions_car", "color": "#2196F3", "is_custom": False},
    {"id": -4,  "name": "Здоровье",           "icon": "medical_services","color": "#F44336", "is_custom": False},
    {"id": -5,  "name": "Развлечения",        "icon": "movie",          "color": "#9C27B0", "is_custom": False},
    {"id": -6,  "name": "Одежда",             "icon": "checkroom",      "color": "#E91E63", "is_custom": False},
    {"id": -7,  "name": "Жильё и ЖКХ",       "icon": "home",           "color": "#607D8B", "is_custom": False},
    {"id": -8,  "name": "Образование",        "icon": "school",         "color": "#3F51B5", "is_custom": False},
    {"id": -9,  "name": "Спорт",              "icon": "fitness_center", "color": "#00BCD4", "is_custom": False},
    {"id": -10, "name": "Прочее",             "icon": "category",       "color": "#9E9E9E", "is_custom": False},
]

# GET /categories/
# Возвращает стандартные категории + личные категории пользователя
@router.get("/", response_model=list[CategoryResponse])
def get_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)  # проверяет JWT токен
):
    # Достаём личные категории пользователя из БД
    custom = db.query(Category).filter(
        Category.user_id == current_user.id
    ).all()

    # Объединяем стандартные + личные и возвращаем
    # Стандартные идут первыми, потом личные
    return STANDARD_CATEGORIES + custom


# POST /categories/
# Создать свою категорию
@router.post("/", response_model=CategoryResponse)
def create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Создаём объект модели с данными из запроса
    category = Category(
        name=data.name,
        icon=data.icon,
        color=data.color,
        user_id=current_user.id,  # привязываем к текущему пользователю
        is_custom=True            # помечаем что это личная категория
    )
    
    db.add(category)      # добавляем в сессию
    db.commit()           # сохраняем в БД
    db.refresh(category)  # обновляем объект (чтобы получить id из БД)
    return category


# DELETE /categories/{category_id}
# Удалить свою категорию (стандартные удалять нельзя)
@router.delete("/{category_id}")
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Ищем категорию — она должна принадлежать текущему пользователю
    # Условие user_id == current_user.id защищает от удаления чужих категорий
    category = db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == current_user.id
    ).first()

    # Если не нашли — возвращаем ошибку 404
    if not category:
        raise HTTPException(
            status_code=404,
            detail="Категория не найдена или нет прав на удаление"
        )

    db.delete(category)
    db.commit()
    return {"ok": True}
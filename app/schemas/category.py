from pydantic import BaseModel

# Это схема для СОЗДАНИЯ категории
# Пользователь присылает только эти поля
class CategoryCreate(BaseModel):
    name: str           # обязательное поле
    icon: str | None = None    # необязательное
    color: str | None = None   # необязательное

# Это схема для ОТВЕТА — что возвращаем пользователю
class CategoryResponse(BaseModel):
    id: int
    name: str
    icon: str | None
    color: str | None
    is_custom: bool     # чтобы фронт знал — это стандартная или своя

    # from_attributes=True позволяет Pydantic читать данные
    # из SQLAlchemy объектов (не только из словарей)
    class Config:
        from_attributes = True
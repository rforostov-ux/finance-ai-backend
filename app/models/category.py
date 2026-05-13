from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Category(Base):
    __tablename__ = "categories"

    # Уникальный идентификатор категории
    id = Column(Integer, primary_key=True, index=True)
    
    # user_id может быть NULL — это значит категория стандартная (для всех)
    # Если user_id заполнен — это личная категория конкретного пользователя
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    name = Column(String, nullable=False)   # название: "Еда", "Транспорт"
    icon = Column(String, nullable=True)    # название иконки: "restaurant"
    color = Column(String, nullable=True)   # hex цвет: "#FF5733"
    
    # True = пользователь создал сам, False = стандартная встроенная
    is_custom = Column(Boolean, default=False)

    # Связь с пользователем (может быть None для стандартных категорий)
    owner = relationship("User", back_populates="categories")
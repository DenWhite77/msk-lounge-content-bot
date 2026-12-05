import os
from datetime import datetime
from sqlalchemy import BigInteger, String, DateTime, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

# Получаем путь к папке проекта, чтобы база лежала в корне
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(BASE_DIR, "bot.db")

# Создаем асинхронный движок (пока SQLite, но легко заменить на Postgres)
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"
engine = create_async_engine(DATABASE_URL, echo=False)

# Создаем фабрику сессий для работы с БД
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# Базовый класс для моделей
class Base(DeclarativeBase):
    pass


# Модель для хранения фото
class Photo(Base):
    __tablename__ = "photos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    file_id: Mapped[str] = mapped_column(String, unique=True, index=True)  # ID файла в Telegram
    object_name: Mapped[str] = mapped_column(String, index=True)  # Тег объекта (например, "Серпуховская")
    status: Mapped[str] = mapped_column(String, default="in_queue")  # in_queue / sent
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# Функция для инициализации базы (создания таблиц) при старте бота
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# Вспомогательная функция для добавления фото
async def add_photo(file_id: str, object_name: str):
    async with async_session() as session:
        new_photo = Photo(file_id=file_id, object_name=object_name)
        session.add(new_photo)
        await session.commit()


# Вспомогательная функция для получения статистики (сколько фото в очереди по объекту)
async def get_stats():
    async with async_session() as session:
        stmt = select(Photo.object_name, Photo.status).where(Photo.status == "in_queue")
        result = await session.execute(stmt)
        rows = result.all()

        stats = {}
        for obj, _ in rows:
            stats[obj] = stats.get(obj, 0) + 1
        return stats

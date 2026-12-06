import os
from datetime import datetime
from sqlalchemy import String, DateTime, select, update, delete
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

# Получаем путь к папке проекта, чтобы база лежала в корне
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(BASE_DIR, "bot.db")

# Создаем асинхронный движок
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
    object_name: Mapped[str] = mapped_column(String, index=True)  # Тег объекта
    status: Mapped[str] = mapped_column(String, default="in_queue")  # in_queue / sent
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# Модель для хранения настроек бота
class Setting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[str] = mapped_column(String)


# Функция для инициализации базы
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# Вспомогательная функция для добавления фото
async def add_photo(file_id: str, object_name: str):
    async with async_session() as session:
        # Проверяем, есть ли уже такое фото в базе
        stmt = select(Photo).where(Photo.file_id == file_id)
        result = await session.execute(stmt)
        existing_photo = result.scalar_one_or_none()

        if existing_photo:
            # Если фото уже есть, просто обновляем ему объект и статус (на случай, если переносим)
            existing_photo.object_name = object_name
            existing_photo.status = "in_queue"  # Возвращаем в очередь, если оно было отправлено
            await session.commit()
        else:
            # Если фото нет, добавляем новое
            new_photo = Photo(file_id=file_id, object_name=object_name)
            session.add(new_photo)
            await session.commit()


# Вспомогательная функция для получения статистики
async def get_stats():
    async with async_session() as session:
        stmt = select(Photo.object_name, Photo.status).where(Photo.status == "in_queue")
        result = await session.execute(stmt)
        rows = result.all()
        stats = {}
        for obj, _ in rows:
            stats[obj] = stats.get(obj, 0) + 1
        return stats


# Функция для получения настройки
async def get_setting(key: str, default: str = None):
    async with async_session() as session:
        stmt = select(Setting).where(Setting.key == key)
        result = await session.execute(stmt)
        setting = result.scalar_one_or_none()
        return setting.value if setting else default


# Функция для сохранения/обновления настройки
async def set_setting(key: str, value: str):
    async with async_session() as session:
        stmt = select(Setting).where(Setting.key == key)
        result = await session.execute(stmt)
        setting = result.scalar_one_or_none()
        if setting:
            setting.value = value
        else:
            setting = Setting(key=key, value=value)
            session.add(setting)
        await session.commit()


# Получить список объектов, у которых есть фото в очереди
async def get_unique_objects():
    async with async_session() as session:
        stmt = select(Photo.object_name).where(Photo.status == "in_queue").distinct()
        result = await session.execute(stmt)
        return [row[0] for row in result.all()]


# Получить N фото из очереди для конкретного объекта
async def get_photos_for_object(object_name: str, limit: int = 3):
    async with async_session() as session:
        stmt = select(Photo).where(
            Photo.status == "in_queue",
            Photo.object_name == object_name
        ).order_by(Photo.created_at.asc()).limit(limit)
        result = await session.execute(stmt)
        return result.scalars().all()


# Пометить фото как отправленные
async def mark_photos_as_sent(photo_ids: list):
    if not photo_ids:
        return
    async with async_session() as session:
        stmt = update(Photo).where(Photo.id.in_(photo_ids)).values(status="sent")
        await session.execute(stmt)
        await session.commit()


# Модель для рилс
class Reel(Base):
    __tablename__ = "reels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    object_name: Mapped[str] = mapped_column(String, index=True)
    scheduled_date: Mapped[str] = mapped_column(String)  # Формат "YYYY-MM-DD"
    status: Mapped[str] = mapped_column(String, default="pending")  # pending / done


# Добавить рилс
async def add_reel(object_name: str, scheduled_date: str):
    async with async_session() as session:
        new_reel = Reel(object_name=object_name, scheduled_date=scheduled_date)
        session.add(new_reel)
        await session.commit()


# Получить все ожидающие рилс
async def get_pending_reels():
    async with async_session() as session:
        stmt = select(Reel).where(Reel.status == "pending").order_by(Reel.scheduled_date.asc())
        result = await session.execute(stmt)
        return result.scalars().all()


# Получить рилс на сегодня
async def get_today_reels(date_str: str):
    async with async_session() as session:
        stmt = select(Reel).where(Reel.scheduled_date == date_str, Reel.status == "pending")
        result = await session.execute(stmt)
        return result.scalars().all()


# Отметить рилс как выполненный
async def mark_reel_done(reel_id: int):
    async with async_session() as session:
        stmt = update(Reel).where(Reel.id == reel_id).values(status="done")
        await session.execute(stmt)
        await session.commit()


# Удалить все фото из очереди (статус in_queue)
async def clear_queue():
    async with async_session() as session:
        stmt = delete(Photo).where(Photo.status == "in_queue")
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount # Возвращаем количество удаленных записей

# Удалить все отправленные фото (статус sent) — архив
async def clear_archive():
    async with async_session() as session:
        stmt = delete(Photo).where(Photo.status == "sent")
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount

# Полностью очистить всю таблицу фото
async def clear_all_photos():
    async with async_session() as session:
        stmt = delete(Photo)
        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount


# Удалить рилс по ID
async def delete_reel(reel_id: int):
    async with async_session() as session:
        stmt = delete(Reel).where(Reel.id == reel_id)
        await session.execute(stmt)
        await session.commit()

# Пометить рилс как выполненный (чтобы он исчез из списка будущих)
async def mark_reel_done(reel_id: int):
    async with async_session() as session:
        stmt = update(Reel).where(Reel.id == reel_id).values(status="done")
        await session.execute(stmt)
        await session.commit()

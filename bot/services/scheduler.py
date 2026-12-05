import logging
from datetime import datetime, time
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from aiogram import Bot
from aiogram.types import InputMediaPhoto

from bot.config import TARGET_CHANNEL_ID
from bot.services.database import get_setting, get_unique_objects, get_photos_for_object, mark_photos_as_sent

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="Europe/Moscow")


async def send_daily_album(bot: Bot):
    schedule_mode = await get_setting("schedule", "morning")
    current_time = datetime.now().time()

    is_time_to_send = False
    if schedule_mode == "morning" and time(8, 0) <= current_time <= time(11, 0):
        is_time_to_send = True
    elif schedule_mode == "day" and time(12, 0) <= current_time <= time(15, 0):
        is_time_to_send = True
    elif schedule_mode == "evening" and time(18, 0) <= current_time <= time(21, 0):
        is_time_to_send = True
    elif schedule_mode == "random":
        is_time_to_send = True

    if not is_time_to_send:
        return

    objects = await get_unique_objects()
    if not objects:
        logger.info("Очередь пуста, отправлять нечего.")
        return

    for obj in objects:
        photos = await get_photos_for_object(obj, limit=3)
        if not photos:
            continue

        media_group = []
        for i, photo in enumerate(photos):
            # ЖЕЛЕЗОБЕТОННО: Подпись только к первому фото, и она строго про этот объект
            caption = f"Объект: {obj}" if i == 0 else None
            media_group.append(InputMediaPhoto(media=photo.file_id, caption=caption))

        try:
            await bot.send_media_group(chat_id=TARGET_CHANNEL_ID, media=media_group)
            logger.info(f"Отправлен альбом для объекта {obj} ({len(photos)} фото).")

            photo_ids = [p.id for p in photos]
            await mark_photos_as_sent(photo_ids)

        except Exception as e:
            logger.error(f"Ошибка при отправке альбома для {obj}: {e}")


def start_scheduler(bot: Bot):
    # Нормальный режим: каждый час в 00 минут
    scheduler.add_job(
        send_daily_album,
        CronTrigger(minute='0'),
        args=[bot]
    )
    scheduler.start()
    logger.info("Планировщик запущен.")

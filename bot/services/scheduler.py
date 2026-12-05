import logging
from datetime import datetime, time
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from aiogram import Bot
from aiogram.types import InputMediaPhoto, InputMediaVideo

from bot.config import TARGET_CHANNEL_ID, ADMIN_IDS
from bot.services.database import (
    get_setting,
    get_unique_objects,
    get_photos_for_object,
    mark_photos_as_sent,
    get_today_reels
)

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="Europe/Moscow")


async def send_daily_album(bot: Bot, force: bool = False):
    # Если force=True (ручная отправка), пропускаем проверку времени и режимов
    if not force:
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

        # Разделяем на фото и видео
        photos_only = [p for p in photos if not p.file_id.startswith("BAAC")]
        videos_only = [p for p in photos if p.file_id.startswith("BAAC")]

        # 1. Отправляем фото-альбом, если есть фото
        if photos_only:
            media_group = []
            for i, photo in enumerate(photos_only):
                caption = f"Объект: {obj}" if i == 0 else None
                media_group.append(InputMediaPhoto(media=photo.file_id, caption=caption))

            try:
                await bot.send_media_group(chat_id=TARGET_CHANNEL_ID, media=media_group)
                logger.info(f"Отправлен фото-альбом для {obj} ({len(photos_only)} шт).")
                await mark_photos_as_sent([p.id for p in photos_only])
            except Exception as e:
                logger.error(f"Ошибка при отправке фото для {obj}: {e}")

        # 2. Отправляем видео-альбом, если есть видео
        if videos_only:
            media_group = []
            for i, video in enumerate(videos_only):
                caption = f"Объект: {obj}" if i == 0 else None
                media_group.append(InputMediaVideo(media=video.file_id, caption=caption))

            try:
                await bot.send_media_group(chat_id=TARGET_CHANNEL_ID, media=media_group)
                logger.info(f"Отправлен видео-альбом для {obj} ({len(videos_only)} шт).")
                await mark_photos_as_sent([p.id for p in videos_only])
            except Exception as e:
                logger.error(f"Ошибка при отправке видео для {obj}: {e}")


async def send_reel_reminders(bot: Bot):
    today_str = datetime.now().strftime("%Y-%m-%d")
    today_reels = await get_today_reels(today_str)

    if not today_reels:
        return

    # Формируем текст напоминания
    text = "🔔 <b>Напоминание о рилсах на сегодня:</b>\n\n"
    for r in today_reels:
        text += f"• Объект: <b>{r.object_name}</b>\n"
    text += "\nНе забудь выложить их в Instagram! 📱"

    # Отправляем всем админам (тебе и Лере)
    for user_id in ADMIN_IDS:
        try:
            await bot.send_message(chat_id=user_id, text=text)
            logger.info(f"Напоминание о рилсах отправлено пользователю {user_id}.")
        except Exception as e:
            logger.error(f"Не удалось отправить напоминание {user_id}: {e}")


def start_scheduler(bot: Bot):
    # 1. Основная рассылка контента (каждый час в 00 минут)
    scheduler.add_job(
        send_daily_album,
        CronTrigger(minute='0'),
        args=[bot]
    )

    # 2. Утреннее напоминание о рилсах (каждый день в 09:00 МСК)
    scheduler.add_job(
        send_reel_reminders,
        CronTrigger(hour='9', minute='0'),
        args=[bot]
    )

    scheduler.start()
    logger.info("Планировщик запущен (рассылка + напоминания о рилсах).")

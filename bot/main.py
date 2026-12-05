import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from bot.config import BOT_TOKEN
from bot.handlers import start, upload, settings, send_now, reels  # <-- Добавили reels
from bot.services.database import init_db
from bot.services.scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    logger.info("Запуск бота...")

    await init_db()
    logger.info("База данных инициализирована.")

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    # Подключаем роутеры
    dp.include_router(upload.router)
    dp.include_router(start.router)
    dp.include_router(settings.router)
    dp.include_router(send_now.router)
    dp.include_router(reels.router)  # <-- Подключили роутер рилс

    # Запускаем планировщик
    start_scheduler(bot)

    logger.info("Бот запущен и слушает сообщения.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")

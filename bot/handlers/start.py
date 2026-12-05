from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from bot.services.database import get_stats  # <-- Импорт на месте?

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я тестовый бот для MSK Lounge.\n"
        "Я пока только учусь. Скоро научусь принимать фото и рассылать их по расписанию!"
    )


# НОВЫЙ ОБРАБОТЧИК
@router.message(Command("stats"))
async def cmd_stats(message: Message):
    stats = await get_stats()

    if not stats:
        await message.answer("📭 В очереди пока нет фотографий.")
        return

    text = "📊 <b>Статистика очереди:</b>\n\n"

    for obj, count in sorted(stats.items()):
        text += f"• {obj}: <b>{count}</b> шт.\n"

    await message.answer(text)

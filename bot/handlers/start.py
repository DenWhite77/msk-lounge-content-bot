from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from bot.services.database import get_stats
from bot.keyboards import get_main_keyboard
from bot.handlers.settings import cmd_settings

router = Router()


@router.message(Command("start"))
@router.message(lambda message: message.text == "🏠 Главное меню")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я бот для MSK Lounge.\n"
        "Я помогу тебе раскладывать контент по объектам и отправлять его в канал по расписанию.\n\n"
        "Выбери действие на клавиатуре ниже 👇",
        reply_markup=get_main_keyboard()
    )


@router.message(lambda message: message.text == "📊 Статистика")
async def cmd_stats_button(message: Message):
    stats = await get_stats()
    if not stats:
        await message.answer("📭 В очереди пока нет фотографий.", reply_markup=get_main_keyboard())
        return

    text = "📊 <b>Статистика очереди:</b>\n\n"
    for obj, count in sorted(stats.items()):
        text += f"• {obj}: <b>{count}</b> шт.\n"

    await message.answer(text, reply_markup=get_main_keyboard())


@router.message(lambda message: message.text == "📤 Загрузить фото")
async def cmd_upload_button(message: Message):
    # Больше не убираем клавиатуру и не грузим длинным текстом
    await message.answer(
        "Жду фотографии (можно альбомом) 📸",
        reply_markup=get_main_keyboard()
    )


@router.message(lambda message: message.text == "⚙️ Настройки")
async def cmd_settings_button(message: Message):
    await cmd_settings(message)

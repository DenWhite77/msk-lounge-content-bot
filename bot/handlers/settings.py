from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.services.database import get_setting, set_setting
from bot.config import ADMIN_IDS
from bot.keyboards import get_main_keyboard  # <-- Берем отсюда, а не из start.py

router = Router()

SCHEDULES = {
    "morning": "🌅 Утро (08:00–11:00)",
    "day": "☀️ День (12:00–15:00)",
    "evening": "🌙 Вечер (18:00–21:00)",
    "random": "🎲 Рандом (в течение дня)"
}


def get_settings_keyboard():
    builder = InlineKeyboardBuilder()
    for key, name in SCHEDULES.items():
        builder.button(text=name, callback_data=f"set_schedule_{key}")
    builder.adjust(1)
    return builder.as_markup()


@router.message(Command("settings"), F.from_user.id.in_(ADMIN_IDS))
@router.message(lambda message: message.text == "⚙️ Настройки", F.from_user.id.in_(ADMIN_IDS))
async def cmd_settings(message: Message):
    current = await get_setting("schedule", "morning")
    await message.answer(
        f"⚙️ <b>Настройки рассылки</b>\n\n"
        f"Текущий режим: <b>{SCHEDULES.get(current, 'Неизвестно')}</b>\n\n"
        f"Выбери удобное время для отправки альбомов в канал:",
        reply_markup=get_settings_keyboard()
    )


@router.callback_query(F.data.startswith("set_schedule_"))
async def process_schedule_selection(callback: CallbackQuery):
    new_schedule = callback.data.replace("set_schedule_", "")
    await set_setting("schedule", new_schedule)

    await callback.message.edit_text(
        f"✅ Режим рассылки обновлен: <b>{SCHEDULES[new_schedule]}</b>"
    )

    await callback.message.answer(
        "Клавиатура возвращена. Выбери действие:",
        reply_markup=get_main_keyboard()
    )
    await callback.answer("Настройки сохранены!")

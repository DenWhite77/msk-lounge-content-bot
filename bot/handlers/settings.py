from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.services.database import get_setting, set_setting
from bot.config import ADMIN_IDS

router = Router()

# Варианты расписания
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
    builder.adjust(1)  # Кнопки в один столбец
    return builder.as_markup()


@router.message(Command("settings"), F.from_user.id.in_(ADMIN_IDS))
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

    # Сохраняем в базу
    await set_setting("schedule", new_schedule)

    # Обновляем сообщение
    await callback.message.edit_text(
        f"✅ Режим рассылки обновлен: <b>{SCHEDULES[new_schedule]}</b>",
        reply_markup=None  # Убираем кнопки, чтобы не тыкали повторно
    )
    await callback.answer("Настройки сохранены!")

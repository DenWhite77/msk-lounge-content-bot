from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.services.database import clear_queue, clear_archive, clear_all_photos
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
    # Добавляем кнопку настройки времени рилсов
    builder.button(text="⏰ Время напоминаний о рилсах", callback_data="reel_time_settings")
    builder.button(text="🗑 Управление базой", callback_data="manage_db")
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


@router.callback_query(F.data == "manage_db")
async def process_manage_db(callback: CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.button(text="🧹 Очистить очередь (in_queue)", callback_data="db_clear_queue")
    builder.button(text="🗄 Очистить архив (sent)", callback_data="db_clear_archive")
    builder.button(text="💥 Удалить ВСЕ фото", callback_data="db_clear_all")
    builder.adjust(1)

    await callback.message.edit_text(
        "🗑 <b>Управление базой данных</b>\n\n"
        "Выбери, что хочешь удалить. <b>Действие необратимо!</b>",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "db_clear_queue")
async def process_clear_queue(callback: CallbackQuery):
    # Запрашиваем подтверждение (чтобы не удалить случайно)
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, удалить очередь", callback_data="db_confirm_queue")
    builder.button(text="❌ Отмена", callback_data="manage_db")
    builder.adjust(1)

    await callback.message.edit_text(
        "⚠️ Вы уверены, что хотите удалить <b>все фото из очереди</b>?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "db_confirm_queue")
async def process_confirm_queue(callback: CallbackQuery):
    deleted_count = await clear_queue()
    await callback.message.edit_text(
        f"✅ Очередь очищена. Удалено <b>{deleted_count}</b> фото.",
        reply_markup=get_settings_keyboard()
    )
    await callback.answer()


# Возможные варианты времени для напоминаний
REEL_TIMES = {
    "08:00": "🌅 08:00",
    "09:00": "☀️ 09:00 (по умолчанию)",
    "10:00": "🌤 10:00",
    "11:00": "☀️ 11:00",
    "12:00": "🕛 12:00"
}


def get_reel_times_keyboard():
    builder = InlineKeyboardBuilder()
    for time_str, name in REEL_TIMES.items():
        builder.button(text=name, callback_data=f"set_reel_time_{time_str}")
    builder.button(text="⬅️ Назад в настройки", callback_data="back_to_settings")
    builder.adjust(1)
    return builder.as_markup()


@router.callback_query(F.data == "reel_time_settings")
async def process_reel_time_settings(callback: CallbackQuery):
    current_time = await get_setting("reel_time", "09:00")
    await callback.message.edit_text(
        f"⏰ <b>Время напоминаний о рилсах</b>\n\n"
        f"Текущее время: <b>{current_time}</b>\n\n"
        f"Выбери удобное время, когда бот будет присылать напоминание:",
        reply_markup=get_reel_times_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set_reel_time_"))
async def process_set_reel_time(callback: CallbackQuery):
    new_time = callback.data.replace("set_reel_time_", "")
    await set_setting("reel_time", new_time)

    await callback.message.edit_text(
        f"✅ Время напоминаний изменено на <b>{new_time}</b>.",
        reply_markup=get_reel_times_keyboard()
    )
    await callback.answer("Время сохранено!")


@router.callback_query(F.data == "back_to_settings")
async def process_back_to_settings(callback: CallbackQuery):
    # Возвращаемся в главное меню настроек
    current = await get_setting("schedule", "morning")
    await callback.message.edit_text(
        f"⚙️ <b>Настройки рассылки</b>\n\n"
        f"Текущий режим: <b>{SCHEDULES.get(current, 'Неизвестно')}</b>\n\n"
        f"Выбери удобное время для отправки альбомов в канал:",
        reply_markup=get_settings_keyboard()
    )
    await callback.answer()

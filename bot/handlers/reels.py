from datetime import datetime
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.config import ADMIN_IDS
from bot.services.database import add_reel, get_pending_reels, get_today_reels, mark_reel_done
from bot.keyboards import get_main_keyboard, OBJECTS

router = Router()


# Машина состояний для добавления рилса
class ReelStates(StatesGroup):
    waiting_for_object = State()
    waiting_for_date = State()


def get_reels_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить рилс", callback_data="reel_add")],
        [InlineKeyboardButton(text="📋 Список рилс", callback_data="reel_list")],
        [InlineKeyboardButton(text="🔔 Напоминания (вкл/выкл)", callback_data="reel_toggle_reminders")]
    ])


def get_objects_keyboard():
    keyboard = []
    for i in range(0, len(OBJECTS), 2):
        row = [
            InlineKeyboardButton(text=obj, callback_data=f"reel_obj_{obj}")
            for obj in OBJECTS[i:i + 2]
        ]
        keyboard.append(row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


@router.message(F.text == "🎬 Рилсы", F.from_user.id.in_(ADMIN_IDS))
async def cmd_reels(message: Message):
    await message.answer(
        "🎬 <b>Планировщик Reels</b>\n"
        "Здесь ты можешь запланировать выход рилса на определенный день и объект.",
        reply_markup=get_reels_menu()
    )


# Обработка нажатий
@router.callback_query(F.data == "reel_add")
async def process_add_reel(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "Выбери объект, для которого планируется рилс:",
        reply_markup=get_objects_keyboard()
    )
    await state.set_state(ReelStates.waiting_for_object)
    await callback.answer()


@router.callback_query(F.data.startswith("reel_obj_"))
async def process_reel_object(callback: CallbackQuery, state: FSMContext):
    obj_name = callback.data.replace("reel_obj_", "")
    await state.update_data(object_name=obj_name)

    await callback.message.edit_text(
        f"Объект: {obj_name}.\nТеперь напиши дату выхода рилса в формате <b>ГГГГ-ММ-ДД</b> (например, 2026-12-10):",
    )
    await state.set_state(ReelStates.waiting_for_date)
    await callback.answer()


@router.message(ReelStates.waiting_for_date)
async def process_reel_date(message: Message, state: FSMContext):
    date_str = message.text.strip()
    try:
        # Проверяем формат даты
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        await message.answer("❌ Неверный формат даты. Попробуй еще раз (например, 2026-12-10):")
        return

    data = await state.get_data()
    obj_name = data.get("object_name")

    await add_reel(obj_name, date_str)
    await state.clear()

    await message.answer(
        f"✅ Рилс для объекта <b>{obj_name}</b> запланирован на <b>{date_str}</b>.",
        reply_markup=get_main_keyboard()
    )


@router.callback_query(F.data == "reel_list")
async def process_reel_list(callback: CallbackQuery):
    reels = await get_pending_reels()
    if not reels:
        await callback.message.edit_text("📭 Нет запланированных рилсов.")
        return

    text = "📋 <b>Список будущих рилсов:</b>\n\n"
    for r in reels:
        text += f"• {r.scheduled_date} — {r.object_name}\n"

    await callback.message.edit_text(text)
    await callback.answer()

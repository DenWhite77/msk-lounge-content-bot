from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from bot.config import ADMIN_IDS
from bot.services.scheduler import send_daily_album, scheduler
from bot.services.database import get_unique_objects

router = Router()


# Клавиатура с выбором времени
def get_time_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⏱ Через 1 минуту", callback_data="send_now_1"),
            InlineKeyboardButton(text="⏱ Через 10 минут", callback_data="send_now_10")
        ],
        [
            InlineKeyboardButton(text="⏱ Через 30 минут", callback_data="send_now_30")
        ]
    ])


@router.message(F.text == "🚀 Отправить сейчас", F.from_user.id.in_(ADMIN_IDS))
async def cmd_send_now(message: Message):
    # Проверяем, есть ли вообще что отправлять
    objects = await get_unique_objects()
    if not objects:
        await message.answer("📭 В очереди нет фотографий. Сначала загрузи контент.")
        return

    await message.answer(
        "Через сколько времени отправить альбомы в канал?",
        reply_markup=get_time_keyboard()
    )


@router.callback_query(F.data.startswith("send_now_"))
async def process_send_now(callback: CallbackQuery):
    minutes = int(callback.data.replace("send_now_", ""))
    run_time = datetime.now() + timedelta(minutes=minutes)

    # Добавляем задачу в планировщик (одноразовую)
    scheduler.add_job(
        send_daily_album,
        'date',
        run_date=run_time,
        args=[callback.bot],
        id=f"manual_send_{callback.from_user.id}_{run_time.timestamp()}"  # Уникальный ID
    )

    await callback.message.edit_text(
        f"✅ Задача создана!\n"
        f"Альбомы будут отправлены в канал примерно в <b>{run_time.strftime('%H:%M')}</b>.\n\n"
        f"<i>(Бот может отправить на пару секунд позже, в зависимости от нагрузки).</i>"
    )
    await callback.answer("Задача добавлена в планировщик")

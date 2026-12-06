import asyncio
from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from bot.config import ADMIN_IDS
from bot.services.database import add_photo
from bot.keyboards import OBJECTS

router = Router()

# Хранилище: {user_id: [(file_id, timestamp), ...]}
user_photos = {}
# Флаги для отправки меню: {user_id: bool}
menu_sent = {}


def get_objects_keyboard(user_id):
    keyboard = []
    for i in range(0, len(OBJECTS), 2):
        row = [
            InlineKeyboardButton(text=obj, callback_data=f"obj_{obj}_{user_id}")
            for obj in OBJECTS[i:i + 2]
        ]
        keyboard.append(row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


@router.message((F.photo | F.video) & (F.from_user.id.in_(ADMIN_IDS)))
async def handle_media(message: Message):
    user_id = message.from_user.id

    if user_id not in user_photos:
        user_photos[user_id] = []

    # Сохраняем file_id и время получения
    if message.photo:
        user_photos[user_id].append((message.photo[-1].file_id, datetime.now()))
    elif message.video:
        user_photos[user_id].append((message.video.file_id, datetime.now()))

    # Если меню еще не отправлено этому пользователю — отправляем СРАЗУ
    if user_id not in menu_sent:
        menu_sent[user_id] = True
        await message.answer(
            "К какому объекту относятся эти файлы? (можно отправить еще, я подожду)",
            reply_markup=get_objects_keyboard(user_id)
        )


@router.callback_query(F.data.startswith("obj_"))
async def process_object_selection(callback: CallbackQuery):
    parts = callback.data.split("_", 2)
    obj_name = parts[1]
    user_id = int(parts[2])

    if user_id not in user_photos or not user_photos[user_id]:
        await callback.answer("❌ Ошибка: файлы не найдены. Отправьте заново.", show_alert=True)
        return

    # Забираем все фото, которые пришли за последние 60 секунд
    now = datetime.now()
    recent_photos = [
        file_id for file_id, ts in user_photos[user_id]
        if (now - ts).total_seconds() < 60
    ]

    if not recent_photos:
        await callback.answer("❌ Файлы устарели. Отправьте заново.", show_alert=True)
        return

    # Очищаем хранилище
    user_photos[user_id] = []
    menu_sent.pop(user_id, None)

    for file_id in recent_photos:
        await add_photo(file_id, obj_name)

    await callback.message.edit_text(
        f"✅ {len(recent_photos)} файлов успешно добавлены в очередь объекта: <b>{obj_name}</b>"
    )
    await callback.answer()

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from bot.config import ADMIN_IDS
from bot.services.database import add_photo

# Вот здесь мы создаем роутер, который не может найти main.py
router = Router()

OBJECTS = [
    "Серпуховская", "Мытищи", "Крылатское", "Ленинский",
    "Чертаново", "Ходынка", "Митино", "Бережковская", "Общий аккаунт"
]

temp_photos = {}


@router.message(F.photo & (F.from_user.id.in_(ADMIN_IDS)))
async def handle_photo(message: Message):
    photo_file_id = message.photo[-1].file_id
    temp_photos[message.message_id] = photo_file_id

    keyboard = []
    for i in range(0, len(OBJECTS), 2):
        row = [
            InlineKeyboardButton(text=obj, callback_data=f"obj_{obj}_{message.message_id}")
            for obj in OBJECTS[i:i + 2]
        ]
        keyboard.append(row)

    reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

    await message.answer(
        "К какому объекту относится это фото?",
        reply_markup=reply_markup
    )


@router.callback_query(F.data.startswith("obj_"))
async def process_object_selection(callback: CallbackQuery):
    parts = callback.data.split("_")
    obj_name = parts[1]
    msg_id = int(parts[2])

    if msg_id not in temp_photos:
        await callback.answer("Ошибка: фото не найдено. Попробуйте отправить заново.", show_alert=True)
        return

    file_id = temp_photos.pop(msg_id)

    await add_photo(file_id, obj_name)

    await callback.message.edit_text(
        f"✅ Фото успешно добавлено в очередь объекта: <b>{obj_name}</b>"
    )
    await callback.answer()

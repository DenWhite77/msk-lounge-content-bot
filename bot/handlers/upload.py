import asyncio
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from bot.config import ADMIN_IDS
from bot.services.database import add_photo

router = Router()

OBJECTS = [
    "Серпуховская", "Мытищи", "Крылатское", "Ленинский",
    "Чертаново", "Ходынка", "Митино", "Бережковская", "Общий аккаунт"
]

# Хранилище: {group_id: [список file_id]}
temp_photos = {}


def get_objects_keyboard(group_id):
    keyboard = []
    for i in range(0, len(OBJECTS), 2):
        row = [
            InlineKeyboardButton(text=obj, callback_data=f"obj_{obj}_{group_id}")
            for obj in OBJECTS[i:i + 2]
        ]
        keyboard.append(row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# Фоновая задача для отправки меню после сбора альбома
async def send_menu_after_delay(message: Message, group_id):
    await asyncio.sleep(1.0)  # Ждем 1 секунду, чтобы собрать все фото

    if group_id in temp_photos and temp_photos[group_id]:
        # Отправляем меню только один раз
        await message.answer(
            f"Получено {len(temp_photos[group_id])} фото.\nК какому объекту они относятся?",
            reply_markup=get_objects_keyboard(group_id)
        )


@router.message(F.photo & (F.from_user.id.in_(ADMIN_IDS)))
async def handle_photo(message: Message):
    group_id = message.media_group_id or message.message_id

    if group_id not in temp_photos:
        temp_photos[group_id] = []
        # Если это первый файл из группы (или одиночное фото), запускаем таймер на отправку меню
        asyncio.create_task(send_menu_after_delay(message, group_id))

    temp_photos[group_id].append(message.photo[-1].file_id)


@router.callback_query(F.data.startswith("obj_"))
async def process_object_selection(callback: CallbackQuery):
    parts = callback.data.split("_", 2)  # split с maxsplit=2, чтобы не ломать названия с подчеркиваниями (если будут)
    obj_name = parts[1]
    group_id_str = parts[2]

    # Ищем ключ в словаре (он может быть строкой или числом)
    group_id = group_id_str
    if group_id not in temp_photos and group_id.isdigit():
        group_id = int(group_id_str)

    if group_id not in temp_photos:
        await callback.answer("Ошибка: фото не найдено. Отправьте заново.", show_alert=True)
        return

    file_ids = temp_photos.pop(group_id)

    for file_id in file_ids:
        await add_photo(file_id, obj_name)

    await callback.message.edit_text(
        f"✅ {len(file_ids)} фото успешно добавлены в очередь объекта: <b>{obj_name}</b>"
    )
    await callback.answer()

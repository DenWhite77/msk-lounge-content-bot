from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_main_keyboard():
    btn_upload = KeyboardButton(text="📤 Загрузить фото")
    btn_stats = KeyboardButton(text="📊 Статистика")
    btn_settings = KeyboardButton(text="⚙️ Настройки")
    btn_home = KeyboardButton(text="🏠 Главное меню")

    # Располагаем кнопки: две сверху, две снизу
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[btn_upload, btn_stats], [btn_settings, btn_home]],
        resize_keyboard=True,
        input_field_placeholder="Выбери действие или отправь фото..."
    )
    return keyboard

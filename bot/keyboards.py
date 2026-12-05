from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_main_keyboard():
    btn_upload = KeyboardButton(text="📤 Загрузить фото")
    btn_stats = KeyboardButton(text="📊 Статистика")
    btn_settings = KeyboardButton(text="⚙️ Настройки")
    btn_send_now = KeyboardButton(text="🚀 Отправить сейчас")
    btn_reels = KeyboardButton(text="🎬 Рилсы")
    btn_home = KeyboardButton(text="🏠 Главное меню")

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [btn_upload, btn_stats],
            [btn_settings, btn_send_now],
            [btn_reels, btn_home]
        ],
        resize_keyboard=True,
        input_field_placeholder="Выбери действие или отправь фото..."
    )
    return keyboard


# Список объектов (вынесем сюда, чтобы не дублировать в upload.py и reels.py)
OBJECTS = [
    "Серпуховская", "Мытищи", "Крылатское", "Ленинский",
    "Чертаново", "Ходынка", "Митино", "Бережковская", "Общий аккаунт"
]

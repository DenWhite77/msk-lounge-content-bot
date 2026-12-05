import os
from dotenv import load_dotenv

load_dotenv()

# Режим работы
IS_TEST_MODE = os.getenv("IS_TEST_MODE", "True").lower() in ("true", "1", "t")

if IS_TEST_MODE:
    BOT_TOKEN = os.getenv("TEST_BOT_TOKEN")
    TARGET_CHANNEL_ID = os.getenv("TEST_CHANNEL_ID")
    print("⚠️ ЗАПУЩЕН В ТЕСТОВОМ РЕЖИМЕ")
else:
    BOT_TOKEN = os.getenv("PROD_BOT_TOKEN")
    TARGET_CHANNEL_ID = os.getenv("PROD_CHANNEL_ID")
    print("🚀 ЗАПУЩЕН В БОЕВОМ РЕЖИМЕ")

if not BOT_TOKEN:
    raise ValueError(f"Токен для выбранного режима (IS_TEST_MODE={IS_TEST_MODE}) не найден!")

if not TARGET_CHANNEL_ID:
    raise ValueError(f"ID канала для выбранного режима (IS_TEST_MODE={IS_TEST_MODE}) не найден!")

TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")

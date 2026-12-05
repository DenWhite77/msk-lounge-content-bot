from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я тестовый бот для MSK Lounge.\n"
        "Я пока только учусь. Скоро научусь принимать фото и рассылать их по расписанию!"
    )

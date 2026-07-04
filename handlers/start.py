import logging
from aiogram import Router, types
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

logger = logging.getLogger(__name__)
router = Router()

def build_main_menu(user: types.User):
    builder = InlineKeyboardBuilder()
    builder.button(text="📄 Документ", callback_data="action:doc")
    builder.button(text="📊 Презентация", callback_data="action:pres")
    builder.button(text="💬 Задать вопрос", callback_data="action:question")
    builder.button(text="⚙️ Настройки", callback_data="settings:open")  # ← уникальный callback
    builder.adjust(1)
    return builder.as_markup()

@router.message(CommandStart())
async def start_handler(message: types.Message, db_conn):
    user = message.from_user
    logger.info(f"/start от {user.id}")

    async with db_conn.cursor() as cur:
        await cur.execute(
            """INSERT INTO users (id, username, first_name, last_name)
               VALUES (%s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE
               username = VALUES(username),
               first_name = VALUES(first_name),
               last_name = VALUES(last_name)""",
            (user.id, user.username, user.first_name, user.last_name)
        )

    await message.answer(
        f"Привет, {user.first_name}! Я бот с ИИ.\nВыберите действие:",
        reply_markup=build_main_menu(user)
    )
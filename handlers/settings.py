import logging
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import CallbackQuery
from handlers.start import build_main_menu

logger = logging.getLogger(__name__)
router = Router()

AVAILABLE_PROVIDERS = {
    "ollama": "🦙 Ollama (локальная)",
    "openai": "🧠 OpenAI (GPT-4o)",
    "claude": "📜 Anthropic (Claude)",
}

@router.message(Command("settings"))
@router.callback_query(F.data == "settings:open")
async def settings_menu(event: types.Message | CallbackQuery, db_conn):
    if isinstance(event, types.Message):
        msg = event
    else:
        msg = event.message
        await event.answer()

    user_id = event.from_user.id
    logger.info(f"Открытие настроек для {user_id}")

    async with db_conn.cursor() as cur:
        await cur.execute("SELECT ai_provider FROM users WHERE id = %s", (user_id,))
        row = await cur.fetchone()
        current = row[0] if row else "ollama"

    builder = InlineKeyboardBuilder()
    for key, label in AVAILABLE_PROVIDERS.items():
        mark = " ✅" if key == current else ""
        builder.button(text=label + mark, callback_data=f"set_provider:{key}")
    builder.button(text="🔙 Назад", callback_data="back_to_menu")
    builder.adjust(1)

    await msg.answer("Выберите AI-провайдера:", reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("set_provider:"))
async def set_provider(callback: CallbackQuery, db_conn):
    provider = callback.data.split(":")[1]
    user_id = callback.from_user.id
    logger.info(f"Пользователь {user_id} выбрал {provider}")

    from config import OPENAI_API_KEY, ANTHROPIC_API_KEY
    if provider == "openai" and not OPENAI_API_KEY:
        await callback.answer("❌ Не задан OPENAI_API_KEY в .env", show_alert=True)
        return
    if provider == "claude" and not ANTHROPIC_API_KEY:
        await callback.answer("❌ Не задан ANTHROPIC_API_KEY в .env", show_alert=True)
        return

    async with db_conn.cursor() as cur:
        await cur.execute(
            "INSERT INTO users (id, ai_provider) VALUES (%s, %s) "
            "ON DUPLICATE KEY UPDATE ai_provider = VALUES(ai_provider)",
            (user_id, provider)
        )

    await callback.answer(f"✅ Выбран {AVAILABLE_PROVIDERS[provider]}")
    await settings_menu(callback, db_conn)


@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery):
    logger.info("Возврат в главное меню")
    await callback.answer()
    await callback.message.answer("Главное меню:", reply_markup=build_main_menu(callback.from_user))
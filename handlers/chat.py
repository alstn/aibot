import logging
from aiogram import Router, types, F

logger = logging.getLogger(__name__)
router = Router()

@router.message(F.text, ~F.text.startswith("/"))
async def chat_message(message: types.Message, db_conn):
    user_id = message.from_user.id
    user_text = message.text
    logger.info(f"Сообщение от {user_id}: {user_text[:50]}...")

    # Узнаём выбранного провайдера из БД
    async with db_conn.cursor() as cur:
        await cur.execute("SELECT ai_provider FROM users WHERE id = %s", (user_id,))
        row = await cur.fetchone()
        ai_provider = row[0] if row else "ollama"
    logger.info(f"Провайдер: {ai_provider}")

    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        from services.ai_service import get_ai_response
        reply = await get_ai_response(user_id, user_text, db_conn, ai_provider)
        logger.info(f"Ответ от ИИ: {reply[:50]}...")
    except Exception as e:
        logger.exception("Ошибка в chat_message")
        reply = f"⚠️ Ошибка при обращении к ИИ: {e}"

    # Отправляем ответ (учитывая лимит в 4096 символов)
    if len(reply) > 4096:
        for i in range(0, len(reply), 4096):
            await message.answer(reply[i:i+4096])
    else:
        await message.answer(reply)
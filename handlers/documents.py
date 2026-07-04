import logging
from aiogram import Router, F, types
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from services.document_generator import (
    generate_document_content,
    create_docx,
    create_pptx
)

logger = logging.getLogger(__name__)
router = Router()

class DocumentForm(StatesGroup):
    doc_type = State()
    topic = State()
    style = State()

@router.callback_query(F.data.startswith("action:"))
async def action_handler(callback: CallbackQuery, state: FSMContext):
    action = callback.data.split(":")[1]
    logger.info(f"Action: {action}, user={callback.from_user.id}")
    await callback.answer()

    if action == "doc":
        await state.set_state(DocumentForm.topic)
        await state.update_data(doc_type="docx")
        await callback.message.answer("Введите тему документа:")
    elif action == "pres":
        await state.set_state(DocumentForm.topic)
        await state.update_data(doc_type="pptx")
        await callback.message.answer("Введите тему презентации:")
    elif action == "question":
        await callback.message.answer("Задайте ваш вопрос, и я постараюсь ответить.")
        await state.clear()

    await callback.message.edit_reply_markup(reply_markup=None)

@router.message(DocumentForm.topic)
async def process_topic(message: types.Message, state: FSMContext):
    await state.update_data(topic=message.text)
    await state.set_state(DocumentForm.style)

    builder = InlineKeyboardBuilder()
    builder.button(text="Формальный", callback_data="style:formal")
    builder.button(text="Креативный", callback_data="style:creative")
    builder.button(text="Технический", callback_data="style:technical")
    builder.button(text="Стандартный", callback_data="style:professional")
    builder.adjust(2)
    await message.answer("Выберите стиль:", reply_markup=builder.as_markup())

@router.callback_query(F.data.startswith("style:"))
async def process_style(callback: CallbackQuery, state: FSMContext, db_conn):
    style = callback.data.split(":")[1]
    data = await state.get_data()
    topic = data['topic']
    doc_type = data['doc_type']
    logger.info(f"Генерация {doc_type} на тему '{topic}', стиль {style}")

    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer("⏳ Генерирую контент...")

    try:
        # Получаем ai_provider пользователя
        async with db_conn.cursor() as cur:
            await cur.execute("SELECT ai_provider FROM users WHERE id = %s", (callback.from_user.id,))
            row = await cur.fetchone()
            ai_provider = row[0] if row else "ollama"

        content = await generate_document_content(topic, doc_type, style, ai_provider)
        await state.update_data(content=content)

        if doc_type == "docx":
            file_stream = await create_docx(content, topic)
            filename = f"{topic[:30].replace(' ', '_')}.docx"
        else:
            file_stream = await create_pptx(content, topic)
            filename = f"{topic[:30].replace(' ', '_')}.pptx"

        document = BufferedInputFile(file_stream.getvalue(), filename)
        await callback.message.answer_document(document)
        logger.info("Файл отправлен")

        async with db_conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO document_requests (user_id, doc_type, topic, style, status, content) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (callback.from_user.id, doc_type, topic, style, 'completed', content)
            )
    except Exception as e:
        logger.exception("Ошибка при создании документа")
        await callback.message.answer(f"❌ Не удалось создать документ: {e}")
        async with db_conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO document_requests (user_id, doc_type, topic, style, status) "
                "VALUES (%s,%s,%s,%s,%s)",
                (callback.from_user.id, doc_type, topic, style, 'failed')
            )
    finally:
        await state.clear()
import aiomysql
from services.ai_clients import create_ai_client

MAX_HISTORY_LENGTH = 10

async def get_ai_response(user_id: int, user_text: str, db_conn, ai_provider: str = "ollama") -> str:
    """
    Получает ответ от AI с учётом истории, используя переданного провайдера.
    """
    client = create_ai_client(ai_provider)

    # Сохраняем сообщение пользователя
    await _save_message(db_conn, user_id, "user", user_text)

    # Загружаем историю
    history = await _load_history(db_conn, user_id, limit=MAX_HISTORY_LENGTH * 2)

    messages = [
        {"role": "system", "content": "Ты полезный ассистент в Telegram. Отвечай вежливо и по делу."}
    ]
    for msg in history:
        role = "user" if msg["role"] == "user" else "assistant"
        messages.append({"role": role, "content": msg["content"]})

    # Выбор модели под провайдера
    if ai_provider == "openai":
        model = "gpt-4o-mini"
    elif ai_provider == "claude":
        model = "claude-3-haiku-20240307"
    else:
        model = "qwen2.5:3b"

    # Запрос
    if ai_provider == "claude":
        # Для Claude системный промпт передаётся отдельно
        system = messages[0]["content"]
        user_messages = messages[1:]
        resp = await client.messages.create(
            model=model,
            max_tokens=1000,
            system=system,
            messages=[{"role": m["role"], "content": m["content"]} for m in user_messages],
        )
        reply_text = resp.content[0].text
    else:
        resp = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=1000,
        )
        reply_text = resp.choices[0].message.content.strip()

    await _save_message(db_conn, user_id, "assistant", reply_text)
    return reply_text


async def _save_message(conn, user_id: int, role: str, content: str):
    async with conn.cursor() as cur:
        await cur.execute(
            "INSERT INTO messages (user_id, role, content) VALUES (%s, %s, %s)",
            (user_id, role, content)
        )


async def _load_history(conn, user_id: int, limit: int = 20):
    async with conn.cursor(aiomysql.DictCursor) as cur:
        await cur.execute(
            """SELECT role, content FROM messages
               WHERE user_id = %s
               ORDER BY id DESC
               LIMIT %s""",
            (user_id, limit)
        )
        rows = await cur.fetchall()
    return list(reversed(rows))
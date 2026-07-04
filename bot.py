import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.session.aiohttp import AiohttpSession
from config import BOT_TOKEN
from database import create_pool, init_db
from middlewares.db_middleware import DbSessionMiddleware
from handlers.start import router as start_router
from handlers.settings import router as settings_router
from handlers.documents import router as documents_router
from handlers.chat import router as chat_router

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),   # лог в файл
        logging.StreamHandler()                              # лог в консоль
    ]
)
logger = logging.getLogger(__name__)

async def main():
    logger.info("Запуск бота...")
    pool = await create_pool()
    await init_db(pool)
    logger.info("База данных готова")

    session = AiohttpSession(proxy="socks5://127.0.0.1:10808")
    bot = Bot(token=BOT_TOKEN, session=session)
    dp = Dispatcher(storage=MemoryStorage())

    dp.update.middleware(DbSessionMiddleware(pool))
    dp.include_router(start_router)
    dp.include_router(settings_router)
    dp.include_router(documents_router)
    dp.include_router(chat_router)

    logger.info("Бот начал поллинг")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
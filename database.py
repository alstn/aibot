import aiomysql
from config import MYSQL_CONFIG, MYSQL_CONFIG as cfg

async def create_pool():
    return await aiomysql.create_pool(
        host=cfg["host"],
        port=cfg["port"],
        user=cfg["user"],
        password=cfg["password"],
        db=cfg["db"],
        autocommit=True,
        minsize=2,
        maxsize=10,
    )

async def init_db(pool):
    """Создать таблицы, если их нет."""
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            from models import CREATE_TABLES_SQL
            for statement in CREATE_TABLES_SQL.split(";"):
                if statement.strip():
                    await cur.execute(statement)
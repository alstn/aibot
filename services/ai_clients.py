import httpx
from openai import AsyncOpenAI
from config import OPENAI_API_KEY, ANTHROPIC_API_KEY

try:
    import anthropic
except ImportError:
    anthropic = None

def create_ai_client(provider: str):
    """
    Возвращает готовый клиент для указанного провайдера.
    """
    if provider == "openai":
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY не задан в .env")
        return AsyncOpenAI(api_key=OPENAI_API_KEY)

    elif provider == "claude":
        if not ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY не задан в .env")
        if anthropic is None:
            raise ImportError("Установите pip install anthropic")
        return anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY)

    else:  # ollama
        # Локальный клиент без прокси
        http_client = httpx.AsyncClient(proxy=None, trust_env=False)
        return AsyncOpenAI(
            base_url="http://localhost:11434/v1",
            api_key="ollama",
            http_client=http_client,
        )
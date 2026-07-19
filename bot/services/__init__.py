"""Services package.

- core/      — работа бота (постинг, расписание, эмодзи)
- external/ — внешние интеграции (LLM, обработка фото)
"""

from bot.services.core import EmojiService, PosterService, PostScheduler
from bot.services.external import ImageProcessor, OpenRouterClient, PostGenerator

__all__ = [
    "EmojiService",
    "ImageProcessor",
    "OpenRouterClient",
    "PostGenerator",
    "PosterService",
    "PostScheduler",
]

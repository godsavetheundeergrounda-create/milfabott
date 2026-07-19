"""Удаление фона и вписывание в прозрачный квадрат (для кастомных эмодзи)."""

from __future__ import annotations

import asyncio
import logging
from io import BytesIO
from typing import Any

from PIL import Image

logger = logging.getLogger(__name__)

DEFAULT_SIZE = 512
# Лёгкая модель (~4 МБ). u2net (~176 МБ) слишком тяжёлый для первого запуска.
DEFAULT_MODEL = "u2netp"

try:
    _RESAMPLE = Image.Resampling.LANCZOS
except AttributeError:  # Pillow < 9.1
    _RESAMPLE = Image.LANCZOS


class ImageProcessor:
    """CPU-bound обработка изображений (rembg + Pillow)."""

    def __init__(
        self,
        size: int = DEFAULT_SIZE,
        model: str = DEFAULT_MODEL,
    ) -> None:
        self.size = size
        self.model = model
        self._session: Any | None = None

    def _get_session(self) -> Any:
        if self._session is None:
            from rembg import new_session

            logger.info("Loading rembg session model=%s", self.model)
            self._session = new_session(self.model)
            logger.info("rembg session ready")
        return self._session

    def remove_background(self, image_bytes: bytes) -> Image.Image:
        """Удаляет фон, возвращает RGBA."""
        from rembg import remove

        with Image.open(BytesIO(image_bytes)) as src:
            result = remove(src.convert("RGBA"), session=self._get_session())

        if not isinstance(result, Image.Image):
            result = Image.open(BytesIO(result))

        return result.convert("RGBA")

    def frame_square(self, image: Image.Image, size: int | None = None) -> Image.Image:
        """Вписывает изображение в прозрачный квадрат без обрезки (letterbox)."""
        target = size if size is not None else self.size
        rgba = image.convert("RGBA")
        width, height = rgba.size

        if width == 0 or height == 0:
            scaled = rgba
        else:
            scale = min(target / width, target / height)
            new_width = max(1, round(width * scale))
            new_height = max(1, round(height * scale))
            scaled = rgba.resize((new_width, new_height), _RESAMPLE)

        canvas = Image.new("RGBA", (target, target), (0, 0, 0, 0))
        x = (target - scaled.width) // 2
        y = (target - scaled.height) // 2
        canvas.paste(scaled, (x, y), scaled)
        return canvas

    def process_bytes(self, image_bytes: bytes, size: int | None = None) -> bytes:
        """Удаляет фон, вписывает в квадрат, возвращает PNG-байты."""
        no_bg = self.remove_background(image_bytes)
        framed = self.frame_square(no_bg, size=size)
        out = BytesIO()
        framed.save(out, format="PNG")
        return out.getvalue()

    async def process_bytes_async(
        self, image_bytes: bytes, size: int | None = None
    ) -> bytes:
        """Асинхронная обёртка — rembg не блокирует event loop."""
        return await asyncio.to_thread(self.process_bytes, image_bytes, size)

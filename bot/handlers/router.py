"""Message and callback handlers."""

import logging
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from bot.config import Settings
from bot.database.db import Database
from bot.keyboards.menus import (
    CB_BG_DONE,
    CB_BG_REMOVE,
    CB_CHANNEL,
    CB_EMOJI,
    CB_MAIN,
    CB_POST_NOW,
    CB_PREVIEW,
    CB_PUBLISH_PREVIEWED,
    CB_RECENT,
    CB_SCHEDULE,
    CB_SET_CHANNEL,
    CB_SETTINGS,
    CB_STATS,
    CB_TIME_EVENING,
    CB_TIME_MORNING,
    CB_TIME_SET,
    CB_TOGGLE,
    back_keyboard,
    bg_remove_keyboard,
    channel_setup_keyboard,
    main_back_keyboard,
    main_menu_keyboard,
    preview_result_keyboard,
    settings_keyboard,
    time_presets_keyboard,
)
from bot.services.core import EmojiService, PosterService, PostScheduler
from bot.services.external import ImageProcessor

logger = logging.getLogger(__name__)

_IMAGE_MIME_PREFIXES = ("image/",)
_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")


def _is_owner(user_id: int, settings: Settings) -> bool:
    return user_id == settings.owner_id


async def _get_posting_enabled(database: Database) -> bool:
    return await database.get_bool_setting("posting_enabled", default=True)


def _file_stem(filename: str | None) -> str:
    return Path(filename or "emoji").stem or "emoji"


def setup_handlers(
    router: Router,
    settings: Settings,
    database: Database,
    poster: PosterService,
    scheduler: PostScheduler,
    emoji_service: EmojiService,
    image_processor: ImageProcessor,
) -> None:
    # Владельцы в режиме «пришли фото — уберу фон»
    awaiting_bg_photo: set[int] = set()

    @router.message(CommandStart())
    async def cmd_start(message: Message) -> None:
        if not _is_owner(message.from_user.id, settings):
            await message.answer("Привет! Это приватный бот для управления каналом.")
            return

        awaiting_bg_photo.discard(message.from_user.id)
        await database.set_setting("owner_id", str(settings.owner_id))
        enabled = await _get_posting_enabled(database)
        channel_id = await database.get_setting("channel_id")

        welcome = (
            "Привет, котан! 💋\n\n"
            "Я бот для канала <b>milfyria_0_&lt;</b>.\n"
            "Всё управление — через кнопки ниже.\n\n"
        )
        if not channel_id:
            welcome += "⚠️ Канал ещё не настроен — зайди в Настройки → Канал.\n"

        await message.answer(
            welcome,
            reply_markup=main_menu_keyboard(enabled),
            parse_mode="HTML",
        )

    @router.callback_query(F.data == CB_MAIN)
    async def cb_main(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        awaiting_bg_photo.discard(callback.from_user.id)
        enabled = await _get_posting_enabled(database)
        await callback.message.edit_text(
            "🏠 <b>Главное меню</b>\n\nВыбери действие:",
            reply_markup=main_menu_keyboard(enabled),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(F.data == CB_BG_REMOVE)
    async def cb_bg_remove(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        awaiting_bg_photo.add(callback.from_user.id)
        await callback.message.edit_text(
            "🖼 <b>Удаление фона</b>\n\n"
            "Пришли фото или файл изображения (png/jpg/webp).\n"
            f"Бот уберёт фон и впишет картинку в прозрачный квадрат "
            f"{image_processor.size}×{image_processor.size} (PNG).\n\n"
            "Можно слать несколько подряд. Когда закончишь — нажми «Готово».",
            reply_markup=bg_remove_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(F.data == CB_BG_DONE)
    async def cb_bg_done(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        awaiting_bg_photo.discard(callback.from_user.id)
        enabled = await _get_posting_enabled(database)
        await callback.message.edit_text(
            "✅ Режим обработки изображений выключен.\n\n🏠 <b>Главное меню</b>",
            reply_markup=main_menu_keyboard(enabled),
            parse_mode="HTML",
        )
        await callback.answer()

    async def _process_and_reply(
        *,
        message: Message,
        bot: Bot,
        file_id: str,
        filename_stem: str,
    ) -> None:
        status = await message.answer("⏳ Убираю фон…")
        try:
            file = await bot.get_file(file_id)
            buf = await bot.download_file(file.file_path)
            image_bytes = buf.read() if hasattr(buf, "read") else bytes(buf)

            png_bytes = await image_processor.process_bytes_async(image_bytes)
            document = BufferedInputFile(
                png_bytes,
                filename=f"{filename_stem}_{image_processor.size}.png",
            )
            await message.answer_document(
                document=document,
                caption=(
                    f"✅ Готово: без фона, {image_processor.size}×{image_processor.size} PNG.\n"
                    "Можно слать следующее фото или нажать «Готово»."
                ),
                reply_markup=bg_remove_keyboard(),
            )
        except Exception as e:
            logger.exception("Background removal failed")
            await message.answer(
                f"❌ Ошибка обработки: {e}",
                reply_markup=bg_remove_keyboard(),
            )
        finally:
            try:
                await status.delete()
            except Exception:
                pass

    @router.message(F.photo)
    async def on_photo(message: Message, bot: Bot) -> None:
        if not _is_owner(message.from_user.id, settings):
            return
        if message.from_user.id not in awaiting_bg_photo:
            return

        photo = message.photo[-1]
        await _process_and_reply(
            message=message,
            bot=bot,
            file_id=photo.file_id,
            filename_stem="emoji",
        )

    @router.message(F.document)
    async def on_document(message: Message, bot: Bot) -> None:
        if not _is_owner(message.from_user.id, settings):
            return
        if message.from_user.id not in awaiting_bg_photo:
            return

        doc = message.document
        mime = (doc.mime_type or "").lower()
        name = (doc.file_name or "image").lower()
        is_image = mime.startswith(_IMAGE_MIME_PREFIXES) or name.endswith(
            _IMAGE_EXTENSIONS
        )
        if not is_image:
            await message.answer(
                "Нужен файл изображения (png/jpg/webp).",
                reply_markup=bg_remove_keyboard(),
            )
            return

        await _process_and_reply(
            message=message,
            bot=bot,
            file_id=doc.file_id,
            filename_stem=_file_stem(doc.file_name),
        )

    @router.callback_query(F.data == CB_POST_NOW)
    async def cb_post_now(callback: CallbackQuery, bot: Bot) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        await callback.answer("Генерирую пост...")
        await callback.message.edit_text("⏳ Генерирую и публикую пост...")

        try:
            raw_text, model = await poster.generate_and_post(trigger_type="manual")
            preview = emoji_service.preview_text(raw_text)
            await callback.message.edit_text(
                f"✅ <b>Пост опубликован!</b>\n"
                f"Модель: <code>{model}</code>\n\n"
                f"{preview}",
                reply_markup=main_back_keyboard(),
                parse_mode="HTML",
            )
        except Exception as e:
            logger.exception("Manual post failed")
            await callback.message.edit_text(
                f"❌ Ошибка: {e}",
                reply_markup=main_back_keyboard(),
            )

    @router.callback_query(F.data == CB_PREVIEW)
    async def cb_preview(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        await callback.answer("Генерирую превью...")
        await callback.message.edit_text("⏳ Генерирую превью (без публикации)...")

        try:
            raw_text, model = await poster.send_preview_to_owner(settings.owner_id)
            await callback.message.edit_text(
                "👀 Превью отправлено выше ↑\n\n"
                "Понравился пост? Опубликуй его прямо сейчас "
                "(без повторной генерации) или вернись в меню.",
                reply_markup=preview_result_keyboard(),
            )
        except Exception as e:
            logger.exception("Preview failed")
            await callback.message.edit_text(
                f"❌ Ошибка: {e}",
                reply_markup=main_back_keyboard(),
            )

    @router.callback_query(F.data == CB_PUBLISH_PREVIEWED)
    async def cb_publish_previewed(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        await callback.answer("Публикую...")
        await callback.message.edit_text("⏳ Публикую пост из превью...")

        try:
            raw_text, model = await poster.publish_pending_preview()
            preview = emoji_service.preview_text(raw_text)
            await callback.message.edit_text(
                f"✅ <b>Пост опубликован!</b>\n"
                f"Модель: <code>{model}</code>\n\n"
                f"{preview}",
                reply_markup=main_back_keyboard(),
                parse_mode="HTML",
            )
        except Exception as e:
            logger.exception("Publishing previewed post failed")
            await callback.message.edit_text(
                f"❌ Ошибка: {e}",
                reply_markup=main_back_keyboard(),
            )

    @router.callback_query(F.data == CB_TOGGLE)
    async def cb_toggle(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        current = await _get_posting_enabled(database)
        new_value = not current
        await database.set_bool_setting("posting_enabled", new_value)

        status = "включён" if new_value else "на паузе"
        await callback.answer(f"Автопостинг {status}")
        await callback.message.edit_reply_markup(
            reply_markup=main_menu_keyboard(new_value)
        )

    @router.callback_query(F.data == CB_SETTINGS)
    async def cb_settings(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        channel_id = await database.get_setting("channel_id", "не задан")
        await callback.message.edit_text(
            f"⚙️ <b>Настройки</b>\n\n"
            f"Канал: <code>{channel_id}</code>",
            reply_markup=settings_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(F.data == CB_SCHEDULE)
    async def cb_schedule(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        info = await scheduler.get_next_posts_info()
        await callback.message.edit_text(
            f"📅 <b>Расписание</b>\n\n{info}",
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(F.data == CB_CHANNEL)
    async def cb_channel(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        channel_id = await database.get_setting("channel_id")
        text = (
            "📢 <b>Канал для постинга</b>\n\n"
            "Чтобы бот постил в канал:\n"
            "1. Добавь бота админом в канал\n"
            "2. Перешли сюда любое сообщение из канала\n"
            "   <i>или</i> нажми кнопку ниже, если это канал\n\n"
        )
        if channel_id:
            text += f"Текущий канал: <code>{channel_id}</code>"
        else:
            text += "Канал пока не задан."

        await callback.message.edit_text(
            text,
            reply_markup=channel_setup_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.message(F.forward_origin)
    async def on_forwarded_channel(message: Message) -> None:
        if not _is_owner(message.from_user.id, settings):
            return
        # В режиме обработки картинок не перехватываем пересланные фото
        if message.from_user.id in awaiting_bg_photo and (
            message.photo or message.document
        ):
            return

        origin = message.forward_origin
        chat = None
        if origin and origin.type == "channel":
            chat = origin.chat
        elif message.forward_from_chat:
            chat = message.forward_from_chat

        if chat and chat.type in ("channel", "supergroup", "group"):
            await database.set_setting("channel_id", str(chat.id))
            title = getattr(chat, "title", None) or str(chat.id)
            await message.answer(
                f"✅ Канал установлен: <b>{title}</b>\n"
                f"ID: <code>{chat.id}</code>",
                reply_markup=settings_keyboard(),
                parse_mode="HTML",
            )

    @router.callback_query(F.data == CB_SET_CHANNEL)
    async def cb_set_channel(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        chat = callback.message.chat
        if chat.type not in ("channel", "supergroup", "group"):
            await callback.answer(
                "Эта кнопка работает только в канале/группе",
                show_alert=True,
            )
            return

        await database.set_setting("channel_id", str(chat.id))
        await callback.answer("Канал сохранён!")
        await callback.message.edit_text(
            f"✅ Канал установлен: <code>{chat.id}</code>",
            reply_markup=settings_keyboard(),
            parse_mode="HTML",
        )

    @router.callback_query(F.data == CB_TIME_MORNING)
    async def cb_time_morning(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        m_start = await database.get_setting("morning_start", "08:00")
        m_end = await database.get_setting("morning_end", "12:00")
        await callback.message.edit_text(
            f"🌅 <b>Утреннее окно</b>\n\n"
            f"Сейчас: {m_start} – {m_end}\n"
            f"Выбери пресет:",
            reply_markup=time_presets_keyboard("morning"),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(F.data == CB_TIME_EVENING)
    async def cb_time_evening(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        e_start = await database.get_setting("evening_start", "18:00")
        e_end = await database.get_setting("evening_end", "23:00")
        await callback.message.edit_text(
            f"🌙 <b>Вечернее окно</b>\n\n"
            f"Сейчас: {e_start} – {e_end}\n"
            f"Выбери пресет:",
            reply_markup=time_presets_keyboard("evening"),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(F.data.startswith(f"{CB_TIME_SET}:"))
    async def cb_time_set(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        parts = callback.data.split(":")
        if len(parts) != 4:
            await callback.answer("Неверный формат", show_alert=True)
            return

        _, period, start, end = parts
        await database.set_setting(f"{period}_start", start)
        await database.set_setting(f"{period}_end", end)
        await scheduler.reschedule_all()

        label = "утреннее" if period == "morning" else "вечернее"
        await callback.answer(f"{label.capitalize()} окно: {start}–{end}")
        await callback.message.edit_text(
            f"✅ {label.capitalize()} окно обновлено: {start} – {end}\n"
            f"Расписание пересчитано.",
            reply_markup=settings_keyboard(),
            parse_mode="HTML",
        )

    @router.callback_query(F.data == CB_EMOJI)
    async def cb_emoji(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        configured, total = emoji_service.get_configured_count()
        emojis = emoji_service.get_available_emojis()
        sample = ", ".join(emojis[:10])

        await callback.message.edit_text(
            f"✨ <b>Кастомные эмодзи</b>\n\n"
            f"Настроено: {configured}/{total}\n"
            f"Доступные названия: {sample}...\n\n"
            f"ID эмодзи хранятся в <code>config/emoji_map.json</code>.\n"
            f"Загрузи пак через @Stickers (Premium), затем впиши custom_emoji_id.",
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(F.data == CB_STATS)
    async def cb_stats(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        stats = await database.get_model_stats_today()
        if not stats:
            text = "📊 <b>Статистика моделей за сегодня</b>\n\nПока нет запросов."
        else:
            lines = [
                f"• {s['model_name']}: {s['total']} запросов "
                f"({s['successes']} успешных)"
                for s in stats
            ]
            text = (
                "📊 <b>Статистика моделей за сегодня</b>\n\n"
                + "\n".join(lines)
            )

        await callback.message.edit_text(
            text,
            reply_markup=main_back_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()

    @router.callback_query(F.data == CB_RECENT)
    async def cb_recent(callback: CallbackQuery) -> None:
        if not _is_owner(callback.from_user.id, settings):
            await callback.answer("Нет доступа", show_alert=True)
            return

        posts = await database.get_recent_posts(5)
        if not posts:
            text = "📜 <b>Последние посты</b>\n\nПока пусто."
        else:
            lines = []
            for p in posts:
                preview = emoji_service.preview_text(p["post_text"])
                short = preview[:120] + ("..." if len(preview) > 120 else "")
                lines.append(
                    f"<i>{p['created_at']}</i> [{p['trigger_type']}]\n{short}"
                )
            text = "📜 <b>Последние посты</b>\n\n" + "\n\n".join(lines)

        await callback.message.edit_text(
            text,
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()

"""Inline and reply keyboards."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

# Callback data prefixes
CB_MAIN = "main"
CB_POST_NOW = "post_now"
CB_PREVIEW = "preview"
CB_SETTINGS = "settings"
CB_TOGGLE = "toggle"
CB_SCHEDULE = "schedule"
CB_CHANNEL = "channel"
CB_EMOJI = "emoji"
CB_STATS = "stats"
CB_RECENT = "recent"
CB_TIME_MORNING = "time_morning"
CB_TIME_EVENING = "time_evening"
CB_BACK = "back"
CB_SET_CHANNEL = "set_channel"
CB_CONFIRM_CHANNEL = "confirm_channel"
CB_TIME_SET = "time_set"
CB_PUBLISH_PREVIEWED = "publish_previewed"
CB_BG_REMOVE = "bg_remove"
CB_BG_DONE = "bg_done"


def main_menu_keyboard(posting_enabled: bool) -> InlineKeyboardMarkup:
    status = "🔴 Пауза" if not posting_enabled else "🟢 Активен"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📝 Опубликовать сейчас",
                    callback_data=CB_POST_NOW,
                )
            ],
            [
                InlineKeyboardButton(
                    text="👀 Превью поста",
                    callback_data=CB_PREVIEW,
                ),
                InlineKeyboardButton(
                    text=f"⏯ {status}",
                    callback_data=CB_TOGGLE,
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🖼 Убрать фон",
                    callback_data=CB_BG_REMOVE,
                )
            ],
            [
                InlineKeyboardButton(
                    text="⚙️ Настройки",
                    callback_data=CB_SETTINGS,
                ),
                InlineKeyboardButton(
                    text="📊 Статистика",
                    callback_data=CB_STATS,
                ),
            ],
        ]
    )


def bg_remove_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Готово",
                    callback_data=CB_BG_DONE,
                )
            ],
            [InlineKeyboardButton(text="◀️ В меню", callback_data=CB_MAIN)],
        ]
    )


def settings_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📢 Канал для постинга",
                    callback_data=CB_CHANNEL,
                )
            ],
            [
                InlineKeyboardButton(
                    text="🌅 Окно утра",
                    callback_data=CB_TIME_MORNING,
                ),
                InlineKeyboardButton(
                    text="🌙 Окно вечера",
                    callback_data=CB_TIME_EVENING,
                ),
            ],
            [
                InlineKeyboardButton(
                    text="✨ Кастомные эмодзи",
                    callback_data=CB_EMOJI,
                )
            ],
            [
                InlineKeyboardButton(
                    text="📅 Расписание",
                    callback_data=CB_SCHEDULE,
                ),
                InlineKeyboardButton(
                    text="📜 Последние посты",
                    callback_data=CB_RECENT,
                ),
            ],
            [
                InlineKeyboardButton(
                    text="◀️ Назад",
                    callback_data=CB_MAIN,
                )
            ],
        ]
    )


def back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data=CB_SETTINGS)]
        ]
    )


def preview_result_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Опубликовать этот пост",
                    callback_data=CB_PUBLISH_PREVIEWED,
                )
            ],
            [InlineKeyboardButton(text="◀️ В меню", callback_data=CB_MAIN)],
        ]
    )


def main_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ В меню", callback_data=CB_MAIN)]
        ]
    )


def channel_setup_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📢 Использовать этот чат как канал",
                    callback_data=CB_SET_CHANNEL,
                )
            ],
            [
                InlineKeyboardButton(
                    text="◀️ Назад",
                    callback_data=CB_SETTINGS,
                )
            ],
        ]
    )


def time_presets_keyboard(period: str) -> InlineKeyboardMarkup:
    prefix = CB_TIME_SET
    presets = {
        "morning": [
            ("08:00–10:00", "08:00", "10:00"),
            ("08:00–12:00", "08:00", "12:00"),
            ("09:00–11:00", "09:00", "11:00"),
            ("10:00–12:00", "10:00", "12:00"),
        ],
        "evening": [
            ("18:00–21:00", "18:00", "21:00"),
            ("18:00–23:00", "18:00", "23:00"),
            ("19:00–22:00", "19:00", "22:00"),
            ("20:00–23:00", "20:00", "23:00"),
        ],
    }
    rows = []
    for label, start, end in presets.get(period, []):
        rows.append([
            InlineKeyboardButton(
                text=label,
                callback_data=f"{prefix}:{period}:{start}:{end}",
            )
        ])
    rows.append([
        InlineKeyboardButton(text="◀️ Назад", callback_data=CB_SETTINGS)
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

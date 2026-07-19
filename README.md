# Milfyria Bot — Telegram-бот для канала milfyria_0_<

ИИ-блогер с pick-me характером: генерирует посты про мемы/тренды/развлечения через OpenRouter (бесплатные модели), публикует 2 раза в день в случайное время, управление через кнопки.

## Быстрый старт

### 1. Подготовка

1. Создай бота через [@BotFather](https://t.me/BotFather) → получи `BOT_TOKEN`
2. Узнай свой Telegram ID (например через [@userinfobot](https://t.me/userinfobot)) → `OWNER_ID`
3. Получи API-ключ на [OpenRouter](https://openrouter.ai/) → `OPENROUTER_API_KEY`
4. Создай канал, добавь бота **администратором** с правом публикации

### 2. Настройка

```bash
cd milfyria-bot
cp .env.example .env
# Отредактируй .env — впиши BOT_TOKEN, OWNER_ID, OPENROUTER_API_KEY
```

### 3. Запуск

```bash
docker compose up -d --build
```

Логи:
```bash
docker compose logs -f
```

### 4. Первый запуск в Telegram

1. Напиши боту `/start`
2. **Настройки → Канал** → перешли сообщение из канала (или добавь бота в канал)
3. Проверь **Превью поста** — генерация без публикации
4. **Опубликовать сейчас** — ручной пост вне расписания

## Управление (кнопки)

| Кнопка | Действие |
|--------|----------|
| 📝 Опубликовать сейчас | Генерация + публикация немедленно |
| 👀 Превью поста | Тест генерации без публикации |
| ⏯ Пауза/Активен | Вкл/выкл автопостинг |
| 🖼 Убрать фон | Удаление фона + квадрат 512×512 (PNG для эмодзи) |
| ⚙️ Настройки | Канал, окна времени, эмодзи |
| 📊 Статистика | Использование моделей OpenRouter за день |

## Удаление фона

Сервис `bot/services/external/image_processor.py` (rembg + Pillow).

1. В главном меню нажми **🖼 Убрать фон**
2. Пришли фото или файл (png/jpg/webp) — можно несколько подряд
3. Бот вернёт PNG без фона, вписанный в прозрачный квадрат 512×512 (letterbox, пропорции сохраняются)
4. Нажми **Готово**, когда закончишь

Готовые PNG удобно загружать в кастомный emoji-пак через [@Stickers](https://t.me/Stickers).

Зависимости: `rembg[cpu]` и `Pillow` в корневом `requirements.txt`.
Модель `u2netp` (~4 МБ) кэшируется в `data/u2net/` (volume в Docker).

## Расписание

- **2 поста в день**: утро (08:00–12:00) и вечер (18:00–23:00) по умолчанию
- Время каждого поста — **случайное** внутри окна
- Окна настраиваются через кнопки (пресеты)

## OpenRouter — модели

Список бесплатных моделей в `config/models.json`. При ошибке лимита/недоступности бот автоматически пробует следующую модель.

Добавить/убрать модель — просто отредактируй JSON, перезапуск не обязателен (перечитывается при старте).

Актуальный список free-моделей: [openrouter.ai/models](https://openrouter.ai/models) (фильтр Price: Free).

## Кастомные эмодзи

1. Подготовь картинки (кнопка **🖼 Убрать фон** → PNG 512×512)
2. Загрузи через [@Stickers](https://t.me/Stickers) → Create Emoji Pack (нужен Telegram Premium)
3. Собери `custom_emoji_id` каждого эмодзи
4. Впиши в `config/emoji_map.json`:

```json
{
  "смех": "1234567890123456789",
  "огонь": "9876543210987654321"
}
```

Модель в постах пишет `{смех}`, `{огонь}` и т.д. — бот подставляет custom_emoji entity при отправке.

Пока ID не настроены — вместо эмодзи показывается `[название]`.

## Структура проекта

```
milfyria-bot/
├── bot/
│   ├── main.py              # Точка входа
│   ├── config.py            # Настройки из .env
│   ├── handlers/router.py   # Кнопки и /start
│   ├── services/
│   │   ├── core/            # Ядро бота
│   │   │   ├── emoji.py     # {эмодзи} → custom_emoji
│   │   │   ├── poster.py    # Публикация в канал
│   │   │   └── scheduler.py # Рандомное расписание
│   │   └── external/        # Внешние сервисы
│   │       ├── openrouter.py      # LLM API + fallback
│   │       ├── post_generator.py  # Генерация постов
│   │       └── image_processor.py # Удаление фона + 512×512
│   └── database/db.py       # SQLite настройки и логи
├── config/
│   ├── models.json          # Список моделей OpenRouter
│   └── emoji_map.json       # Справочник эмодзи
├── prompts/
│   └── system_prompt.txt    # Персона milfyria_0_<
├── requirements.txt
├── .env.example
├── docker-compose.yml
└── Dockerfile
```

## Локальный запуск (без Docker)

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
python -m bot.main
```

## Переменные окружения

| Переменная | Описание |
|------------|----------|
| `BOT_TOKEN` | Токен Telegram-бота |
| `OWNER_ID` | Telegram ID владельца (только он управляет ботом) |
| `OPENROUTER_API_KEY` | Ключ OpenRouter |
| `DB_PATH` | Путь к SQLite (по умолчанию `data/bot.db`) |

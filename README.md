# Twitter Scraping для RAG-базы "Налоги в США"

Проект для сбора экспертных тредов из Twitter и загрузки их в Supabase таблицу `reddit_discussions`.

## Структура проекта

```
twitter_scraping/
├── extract_conversation_ids.py          # Извлечение conversation IDs из CSV
├── download_dataset.py                  # Скачивание dataset из Apify (требует apify-client)
├── load_from_file_to_supabase.py        # Загрузка из JSON (требует supabase, dateutil)
├── load_twitter_to_supabase.py          # Загрузка напрямую из Apify (требует все модули)
├── load_final.py                        # ✅ Упрощенная загрузка (стандартная библиотека)
├── .env                                 # API ключи (не коммитится)
├── .env.example                         # Шаблон для .env
├── requirements.txt                     # Python зависимости
├── twitter_dataset.json                 # Скачанные данные из Apify
└── README.md                            # Эта инструкция
```

## Требования

- Python 3.8+
- Аккаунт Apify (бесплатные $5 кредитов)
- Доступ к Supabase проекту

## Установка

### 1. Установите зависимости

```bash
cd twitter_scraping
pip install -r requirements.txt
```

### 2. Настройте `.env` файл

Скопируйте `.env.example` в `.env` и заполните ключи:

```bash
cp .env.example .env
```

Откройте `.env` и вставьте ваши ключи:

```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key
APIFY_TOKEN=your_apify_token
```

**Где взять ключи:**
- **Supabase**: Project Settings → API → URL и anon public key
- **Apify**: Settings → Integrations → API token

## Workflow: Пошаговая Инструкция

### ✅ Быстрый Способ (Проверенный)

**Этот метод использовался успешно 2025-11-04. Работает без установки Python модулей!**

Если у тебя проблемы с установкой Python модулей (например, `ModuleNotFoundError: No module named 'dateutil'` или проблемы с pip), используй этот метод:

#### Шаг 1: Извлечь Conversation IDs (если нужно)

```bash
py extract_conversation_ids.py
```

Скрипт создаст `conversation_ids.json` с массивом ID для Apify.

#### Шаг 2: Запустить Apify актор

Используй MCP инструменты или запусти актор вручную через веб-интерфейс:
- Актор: `fastcrawler/twitter-reply-scraper-0-2-1k-tweets-pay-per-result-2025`
- Input: массив conversation IDs из `conversation_ids.json`
- Скопируй Dataset ID после завершения

#### Шаг 3: Скачать dataset через curl

```bash
cd "D:\Projects\US Taxes\twitter_scraping"
curl -s "https://api.apify.com/v2/datasets/DATASET_ID/items?format=json&clean=true" -o twitter_dataset.json
```

Замени `DATASET_ID` на ID из Apify (например, `fv64EIa3UjaLkgJ92`).

#### Шаг 4: Загрузить в Supabase

```bash
py load_final.py
```

**Важно:** Убедись что в `.env` файле указаны `SUPABASE_URL` и `SUPABASE_KEY` (в кодировке UTF-8).

**Результат:**
```
============================================================
ЗАГРУЗКА TWITTER ТРЕДОВ В SUPABASE
============================================================

Чтение файла: twitter_dataset.json
Получено 233 твитов
Найдено 7 тредов

Batch ID: twitter_experts_2025_11_04_090237

OK [1/7] Налоговые преимущества владения малым бизнесом...
OK [2/7] ...

============================================================
СТАТИСТИКА
============================================================
Тредов:   7
Твитов:   233
Успешно:  7
Ошибок:   0
============================================================
```

---

### Способ 1: Локальная Загрузка (Если Python модули работают)

#### Шаг 1: Скачать dataset из Apify

```bash
py download_dataset.py
```

**Что делает скрипт:**
- Подключается к Apify с вашим токеном
- Скачивает все 233 твита из dataset `fv64EIa3UjaLkgJ92`
- Сохраняет в файл `twitter_dataset.json`

**Вывод:**
```
📦 Скачивание dataset: fv64EIa3UjaLkgJ92
✓ Получено 233 твитов
✅ Данные сохранены в файл: twitter_dataset.json
   Размер файла: 1247.3 KB
📊 Статистика:
   Всего твитов: 233
   Уникальных тредов: 12
```

#### Шаг 2: Загрузить в Supabase

```bash
py load_from_file_to_supabase.py
```

**Что делает скрипт:**
- Читает `twitter_dataset.json`
- Группирует твиты по тредам
- Загружает каждый тред как отдельную запись в `reddit_discussions`

**Вывод:**
```
📦 Загрузка из файла: twitter_dataset.json
🧵 Найдено 12 тредов
✓ [1/12] Loaded thread: Налоговые преимущества владения малым бизнесом...
  Tweets in thread: 38
...
📈 СТАТИСТИКА ЗАГРУЗКИ
Всего тредов:      12
Всего твитов:      233
Загружено тредов:  12
Ошибок:            0
```

---

### Способ 2: Прямая Загрузка из Apify API

Если хочешь загружать напрямую без промежуточного файла:

```bash
py load_twitter_to_supabase.py
```

При запросе введи Dataset ID: `fv64EIa3UjaLkgJ92`

---

### Исходная Инструкция (если нужно запустить актор заново)

### Шаг 1: Извлечение Conversation IDs

Запустите скрипт для извлечения conversation IDs из CSV файла:

```bash
python extract_conversation_ids.py
```

**Что делает скрипт:**
- Читает `../Twitter_experts.csv`
- Извлекает conversation IDs из столбца "Ссылка на тред"
- Создает 3 файла:
  - `conversation_ids.json` - массив IDs для Apify
  - `conversation_ids.txt` - список для копирования
  - `conversation_ids_full.json` - полные данные с контекстом

**Вывод:**
```
✓ Извлечено 13 conversation IDs
✓ Сохранено: conversation_ids.json
✓ Сохранено: conversation_ids_full.json
✓ Сохранено: conversation_ids.txt
```

### Шаг 2: Запуск Apify Актора

1. **Откройте актор** в браузере:
   ```
   https://apify.com/fastcrawler/twitter-reply-scraper-0-2-1k-tweets-pay-per-result-2025
   ```

2. **Настройте Input:**

   - **conversationIds**: Скопируйте содержимое `conversation_ids.txt` или массив из `conversation_ids.json`
     ```json
     [
       "1985389308551860606",
       "1930746653847253493",
       ...
     ]
     ```

   - **queryType**: Выберите `"Latest"` (хронологический порядок) или `"Top"` (популярные первыми)

   - **maxItems**: Установите `50` (или больше если треды длинные)

3. **Запустите актор** → кнопка "Start"

4. **Дождитесь завершения** (обычно 2-5 минут для 13 тредов)

5. **Скопируйте Dataset ID** из URL:
   ```
   https://console.apify.com/storage/datasets/[DATASET_ID]
   ```

### Шаг 3: Загрузка в Supabase

Запустите скрипт загрузки:

```bash
python load_twitter_to_supabase.py
```

**Диалог:**
```
Введите Apify Dataset ID: [вставьте скопированный ID]
Batch ID (Enter для автогенерации): [нажмите Enter]
Dry run? (y/n, по умолчанию n): n
```

**Что делает скрипт:**
- Загружает все твиты из Apify dataset
- Группирует по conversation_id (каждый тред = 1 запись)
- Объединяет основной твит + все ответы в структуру `discussion_data`
- Загружает в таблицу `reddit_discussions` через UPSERT

**Вывод:**
```
📦 Загрузка dataset: xyz123
🧵 Найдено 13 тредов
📊 Получено 247 твитов из Apify

✓ [1/13] Loaded thread: Планирование налогов для цифровых бизнесов...
  Tweets in thread: 18
✓ [2/13] Loaded thread: Налоговые преимущества владения малым бизнесом...
  Tweets in thread: 23
...

📈 СТАТИСТИКА ЗАГРУЗКИ
Всего тредов:      13
Всего твитов:      247
Загружено тредов:  13
Ошибок:            0
```

## Структура Данных

### Формат в Supabase (`reddit_discussions`)

```json
{
  "post_id": "twitter-1985389308551860606",
  "source_platform": "twitter",
  "source_identifier": "@jaredscrawford",
  "has_expert_advice": true,
  "post_author_name": "@jaredscrawford",
  "post_created_date": "2025-11-03T12:34:56+00:00",
  "comments_count": 17,
  "post_upvotes": 243,
  "batch_id": "twitter_experts_2025_11_04_123456",
  "discussion_data": {
    "post_url": "https://x.com/jaredscrawford/status/1985389308551860606",
    "post_title": "Планирование налогов для цифровых бизнесов...",
    "post_body": "Полный текст основного твита",
    "post_author": "@jaredscrawford",
    "comments": [
      {
        "body": "Текст ответа",
        "author": "@someuser",
        "author_name": "Some User",
        "created_at": "Mon Mar 03 23:51:56 +0000 2025",
        "likes": 5,
        "replies": 2,
        "is_expert": false
      }
    ],
    "engagement": {
      "retweets": 12,
      "replies": 17,
      "likes": 243,
      "quotes": 3,
      "views": 5420
    },
    "author_info": {
      "username": "@jaredscrawford",
      "name": "Jared Crawford",
      "followers": 15234,
      "is_verified": true,
      "description": "CPA & Tax Strategist"
    }
  }
}
```

## Troubleshooting

### Ошибка: ModuleNotFoundError (dateutil, supabase, apify_client)

**Проблема:** `ModuleNotFoundError: No module named 'dateutil'` или другие модули

**Причина:** Python 3.14 может иметь проблемы с установкой некоторых зависимостей, или pip не установлен.

**Решение:** Используй "Быстрый Способ" с `load_final.py`, который использует только стандартную библиотеку Python (urllib, json).

### Ошибка: UnicodeDecodeError при чтении .env

**Проблема:** `UnicodeDecodeError: 'charmap' codec can't decode byte`

**Причина:** Файл `.env` должен быть в кодировке UTF-8.

**Решение:** Пересохрани `.env` файл в кодировке UTF-8 через редактор (например, VS Code: File → Save with Encoding → UTF-8).

### Ошибка: "Dataset ID не найден"
- Проверьте что актор завершился успешно
- Убедитесь что скопировали правильный Dataset ID

### Ошибка: "APIFY_TOKEN not found" или "Отсутствуют необходимые переменные"
- Проверьте что файл `.env` существует в папке `twitter_scraping/`
- Убедитесь что ключи указаны правильно (без кавычек)
- Проверьте что файл сохранен в UTF-8

### Меньше тредов загружено, чем ожидалось

**Пример:** Ожидалось 12 тредов, загружено 7.

**Возможные причины:**
- Некоторые conversation IDs не имели ответов (replies)
- Твиты были удалены или недоступны
- Приватные аккаунты

**Решение:** Это нормально. Загружаются только треды с доступными данными.

### Dry Run Mode

Чтобы проверить что будет загружено БЕЗ фактической загрузки:

```bash
python load_twitter_to_supabase.py
# При запросе dry run введите: y
```

## Стоимость

**Twitter Reply Scraper** (fastcrawler):
- $0.2 на 1000 твитов
- Для 13 тредов (~250 твитов) = ~$0.05

**Apify бесплатные кредиты**: $5 (хватит на 25,000 твитов)

## Следующие Шаги

После загрузки данных в Supabase:

1. **Проверьте данные в Supabase Dashboard:**
   ```sql
   SELECT
     post_id,
     source_identifier,
     post_author_name,
     comments_count,
     post_created_date
   FROM reddit_discussions
   WHERE source_platform = 'twitter'
   ORDER BY post_created_date DESC;
   ```

2. **Запустите AI обработку** для подготовки контента к RAG (если настроено)

3. **Добавьте в RAG базу** через ваш embedding pipeline

## Дополнительная Информация

- **Актор документация**: https://apify.com/fastcrawler/twitter-reply-scraper-0-2-1k-tweets-pay-per-result-2025
- **Apify API docs**: https://docs.apify.com/api/v2
- **Supabase docs**: https://supabase.com/docs

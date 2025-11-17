"""
Упрощенная загрузка через прямое подключение к Supabase REST API.
Использует только стандартную библиотеку Python.
"""

import json
import os
import urllib.request
import urllib.error
from datetime import datetime

# Читаем .env вручную
def load_env():
    env_vars = {}
    try:
        with open('.env', 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    except FileNotFoundError:
        print("❌ Файл .env не найден")
        return None
    return env_vars

# Парсинг Twitter дат вручную
def parse_twitter_date(date_str):
    """Простой парсинг Twitter дат формата: 'Fri Jun 06 01:14:54 +0000 2025'"""
    if not date_str:
        return None
    try:
        # Пример: "Fri Jun 06 01:14:54 +0000 2025"
        parts = date_str.split()
        if len(parts) >= 6:
            # Берем год, месяц, день, время
            return date_str  # Возвращаем как есть, Supabase сам распарсит
    except:
        pass
    return None

def extract_username(author_data):
    """Извлекает username из данных автора."""
    if not author_data:
        return "@unknown"
    username = author_data.get('userName', '')
    if username and not username.startswith('@'):
        username = f"@{username}"
    return username or "@unknown"

def group_by_conversation(items):
    """Группирует твиты по conversation_id."""
    conversations = {}
    for item in items:
        conv_id = item.get('conversationId', '')
        if conv_id:
            if conv_id not in conversations:
                conversations[conv_id] = []
            conversations[conv_id].append(item)
    return conversations

def merge_conversation_into_record(tweets, batch_id):
    """Объединяет все твиты из одного треда в одну запись."""

    # Первый твит - основной (они уже отсортированы по времени в Apify)
    main_tweet = tweets[0]
    replies = tweets[1:] if len(tweets) > 1 else []

    main_author_data = main_tweet.get('author', {})
    main_author_username = extract_username(main_author_data)

    # Собираем комментарии
    comments_data = []
    for reply in replies:
        reply_author_data = reply.get('author', {})
        reply_author_username = extract_username(reply_author_data)

        comments_data.append({
            "body": reply.get('text', ''),
            "author": reply_author_username,
            "author_name": reply_author_data.get('name', ''),
            "created_at": reply.get('createdAt', ''),
            "likes": reply.get('likeCount', 0),
            "replies": reply.get('replyCount', 0),
            "is_expert": reply_author_username == main_author_username
        })

    discussion_data = {
        "post_url": main_tweet.get('url', ''),
        "post_title": main_tweet.get('text', '')[:120] + '...',
        "post_body": main_tweet.get('text', ''),
        "post_author": main_author_username,
        "comments": comments_data,
        "engagement": {
            "retweets": main_tweet.get('retweetCount', 0),
            "replies": main_tweet.get('replyCount', 0),
            "likes": main_tweet.get('likeCount', 0),
            "quotes": main_tweet.get('quoteCount', 0),
            "views": main_tweet.get('viewCount', 0)
        },
        "author_info": {
            "username": main_author_username,
            "name": main_author_data.get('name', ''),
            "followers": main_author_data.get('followers', 0),
            "is_verified": main_author_data.get('isVerified', False),
            "description": main_author_data.get('description', '')
        }
    }

    conv_id = main_tweet.get('conversationId', '')
    post_created_date = parse_twitter_date(main_tweet.get('createdAt', ''))

    record = {
        'post_id': f"twitter-{conv_id}",
        'source_platform': 'twitter',
        'source_identifier': main_author_username,
        'discussion_data': discussion_data,
        'has_expert_advice': True,
        'post_author_name': main_author_username,
        'post_created_date': post_created_date,
        'comments_count': len(comments_data),
        'post_upvotes': main_tweet.get('likeCount', 0),
        'batch_id': batch_id
    }

    return record

def upload_to_supabase(records, supabase_url, supabase_key):
    """Загружает записи в Supabase через REST API."""

    url = f"{supabase_url}/rest/v1/reddit_discussions"

    headers = {
        'apikey': supabase_key,
        'Authorization': f'Bearer {supabase_key}',
        'Content-Type': 'application/json',
        'Prefer': 'resolution=merge-duplicates'
    }

    success_count = 0
    error_count = 0

    for idx, record in enumerate(records, 1):
        try:
            data = json.dumps(record).encode('utf-8')
            req = urllib.request.Request(url, data=data, headers=headers, method='POST')

            with urllib.request.urlopen(req) as response:
                if response.status in [200, 201]:
                    print(f"✓ [{idx}/{len(records)}] Loaded: {record['discussion_data']['post_title']}")
                    success_count += 1
                else:
                    print(f"✗ [{idx}/{len(records)}] Error: HTTP {response.status}")
                    error_count += 1

        except urllib.error.HTTPError as e:
            print(f"✗ [{idx}/{len(records)}] HTTP Error: {e.code}")
            error_count += 1
        except Exception as e:
            print(f"✗ [{idx}/{len(records)}] Error: {e}")
            error_count += 1

    return success_count, error_count

def main():
    print("=" * 60)
    print("ЗАГРУЗКА TWITTER ТРЕДОВ В SUPABASE")
    print("=" * 60)
    print()

    # Загружаем env
    env_vars = load_env()
    if not env_vars:
        return

    SUPABASE_URL = env_vars.get('SUPABASE_URL')
    SUPABASE_KEY = env_vars.get('SUPABASE_KEY')
    APIFY_TOKEN = env_vars.get('APIFY_TOKEN')

    if not all([SUPABASE_URL, SUPABASE_KEY, APIFY_TOKEN]):
        print("❌ Отсутствуют необходимые переменные окружения")
        return

    # Скачиваем dataset из Apify
    DATASET_ID = 'fv64EIa3UjaLkgJ92'

    print(f"📦 Загрузка dataset: {DATASET_ID}")

    apify_url = f"https://api.apify.com/v2/datasets/{DATASET_ID}/items?token={APIFY_TOKEN}"

    try:
        with urllib.request.urlopen(apify_url) as response:
            dataset_items = json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"❌ Ошибка загрузки из Apify: {e}")
        return

    print(f"📊 Получено {len(dataset_items)} твитов")

    # Группируем по тредам
    conversations = group_by_conversation(dataset_items)
    print(f"🧵 Найдено {len(conversations)} тредов")
    print()

    # Генерируем batch_id
    timestamp = datetime.utcnow().strftime('%Y_%m_%d_%H%M%S')
    batch_id = f'twitter_experts_{timestamp}'

    # Формируем записи
    records = []
    for conv_id, tweets in conversations.items():
        record = merge_conversation_into_record(tweets, batch_id)
        records.append(record)

    # Загружаем в Supabase
    print(f"🔄 Загрузка в Supabase...")
    print()

    success, errors = upload_to_supabase(records, SUPABASE_URL, SUPABASE_KEY)

    print()
    print("=" * 60)
    print("📈 СТАТИСТИКА ЗАГРУЗКИ")
    print("=" * 60)
    print(f"Всего тредов:      {len(records)}")
    print(f"Всего твитов:      {len(dataset_items)}")
    print(f"Загружено успешно: {success}")
    print(f"Ошибок:            {errors}")
    print("=" * 60)

    if errors == 0:
        print()
        print("✅ Загрузка завершена успешно!")
    else:
        print()
        print(f"⚠️  Загрузка завершена с ошибками: {errors}")

if __name__ == '__main__':
    main()

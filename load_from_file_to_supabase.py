"""
Загрузка Twitter тредов из локального JSON файла в Supabase.
Упрощенная версия без Apify API.
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from dateutil import parser as date_parser
from supabase import create_client, Client


def parse_twitter_date(date_str: Optional[str]) -> Optional[datetime]:
    """Парсинг Twitter дат."""
    if not date_str:
        return None
    try:
        return date_parser.parse(date_str)
    except Exception as e:
        print(f"Warning: Could not parse date '{date_str}': {e}")
        return None


def extract_username(author_data: Dict[str, Any]) -> str:
    """Извлекает username из данных автора."""
    if not author_data:
        return "@unknown"
    username = author_data.get('userName', '')
    if username and not username.startswith('@'):
        username = f"@{username}"
    return username or "@unknown"


def group_by_conversation(items: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Группирует твиты по conversation_id."""
    conversations = {}
    for item in items:
        conv_id = item.get('conversationId', '')
        if conv_id:
            if conv_id not in conversations:
                conversations[conv_id] = []
            conversations[conv_id].append(item)
    return conversations


def merge_conversation_into_record(tweets: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Объединяет все твиты из одного треда в одну запись."""

    # Сортируем по дате (самый ранний - это основной твит)
    sorted_tweets = sorted(
        tweets,
        key=lambda t: parse_twitter_date(t.get('createdAt', '')) or datetime.min
    )

    # Первый твит - основной пост
    main_tweet = sorted_tweets[0]
    replies = sorted_tweets[1:] if len(sorted_tweets) > 1 else []

    # Формируем структуру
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

    return {
        'main_tweet': main_tweet,
        'discussion_data': discussion_data,
        'comments_count': len(comments_data)
    }


def load_json_file_to_supabase(
    json_file_path: str,
    supabase_url: str,
    supabase_key: str,
    batch_id: Optional[str] = None
) -> Dict[str, Any]:
    """Загружает Twitter треды из JSON файла в Supabase."""

    # Инициализация клиента Supabase
    supabase: Client = create_client(supabase_url, supabase_key)

    # Генерируем batch_id если не указан
    if not batch_id:
        timestamp = datetime.utcnow().strftime('%Y_%m_%d_%H%M%S')
        batch_id = f'twitter_experts_{timestamp}'

    print(f"📦 Загрузка из файла: {json_file_path}")
    print(f"🏷️  Batch ID: {batch_id}")
    print()

    # Читаем JSON файл
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            dataset_items = json.load(f)
    except FileNotFoundError:
        print(f"❌ Файл не найден: {json_file_path}")
        return {'error': 'file_not_found'}
    except json.JSONDecodeError as e:
        print(f"❌ Ошибка парсинга JSON: {e}")
        return {'error': 'json_decode_error'}

    print(f"📊 Получено {len(dataset_items)} твитов из файла")

    # Группируем по conversation_id
    conversations = group_by_conversation(dataset_items)

    print(f"🧵 Найдено {len(conversations)} тредов")
    print()

    stats = {
        'total_threads': len(conversations),
        'total_tweets': len(dataset_items),
        'inserted': 0,
        'updated': 0,
        'errors': 0,
        'skipped': 0
    }

    for idx, (conv_id, tweets) in enumerate(conversations.items(), 1):
        try:
            # Объединяем твиты из треда
            merged = merge_conversation_into_record(tweets)

            # Формируем запись
            main_tweet = merged['main_tweet']
            post_created_date = parse_twitter_date(main_tweet.get('createdAt', ''))

            record = {
                'post_id': f"twitter-{conv_id}",
                'source_platform': 'twitter',
                'source_identifier': extract_username(main_tweet.get('author', {})),
                'discussion_data': merged['discussion_data'],
                'has_expert_advice': True,
                'post_author_name': extract_username(main_tweet.get('author', {})),
                'post_created_date': post_created_date.isoformat() if post_created_date else None,
                'comments_count': merged['comments_count'],
                'post_upvotes': main_tweet.get('likeCount', 0),
                'batch_id': batch_id
            }

            # Загружаем в Supabase (UPSERT по post_id)
            result = supabase.table('reddit_discussions').upsert(
                record,
                on_conflict='post_id'
            ).execute()

            print(f"✓ [{idx}/{len(conversations)}] Loaded thread: {record['discussion_data']['post_title']}")
            print(f"  Tweets in thread: {len(tweets)}")
            stats['inserted'] += 1

        except Exception as e:
            print(f"✗ [{idx}/{len(conversations)}] Error processing conversation {conv_id}: {e}")
            stats['errors'] += 1

    print()
    print("=" * 60)
    print("📈 СТАТИСТИКА ЗАГРУЗКИ")
    print("=" * 60)
    print(f"Всего тредов:      {stats['total_threads']}")
    print(f"Всего твитов:      {stats['total_tweets']}")
    print(f"Загружено тредов:  {stats['inserted']}")
    print(f"Ошибок:            {stats['errors']}")
    print("=" * 60)

    return stats


def main():
    """Основная функция."""
    from dotenv import load_dotenv

    # Загружаем переменные окружения
    load_dotenv()

    SUPABASE_URL = os.getenv('SUPABASE_URL')
    SUPABASE_KEY = os.getenv('SUPABASE_KEY')
    JSON_FILE = 'twitter_dataset.json'  # Файл, скачанный с помощью download_dataset.py

    if not all([SUPABASE_URL, SUPABASE_KEY]):
        print("❌ Ошибка: Не найдены переменные окружения")
        print("   Создайте .env файл с:")
        print("   SUPABASE_URL=...")
        print("   SUPABASE_KEY=...")
        return

    print("=" * 60)
    print("ЗАГРУЗКА TWITTER ТРЕДОВ ИЗ JSON В SUPABASE")
    print("=" * 60)
    print()

    # Проверяем существование файла
    if not os.path.exists(JSON_FILE):
        print(f"❌ Файл не найден: {JSON_FILE}")
        print()
        print("Сначала запустите: python download_dataset.py")
        return

    # Загружаем данные
    try:
        stats = load_json_file_to_supabase(
            json_file_path=JSON_FILE,
            supabase_url=SUPABASE_URL,
            supabase_key=SUPABASE_KEY
        )

        if stats.get('errors', 0) == 0:
            print()
            print("✅ Загрузка завершена успешно!")
        else:
            print()
            print(f"⚠️  Загрузка завершена с ошибками: {stats.get('errors', 0)}")

    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()

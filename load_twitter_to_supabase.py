"""
Загрузка Twitter тредов из Apify в Supabase таблицу reddit_discussions.
Совместимость со структурой facebook_discussions и competitive_intelligence.
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from dateutil import parser as date_parser
from supabase import create_client, Client
from apify_client import ApifyClient


def parse_twitter_date(date_str: Optional[str]) -> Optional[datetime]:
    """
    Парсинг Twitter дат.
    Формат: "Mon Mar 03 23:51:56 +0000 2025"
    """
    if not date_str:
        return None

    try:
        # Twitter использует формат RFC 2822
        return date_parser.parse(date_str)
    except Exception as e:
        print(f"Warning: Could not parse date '{date_str}': {e}")
        return None


def extract_username(author_data: Dict[str, Any]) -> str:
    """
    Извлекает username из данных автора.
    Возвращает в формате @username
    """
    if not author_data:
        return "@unknown"

    username = author_data.get('userName', '')
    if username and not username.startswith('@'):
        username = f"@{username}"

    return username or "@unknown"


def transform_twitter_to_supabase(
    item: Dict[str, Any],
    batch_id: str,
    conversation_context: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Трансформирует JSON из Twitter Reply Scraper в формат таблицы reddit_discussions.

    Args:
        item: Один элемент из Apify dataset (один reply/tweet)
        batch_id: Идентификатор batch
        conversation_context: Контекст треда (если есть)

    Returns:
        Запись для Supabase
    """

    # Извлекаем основные данные
    tweet_id = item.get('id', '')
    tweet_url = item.get('url', '')
    author_data = item.get('author', {})
    author_username = extract_username(author_data)

    # Парсим дату создания
    created_at_str = item.get('createdAt', '')
    post_created_date = parse_twitter_date(created_at_str)

    # Формируем discussion_data
    # Здесь мы создаем структуру, совместимую с reddit_discussions
    discussion_data = {
        "post_url": tweet_url,
        "post_title": item.get('text', '')[:120] + '...',  # Первые 120 символов как заголовок
        "post_body": item.get('text', ''),
        "post_author": author_username,
        "tweet_id": tweet_id,
        "engagement": {
            "retweets": item.get('retweetCount', 0),
            "replies": item.get('replyCount', 0),
            "likes": item.get('likeCount', 0),
            "quotes": item.get('quoteCount', 0),
            "views": item.get('viewCount', 0),
            "bookmarks": item.get('bookmarkCount', 0)
        },
        "author_info": {
            "username": author_username,
            "name": author_data.get('name', ''),
            "followers": author_data.get('followers', 0),
            "is_verified": author_data.get('isVerified', False),
            "is_blue_verified": author_data.get('isBlueVerified', False),
            "profile_picture": author_data.get('profilePicture', ''),
            "description": author_data.get('description', '')
        },
        "metadata": {
            "lang": item.get('lang', 'en'),
            "source": item.get('source', ''),
            "conversation_id": item.get('conversationId', ''),
            "is_reply": item.get('isReply', False),
            "in_reply_to_id": item.get('inReplyToId', ''),
            "in_reply_to_username": item.get('inReplyToUsername', '')
        },
        "raw_data": item  # Сохраняем полные данные для справки
    }

    # Добавляем контекст треда если есть
    if conversation_context:
        discussion_data['thread_context'] = conversation_context

    # Формируем запись для Supabase
    record = {
        'post_id': f"twitter-{tweet_id}",  # Уникальный ID
        'source_platform': 'twitter',
        'source_identifier': author_username,  # Username автора

        # Полные данные обсуждения
        'discussion_data': discussion_data,

        # Флаги
        'has_expert_advice': True,  # Все треды из CSV - экспертные

        # Метаданные на верхнем уровне
        'post_author_name': author_username,
        'post_created_date': post_created_date.isoformat() if post_created_date else None,
        'comments_count': item.get('replyCount', 0),
        'post_upvotes': item.get('likeCount', 0),

        # Batch management
        'batch_id': batch_id,

        # Timestamps
        'created_at': datetime.utcnow().isoformat(),
        'updated_at': datetime.utcnow().isoformat()
    }

    return record


def group_by_conversation(items: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    Группирует твиты по conversation_id.
    Возвращает словарь: {conversation_id: [список твитов]}
    """
    conversations = {}

    for item in items:
        conv_id = item.get('conversationId', '')
        if conv_id:
            if conv_id not in conversations:
                conversations[conv_id] = []
            conversations[conv_id].append(item)

    return conversations


def merge_conversation_into_record(tweets: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Объединяет все твиты из одного треда в одну запись.

    Args:
        tweets: Список всех твитов из одного треда

    Returns:
        Объединенная запись с основным твитом и комментариями
    """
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
            "is_expert": reply_author_username == main_author_username  # Ответ автора треда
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


def load_apify_dataset_to_supabase(
    dataset_id: str,
    supabase_url: str,
    supabase_key: str,
    apify_token: str,
    batch_id: Optional[str] = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Загружает Twitter треды из Apify dataset в Supabase.

    Args:
        dataset_id: ID датасета Apify
        supabase_url: URL Supabase проекта
        supabase_key: API ключ Supabase
        apify_token: API токен Apify
        batch_id: Идентификатор batch (генерируется автоматически если None)
        dry_run: Если True, только показывает что будет загружено

    Returns:
        Статистика загрузки: {inserted, updated, errors, skipped}
    """

    # Инициализация клиентов
    supabase: Client = create_client(supabase_url, supabase_key)
    apify_client = ApifyClient(apify_token)

    # Генерируем batch_id если не указан
    if not batch_id:
        timestamp = datetime.utcnow().strftime('%Y_%m_%d_%H%M%S')
        batch_id = f'twitter_experts_{timestamp}'

    print(f"📦 Загрузка dataset: {dataset_id}")
    print(f"🏷️  Batch ID: {batch_id}")
    print(f"🔧 Dry run: {dry_run}")
    print()

    # Получаем данные из Apify
    dataset_items = list(apify_client.dataset(dataset_id).iterate_items())

    print(f"📊 Получено {len(dataset_items)} твитов из Apify")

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

            if dry_run:
                print(f"✓ [{idx}/{len(conversations)}] Would insert thread:")
                print(f"  Conversation ID: {conv_id}")
                print(f"  Author: {record['source_identifier']}")
                print(f"  Title: {record['discussion_data']['post_title']}")
                print(f"  Tweets: {len(tweets)} (1 main + {merged['comments_count']} replies)")
                print()
                stats['inserted'] += 1
                continue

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
    """
    Основная функция для запуска из командной строки.

    Использование:
        python load_twitter_to_supabase.py

    Требуется .env файл с:
        SUPABASE_URL=your_supabase_url
        SUPABASE_KEY=your_supabase_key
        APIFY_TOKEN=your_apify_token
    """
    from dotenv import load_dotenv

    # Загружаем переменные окружения
    load_dotenv()

    SUPABASE_URL = os.getenv('SUPABASE_URL')
    SUPABASE_KEY = os.getenv('SUPABASE_KEY')
    APIFY_TOKEN = os.getenv('APIFY_TOKEN')

    if not all([SUPABASE_URL, SUPABASE_KEY, APIFY_TOKEN]):
        print("❌ Ошибка: Не найдены переменные окружения")
        print("   Создайте .env файл с:")
        print("   SUPABASE_URL=...")
        print("   SUPABASE_KEY=...")
        print("   APIFY_TOKEN=...")
        return

    # Пример использования
    print("=" * 60)
    print("ЗАГРУЗКА TWITTER ТРЕДОВ ИЗ APIFY В SUPABASE")
    print("=" * 60)
    print()

    # Запросите dataset ID
    dataset_id = input("Введите Apify Dataset ID: ").strip()

    if not dataset_id:
        print("❌ Dataset ID не может быть пустым")
        return

    # Опциональный batch_id
    batch_id = input("Batch ID (Enter для автогенерации): ").strip() or None

    # Dry run?
    dry_run_input = input("Dry run? (y/n, по умолчанию n): ").strip().lower()
    dry_run = dry_run_input == 'y'

    print()

    # Загружаем данные
    try:
        stats = load_apify_dataset_to_supabase(
            dataset_id=dataset_id,
            supabase_url=SUPABASE_URL,
            supabase_key=SUPABASE_KEY,
            apify_token=APIFY_TOKEN,
            batch_id=batch_id,
            dry_run=dry_run
        )

        if stats['errors'] == 0:
            print()
            print("✅ Загрузка завершена успешно!")
        else:
            print()
            print(f"⚠️  Загрузка завершена с ошибками: {stats['errors']}")

    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()

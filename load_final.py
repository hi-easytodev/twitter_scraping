"""
Финальная загрузка из JSON файла в Supabase.
Использует только стандартную библиотеку Python.
"""

import json
import urllib.request
import urllib.error
import sys
from datetime import datetime

# Исправление кодировки для консоли Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# Конфигурация
SUPABASE_URL = "https://untmydyvliqygojjnnrw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InVudG15ZHl2bGlxeWdvampubnJ3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTM5MzEzMTEsImV4cCI6MjA2OTUwNzMxMX0.AgfraWPO5lLE1FVxIRRQIBa5T0-5SuEBCWcBcUUUPVo"
JSON_FILE = "twitter_dataset.json"

def extract_username(author_data):
    if not author_data:
        return "@unknown"
    username = author_data.get('userName', '')
    if username and not username.startswith('@'):
        username = f"@{username}"
    return username or "@unknown"

def group_by_conversation(items):
    conversations = {}
    for item in items:
        conv_id = item.get('conversationId', '')
        if conv_id:
            if conv_id not in conversations:
                conversations[conv_id] = []
            conversations[conv_id].append(item)
    return conversations

def merge_conversation(tweets, batch_id):
    main_tweet = tweets[0]
    replies = tweets[1:] if len(tweets) > 1 else []

    main_author = main_tweet.get('author', {})
    main_username = extract_username(main_author)

    comments = []
    for reply in replies:
        reply_author = reply.get('author', {})
        reply_username = extract_username(reply_author)

        comments.append({
            "body": reply.get('text', ''),
            "author": reply_username,
            "author_name": reply_author.get('name', ''),
            "created_at": reply.get('createdAt', ''),
            "likes": reply.get('likeCount', 0),
            "is_expert": reply_username == main_username
        })

    discussion_data = {
        "post_url": main_tweet.get('url', ''),
        "post_title": (main_tweet.get('text', '') or '')[:120] + '...',
        "post_body": main_tweet.get('text', ''),
        "post_author": main_username,
        "comments": comments,
        "engagement": {
            "retweets": main_tweet.get('retweetCount', 0),
            "replies": main_tweet.get('replyCount', 0),
            "likes": main_tweet.get('likeCount', 0),
            "quotes": main_tweet.get('quoteCount', 0),
            "views": main_tweet.get('viewCount', 0)
        },
        "author_info": {
            "username": main_username,
            "name": main_author.get('name', ''),
            "followers": main_author.get('followers', 0),
            "is_verified": main_author.get('isVerified', False)
        }
    }

    return {
        'post_id': f"twitter-{main_tweet.get('conversationId', '')}",
        'source_platform': 'twitter',
        'source_identifier': main_username,
        'discussion_data': discussion_data,
        'has_expert_advice': True,
        'post_author_name': main_username,
        'post_created_date': main_tweet.get('createdAt'),
        'comments_count': len(comments),
        'post_upvotes': main_tweet.get('likeCount', 0),
        'batch_id': batch_id
    }

def upload_record(record):
    url = f"{SUPABASE_URL}/rest/v1/reddit_discussions"
    headers = {
        'apikey': SUPABASE_KEY,
        'Authorization': f'Bearer {SUPABASE_KEY}',
        'Content-Type': 'application/json',
        'Prefer': 'resolution=merge-duplicates'
    }

    data = json.dumps(record).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')

    with urllib.request.urlopen(req) as response:
        return response.status in [200, 201]

def main():
    print("=" * 60)
    print("ЗАГРУЗКА TWITTER ТРЕДОВ В SUPABASE")
    print("=" * 60)
    print()

    # Читаем JSON
    print(f"Чтение файла: {JSON_FILE}")
    with open(JSON_FILE, 'r', encoding='utf-8') as f:
        dataset_items = json.load(f)

    print(f"Получено {len(dataset_items)} твитов")

    # Группируем
    conversations = group_by_conversation(dataset_items)
    print(f"Найдено {len(conversations)} тредов")
    print()

    # Batch ID
    timestamp = datetime.utcnow().strftime('%Y_%m_%d_%H%M%S')
    batch_id = f'twitter_experts_{timestamp}'
    print(f"Batch ID: {batch_id}")
    print()

    # Загружаем
    success = 0
    errors = 0

    for idx, (conv_id, tweets) in enumerate(conversations.items(), 1):
        try:
            record = merge_conversation(tweets, batch_id)
            if upload_record(record):
                title = record['discussion_data']['post_title']
                print(f"OK [{idx}/{len(conversations)}] {title}")
                success += 1
            else:
                print(f"ER [{idx}/{len(conversations)}] Failed")
                errors += 1
        except Exception as e:
            print(f"ER [{idx}/{len(conversations)}] {e}")
            errors += 1

    print()
    print("=" * 60)
    print("СТАТИСТИКА")
    print("=" * 60)
    print(f"Тредов:   {len(conversations)}")
    print(f"Твитов:   {len(dataset_items)}")
    print(f"Успешно:  {success}")
    print(f"Ошибок:   {errors}")
    print("=" * 60)

    if errors == 0:
        print()
        print("Загрузка завершена успешно!")

if __name__ == '__main__':
    main()

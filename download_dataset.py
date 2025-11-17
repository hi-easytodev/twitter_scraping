"""
Скрипт для скачивания dataset из Apify в локальный JSON файл.
"""

import os
import json
from apify_client import ApifyClient
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

APIFY_TOKEN = os.getenv('APIFY_TOKEN')
DATASET_ID = 'fv64EIa3UjaLkgJ92'  # ID dataset из актора
OUTPUT_FILE = 'twitter_dataset.json'

def download_dataset():
    """Скачивает полный dataset из Apify."""

    if not APIFY_TOKEN:
        print("❌ Ошибка: APIFY_TOKEN не найден в .env файле")
        return

    print(f"📦 Скачивание dataset: {DATASET_ID}")
    print()

    # Инициализируем клиент Apify
    client = ApifyClient(APIFY_TOKEN)

    # Получаем все данные из dataset
    print("⏳ Загрузка данных...")
    dataset_items = list(client.dataset(DATASET_ID).iterate_items())

    print(f"✓ Получено {len(dataset_items)} твитов")
    print()

    # Сохраняем в JSON файл
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(dataset_items, f, indent=2, ensure_ascii=False)

    print(f"✅ Данные сохранены в файл: {OUTPUT_FILE}")
    print(f"   Размер файла: {os.path.getsize(OUTPUT_FILE) / 1024:.1f} KB")
    print()
    print("📊 Статистика:")
    print(f"   Всего твитов: {len(dataset_items)}")

    # Подсчитываем количество тредов (уникальных conversationId)
    conversation_ids = set(item.get('conversationId') for item in dataset_items if item.get('conversationId'))
    print(f"   Уникальных тредов: {len(conversation_ids)}")

if __name__ == '__main__':
    download_dataset()

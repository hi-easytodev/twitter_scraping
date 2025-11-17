"""
Извлечение conversation IDs из CSV файла с Twitter экспертами.
Conversation ID - это числовой идентификатор из URL твита.

Пример URL: https://x.com/jaredscrawford/status/1985389308551860606
Conversation ID: 1985389308551860606
"""

import csv
import re
import json
from pathlib import Path
from typing import List, Dict


def extract_conversation_id(url: str) -> str:
    """
    Извлекает conversation ID из URL твита.

    Примеры:
        https://x.com/user/status/1234567890 -> 1234567890
        https://twitter.com/user/status/1234567890 -> 1234567890
    """
    # Ищем числовой ID после /status/
    match = re.search(r'/status/(\d+)', url)
    if match:
        return match.group(1)

    # Если не нашли, возвращаем пустую строку
    return ""


def load_csv_and_extract_ids(csv_path: str) -> List[Dict[str, str]]:
    """
    Читает CSV файл и извлекает conversation IDs.

    Returns:
        Список словарей с данными о тредах
    """
    results = []

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row in reader:
            url = row.get('Ссылка на тред (первый твит)', '').strip()
            conversation_id = extract_conversation_id(url)

            if conversation_id:
                results.append({
                    'conversation_id': conversation_id,
                    'url': url,
                    'topic': row.get('Тема треда', ''),
                    'description': row.get('Краткое описание экспертного ответа', ''),
                    'date': row.get('Дата публикации треда', '')
                })
            else:
                print(f"⚠️  Не удалось извлечь ID из URL: {url}")

    return results


def main():
    """
    Основная функция.
    Использование:
        python extract_conversation_ids.py
    """

    # Путь к CSV файлу
    csv_path = Path(__file__).parent.parent / 'Twitter_experts.csv'

    if not csv_path.exists():
        print(f"❌ Файл не найден: {csv_path}")
        print("   Укажите правильный путь к Twitter_experts.csv")
        return

    print("=" * 60)
    print("ИЗВЛЕЧЕНИЕ CONVERSATION IDS ИЗ TWITTER CSV")
    print("=" * 60)
    print()

    # Извлекаем IDs
    threads = load_csv_and_extract_ids(str(csv_path))

    if not threads:
        print("❌ Не найдено ни одного валидного conversation ID")
        return

    print(f"✓ Извлечено {len(threads)} conversation IDs")
    print()

    # Сохраняем результаты
    output_dir = Path(__file__).parent

    # 1. Список conversation IDs (для Apify Input)
    ids_only = [t['conversation_id'] for t in threads]
    ids_file = output_dir / 'conversation_ids.json'

    with open(ids_file, 'w', encoding='utf-8') as f:
        json.dump(ids_only, f, indent=2, ensure_ascii=False)

    print(f"✓ Сохранено: {ids_file}")

    # 2. Полные данные (для справки)
    full_file = output_dir / 'conversation_ids_full.json'

    with open(full_file, 'w', encoding='utf-8') as f:
        json.dump(threads, f, indent=2, ensure_ascii=False)

    print(f"✓ Сохранено: {full_file}")

    # 3. Текстовый список для копирования в Apify
    txt_file = output_dir / 'conversation_ids.txt'

    with open(txt_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(ids_only))

    print(f"✓ Сохранено: {txt_file}")
    print()

    # Статистика
    print("=" * 60)
    print("📊 СТАТИСТИКА")
    print("=" * 60)
    print(f"Всего conversation IDs: {len(ids_only)}")
    print()
    print("Примеры:")
    for thread in threads[:3]:
        print(f"  • {thread['conversation_id']} - {thread['topic'][:50]}...")

    if len(threads) > 3:
        print(f"  ... и еще {len(threads) - 3}")

    print()
    print("=" * 60)
    print("📋 СЛЕДУЮЩИЕ ШАГИ")
    print("=" * 60)
    print("1. Откройте актор в Apify:")
    print("   https://apify.com/fastcrawler/twitter-reply-scraper-0-2-1k-tweets-pay-per-result-2025")
    print()
    print("2. В поле 'conversationIds' скопируйте содержимое:")
    print(f"   {txt_file}")
    print()
    print("3. Настройте параметры:")
    print("   • queryType: 'Latest' или 'Top'")
    print("   • maxItems: 50 (или больше, если треды большие)")
    print()
    print("4. Запустите актор и дождитесь завершения")
    print()
    print("5. После завершения запустите:")
    print("   python load_twitter_to_supabase.py")
    print("=" * 60)


if __name__ == '__main__':
    main()

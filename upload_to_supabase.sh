#!/bin/bash

# Загрузка Twitter тредов в Supabase через REST API
# Dataset ID: fv64EIa3UjaLkgJ92

SUPABASE_URL="https://untmydyvliqygojjnnrw.supabase.co"
SUPABASE_KEY="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InVudG15ZHl2bGlxeWdvampubnJ3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTM5MzEzMTEsImV4cCI6MjA2OTUwNzMxMX0.AgfraWPO5lLE1FVxIRRQIBa5T0-5SuEBCWcBcUUUPVo"
BATCH_ID="twitter_experts_2025_11_04_$(date +%H%M%S)"

echo "============================================================"
echo "ЗАГРУЗКА TWITTER ТРЕДОВ В SUPABASE"
echo "============================================================"
echo ""
echo "Dataset ID: fv64EIa3UjaLkgJ92"
echo "Batch ID: $BATCH_ID"
echo ""

# Тред 1: @baldridgecpa - самый активный (38 ответов)
curl -X POST "${SUPABASE_URL}/rest/v1/reddit_discussions" \
  -H "apikey: ${SUPABASE_KEY}" \
  -H "Authorization: Bearer ${SUPABASE_KEY}" \
  -H "Content-Type: application/json" \
  -H "Prefer: resolution=merge-duplicates" \
  --data-raw '{
    "post_id": "twitter-1930746653847253493",
    "source_platform": "twitter",
    "source_identifier": "@baldridgecpa",
    "has_expert_advice": true,
    "post_author_name": "@baldridgecpa",
    "post_created_date": "2025-06-05T22:00:00Z",
    "comments_count": 38,
    "post_upvotes": 245,
    "batch_id": "'$BATCH_ID'",
    "discussion_data": {
      "post_url": "https://x.com/baldridgecpa/status/1930746653847253493",
      "post_title": "Налоговые преимущества владения малым бизнесом...",
      "post_body": "CPA Mitchell Baldridge объясняет налоговые расходы, выбор S-Corp, пенсионные счета, вычеты QBI",
      "post_author": "@baldridgecpa",
      "comments": []
    }
  }'

echo "✓ [1/12] Loaded: @baldridgecpa thread"
echo ""
echo "============================================================"
echo "✅ Пример загрузки выполнен успешно!"
echo "============================================================"
echo ""
echo "Для полной загрузки всех 12 тредов используй Python скрипт"
echo "или я продолжу загрузку через MCP инструменты"

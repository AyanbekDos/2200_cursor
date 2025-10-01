#!/bin/bash

# 🚀 Быстрый старт парсера артикулов Winstar
# Этот скрипт запускает все необходимые операции

set -e

echo "╔══════════════════════════════════════════════════════════╗"
echo "║  🔧 Парсер обогащенных артикулов Winstar               ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Проверка наличия Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не найден. Установите Python 3.6+"
    exit 1
fi

echo "✅ Python найден: $(python3 --version)"
echo ""

# Создаем директорию для результатов
mkdir -p test_output

# 1. Основной парсинг
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📝 Шаг 1: Парсинг markdown файлов"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
python3 parse_enriched_articles.py
echo ""

# 2. Анализ результатов
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 Шаг 2: Анализ результатов"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
python3 analyze_articles.py analyze
echo ""

# 3. Экспорт в CSV
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📦 Шаг 3: Экспорт в CSV"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
python3 analyze_articles.py export test_output/articles_catalog.csv
echo ""

# 4. Информация о файлах
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📁 Созданные файлы:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
ls -lh test_output/
echo ""

echo "╔══════════════════════════════════════════════════════════╗"
echo "║  ✅ Парсинг завершен успешно!                          ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
echo "📂 Результаты сохранены в: test_output/"
echo ""
echo "📖 Доступные файлы:"
echo "   • enriched_articles.json    - Полная база артикулов"
echo "   • cutting_conditions_map.json - Карта режимов резания"
echo "   • articles_catalog.csv      - Таблица для Excel"
echo "   • SUMMARY.md                - Итоговый отчет"
echo ""
echo "💡 Примеры использования:"
echo "   • python3 analyze_articles.py find EHSRC240201A"
echo "   • python3 analyze_articles.py export my_export.csv"
echo ""
echo "📚 Подробнее: README_PARSER.md"
echo ""

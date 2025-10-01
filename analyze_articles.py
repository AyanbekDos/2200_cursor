#!/usr/bin/env python3
"""
Скрипт для анализа спарсенных артикулов
Помогает понять структуру данных и найти проблемы
"""

import json
from collections import defaultdict, Counter
from pathlib import Path


def load_articles(file_path: str):
    """Загружает артикулы из JSON"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def analyze_articles(articles):
    """Анализирует структуру артикулов"""
    
    print("=" * 80)
    print("📊 ОБЩАЯ СТАТИСТИКА")
    print("=" * 80)
    print(f"Всего артикулов: {len(articles)}")
    
    # Статистика по режимам резания
    with_conditions = sum(1 for a in articles.values() if a['cutting_conditions'])
    without_conditions = len(articles) - with_conditions
    print(f"\n✅ С режимами резания: {with_conditions} ({with_conditions/len(articles)*100:.1f}%)")
    print(f"❌ Без режимов резания: {without_conditions} ({without_conditions/len(articles)*100:.1f}%)")
    
    # Статистика по сериям
    print("\n" + "=" * 80)
    print("📦 СТАТИСТИКА ПО СЕРИЯМ")
    print("=" * 80)
    series_count = Counter(a['product_info']['product_series'] for a in articles.values())
    for series, count in series_count.most_common(10):
        print(f"{count:4d} - {series}")
    print(f"... и еще {len(series_count) - 10} серий")
    
    # Статистика по покрытиям
    print("\n" + "=" * 80)
    print("🎨 СТАТИСТИКА ПО ПОКРЫТИЯМ")
    print("=" * 80)
    coating_count = Counter()
    for article in articles.values():
        coatings = article['specifications']['coating']
        if coatings:
            # Берем первое покрытие (обычно самое правильное)
            coating_count[coatings[0]] += 1
    
    for coating, count in coating_count.most_common():
        print(f"{count:4d} - {coating}")
    
    # Статистика по материалам
    print("\n" + "=" * 80)
    print("🔧 СТАТИСТИКА ПО МАТЕРИАЛАМ ИНСТРУМЕНТА")
    print("=" * 80)
    material_count = Counter(a['specifications']['tool_material'] for a in articles.values())
    for material, count in material_count.most_common():
        print(f"{count:4d} - {material}")
    
    # Статистика по страницам
    print("\n" + "=" * 80)
    print("📄 СТАТИСТИКА ПО СТРАНИЦАМ")
    print("=" * 80)
    page_count = Counter(a['page_number'] for a in articles.values())
    print(f"Всего страниц: {len(page_count)}")
    max_articles_page = max(page_count.items(), key=lambda x: x[1])
    print(f"Максимум артикулов на странице: {max_articles_page[1]} (страница {max_articles_page[0]})")
    
    # Статистика по диаметрам
    print("\n" + "=" * 80)
    print("📏 СТАТИСТИКА ПО ДИАМЕТРАМ")
    print("=" * 80)
    diameters = []
    for article in articles.values():
        if 'Dia_d' in article['parameters']:
            dia = article['parameters']['Dia_d']['value']
            if isinstance(dia, (int, float)):
                diameters.append(dia)
    
    if diameters:
        print(f"Минимальный диаметр: {min(diameters)} mm")
        print(f"Максимальный диаметр: {max(diameters)} mm")
        print(f"Средний диаметр: {sum(diameters)/len(diameters):.2f} mm")
    
    # Найти артикулы без режимов резания
    print("\n" + "=" * 80)
    print("🔍 ПРИМЕРЫ АРТИКУЛОВ БЕЗ РЕЖИМОВ РЕЗАНИЯ")
    print("=" * 80)
    no_conditions = [a for a in articles.values() if not a['cutting_conditions']]
    for article in no_conditions[:10]:
        print(f"\n{article['article_code']}")
        print(f"  Страница: {article['page_number']}")
        print(f"  Серия: {article['product_info']['product_series']}")
        print(f"  Примечание: {article['cutting_conditions_note']}")


def find_article(articles, article_code):
    """Ищет конкретный артикул"""
    if article_code in articles:
        article = articles[article_code]
        print("=" * 80)
        print(f"📦 АРТИКУЛ: {article_code}")
        print("=" * 80)
        print(json.dumps(article, ensure_ascii=False, indent=2))
    else:
        print(f"❌ Артикул {article_code} не найден")
        print("\nПохожие артикулы:")
        similar = [code for code in articles.keys() if article_code.lower() in code.lower()]
        for code in similar[:10]:
            print(f"  - {code}")


def export_to_csv(articles, output_file):
    """Экспортирует артикулы в CSV"""
    import csv
    
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        
        # Заголовки
        headers = [
            'Article Code', 'Manufacturer', 'Catalog', 'Page', 
            'Product Series', 'Diameter', 'Length', 'Shank',
            'Coating', 'Material', 'Has Cutting Conditions'
        ]
        writer.writerow(headers)
        
        # Данные
        for article in articles.values():
            dia = article['parameters'].get('Dia_d', {}).get('value', '')
            length = article['parameters'].get('OAL_L', {}).get('value', '')
            shank = article['parameters'].get('Shank_D', {}).get('value', '')
            coating = article['specifications']['coating'][0] if article['specifications']['coating'] else ''
            
            row = [
                article['article_code'],
                article['manufacturer'],
                article['catalog_name'],
                article['page_number'],
                article['product_info']['product_series'],
                dia,
                length,
                shank,
                coating,
                article['specifications']['tool_material'],
                'Yes' if article['cutting_conditions'] else 'No'
            ]
            writer.writerow(row)
    
    print(f"✅ Экспортировано в CSV: {output_file}")


def main():
    import sys
    
    articles_file = "test_output/enriched_articles.json"
    
    if not Path(articles_file).exists():
        print(f"❌ Файл не найден: {articles_file}")
        return
    
    print("📖 Загружаем артикулы...")
    articles = load_articles(articles_file)
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "analyze":
            analyze_articles(articles)
        
        elif command == "find":
            if len(sys.argv) < 3:
                print("❌ Использование: python analyze_articles.py find ARTICLE_CODE")
                return
            find_article(articles, sys.argv[2])
        
        elif command == "export":
            output_file = sys.argv[2] if len(sys.argv) > 2 else "test_output/articles_export.csv"
            export_to_csv(articles, output_file)
        
        else:
            print(f"❌ Неизвестная команда: {command}")
            print("\nДоступные команды:")
            print("  analyze  - Показать статистику")
            print("  find ARTICLE_CODE - Найти артикул")
            print("  export [FILE] - Экспортировать в CSV")
    
    else:
        # По умолчанию показываем статистику
        analyze_articles(articles)


if __name__ == "__main__":
    main()

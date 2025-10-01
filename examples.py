#!/usr/bin/env python3
"""
Примеры использования спарсенных данных об артикулах
Показывает различные сценарии работы с JSON данными
"""

import json
from collections import Counter, defaultdict


def load_data():
    """Загружает данные"""
    with open('test_output/enriched_articles.json', 'r', encoding='utf-8') as f:
        return json.load(f)


def example_1_find_by_diameter():
    """Пример 1: Найти все артикулы с определенным диаметром"""
    print("=" * 80)
    print("ПРИМЕР 1: Поиск артикулов по диаметру")
    print("=" * 80)
    
    data = load_data()
    target_diameter = 4  # mm
    
    result = {
        k: v for k, v in data.items()
        if 'Dia_d' in v['parameters']
        and v['parameters']['Dia_d']['value'] == target_diameter
    }
    
    print(f"\nНайдено артикулов с диаметром {target_diameter}mm: {len(result)}")
    print("\nПримеры:")
    for i, (code, article) in enumerate(list(result.items())[:5]):
        print(f"  {i+1}. {code}")
        print(f"     Серия: {article['product_info']['product_series']}")
        print(f"     Покрытие: {article['specifications']['coating'][0] if article['specifications']['coating'] else 'N/A'}")


def example_2_filter_by_coating():
    """Пример 2: Фильтрация по покрытию"""
    print("\n" + "=" * 80)
    print("ПРИМЕР 2: Фильтрация по покрытию")
    print("=" * 80)
    
    data = load_data()
    target_coating = "ANAX"
    
    result = {
        k: v for k, v in data.items()
        if target_coating in v['specifications'].get('coating', [])
    }
    
    print(f"\nНайдено артикулов с покрытием {target_coating}: {len(result)}")
    
    # Группировка по сериям
    series_count = Counter(v['product_info']['product_series'] for v in result.values())
    print("\nТоп-5 серий:")
    for series, count in series_count.most_common(5):
        print(f"  {count:3d} - {series}")


def example_3_articles_with_cutting_conditions():
    """Пример 3: Только артикулы с режимами резания"""
    print("\n" + "=" * 80)
    print("ПРИМЕР 3: Артикулы с режимами резания для стали")
    print("=" * 80)
    
    data = load_data()
    
    result = {}
    for code, article in data.items():
        if article['cutting_conditions']:
            # Проверяем, есть ли режимы для стали
            for condition in article['cutting_conditions']:
                if 'steel' in condition.get('Material_Category', '').lower():
                    result[code] = article
                    break
    
    print(f"\nНайдено артикулов с режимами для стали: {len(result)}")
    print("\nПример режима резания:")
    
    # Берем первый артикул с режимами
    sample_article = list(result.values())[0]
    print(f"\nАртикул: {sample_article['article_code']}")
    print(f"Серия: {sample_article['product_info']['product_series']}")
    print("\nРежимы резания (первые 3):")
    
    for i, condition in enumerate(sample_article['cutting_conditions'][:3]):
        print(f"\n  Режим {i+1}:")
        print(f"    Материал: {condition.get('Material_Category')} - {condition.get('Material_Type')}")
        print(f"    Диаметр: {condition.get('Dia_d')}")
        print(f"    RPM: {condition.get('RPM', 'N/A')}")
        print(f"    Подача: {condition.get('Feed_mm_min', 'N/A')} mm/min")


def example_4_group_by_series():
    """Пример 4: Группировка по сериям"""
    print("\n" + "=" * 80)
    print("ПРИМЕР 4: Группировка по сериям")
    print("=" * 80)
    
    data = load_data()
    
    # Группируем по сериям
    by_series = defaultdict(list)
    for code, article in data.items():
        series = article['product_info']['product_series']
        by_series[series].append(code)
    
    print(f"\nВсего серий: {len(by_series)}")
    print("\nСерии с наибольшим количеством артикулов:")
    
    sorted_series = sorted(by_series.items(), key=lambda x: len(x[1]), reverse=True)
    for i, (series, codes) in enumerate(sorted_series[:5]):
        print(f"\n  {i+1}. {series}")
        print(f"     Артикулов: {len(codes)}")
        print(f"     Примеры: {', '.join(codes[:3])}")


def example_5_material_compatibility():
    """Пример 5: Поиск по совместимости с материалами"""
    print("\n" + "=" * 80)
    print("ПРИМЕР 5: Поиск по совместимости с материалами")
    print("=" * 80)
    
    data = load_data()
    
    # Ищем инструменты для нержавейки (M - Stainless Steel)
    result = {}
    for code, article in data.items():
        mat_compat = article.get('material_compatibility', {})
        m_material = mat_compat.get('M', {})
        
        # Ищем инструменты с primary application для нержавейки
        if m_material.get('symbol') == '●':
            result[code] = article
    
    print(f"\nНайдено инструментов для нержавейки (primary): {len(result)}")
    
    # Статистика по покрытиям для нержавейки
    coating_count = Counter()
    for article in result.values():
        coatings = article['specifications']['coating']
        if coatings:
            coating_count[coatings[0]] += 1
    
    print("\nПопулярные покрытия для нержавейки:")
    for coating, count in coating_count.most_common(5):
        print(f"  {count:3d} - {coating}")


def example_6_export_subset():
    """Пример 6: Экспорт подмножества данных"""
    print("\n" + "=" * 80)
    print("ПРИМЕР 6: Экспорт подмножества данных")
    print("=" * 80)
    
    data = load_data()
    
    # Экспортируем только фрезы диаметром 6-12mm с режимами резания
    result = {}
    for code, article in data.items():
        if 'Dia_d' in article['parameters']:
            dia = article['parameters']['Dia_d']['value']
            if isinstance(dia, (int, float)) and 6 <= dia <= 12:
                if article['cutting_conditions']:
                    result[code] = article
    
    output_file = 'test_output/filtered_6_12mm.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"\nЭкспортировано {len(result)} артикулов в {output_file}")
    print("Критерии: диаметр 6-12mm, с режимами резания")


def example_7_statistics():
    """Пример 7: Расширенная статистика"""
    print("\n" + "=" * 80)
    print("ПРИМЕР 7: Расширенная статистика")
    print("=" * 80)
    
    data = load_data()
    
    # Статистика по количеству канавок
    flutes_count = Counter()
    for article in data.values():
        if 'Flutes_Z' in article['parameters']:
            flutes = article['parameters']['Flutes_Z']['value']
            flutes_count[flutes] += 1
    
    print("\nРаспределение по количеству канавок:")
    for flutes, count in sorted(flutes_count.items()):
        print(f"  {flutes} канавок: {count:4d} артикулов ({count/len(data)*100:.1f}%)")
    
    # Статистика по длине инструмента
    lengths = []
    for article in data.values():
        if 'OAL_L' in article['parameters']:
            length = article['parameters']['OAL_L']['value']
            if isinstance(length, (int, float)):
                lengths.append(length)
    
    if lengths:
        print("\nСтатистика по общей длине:")
        print(f"  Минимум: {min(lengths)} mm")
        print(f"  Максимум: {max(lengths)} mm")
        print(f"  Среднее: {sum(lengths)/len(lengths):.1f} mm")
        print(f"  Медиана: {sorted(lengths)[len(lengths)//2]} mm")


def main():
    """Запускает все примеры"""
    print("\n")
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║  📚 ПРИМЕРЫ ИСПОЛЬЗОВАНИЯ ДАННЫХ ОБ АРТИКУЛАХ WINSTAR                       ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")
    print("\n")
    
    try:
        example_1_find_by_diameter()
        example_2_filter_by_coating()
        example_3_articles_with_cutting_conditions()
        example_4_group_by_series()
        example_5_material_compatibility()
        example_6_export_subset()
        example_7_statistics()
        
        print("\n" + "=" * 80)
        print("✅ Все примеры выполнены успешно!")
        print("=" * 80)
        print("\n💡 Используйте эти примеры как основу для своих задач")
        print("\n")
        
    except FileNotFoundError:
        print("\n❌ Ошибка: Файл enriched_articles.json не найден")
        print("Сначала запустите: python3 parse_enriched_articles.py")
        print("\n")


if __name__ == "__main__":
    main()

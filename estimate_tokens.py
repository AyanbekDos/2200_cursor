#!/usr/bin/env python3
"""
Скрипт для оценки стоимости обработки каталога
"""
import sys
from pathlib import Path
import config


def estimate_tokens(catalog_dir):
    """Оценка токенов для обработки каталога"""
    
    # Подсчёт страниц
    html_files = list((catalog_dir / "1_original_html").glob("page_*.html"))
    num_pages = len(html_files)
    
    # Загрузка справочных материалов для оценки
    reference_file = catalog_dir / "Справочные_страницы.md"
    reference_size = 0
    if reference_file.exists():
        reference_text = reference_file.read_text(encoding="utf-8")
        reference_size = len(reference_text)
    
    # Загрузка примеров
    example_files = sorted(catalog_dir.glob("page_*.md"))[:config.MAX_EXAMPLES]
    examples_size = 0
    for example_file in example_files:
        example_text = example_file.read_text(encoding="utf-8")
        if config.TRUNCATE_EXAMPLES:
            examples_size += min(1500, len(example_text))
        else:
            examples_size += len(example_text)
    
    # Оценка токенов (грубо: 1 токен = 4 символа для русского текста)
    # INPUT токены на одну страницу:
    input_tokens_per_page = (
        500 +  # Базовый промпт
        reference_size // 4 +  # Справочные материалы
        examples_size // 4 +  # Few-shot примеры
        500 +  # HTML фрагмент (2000 символов / 4)
        258  # PNG изображение (фиксированная стоимость для Gemini)
    )
    
    # OUTPUT токены (примерная средняя длина результата)
    output_tokens_per_page = 2000  # ~8000 символов / 4
    
    total_tokens_per_page = input_tokens_per_page + output_tokens_per_page
    
    # Общая оценка
    total_input_tokens = input_tokens_per_page * num_pages
    total_output_tokens = output_tokens_per_page * num_pages
    total_tokens = total_tokens_per_page * num_pages
    
    # Стоимость Gemini 2.5 Flash (по состоянию на 2024)
    # https://ai.google.dev/pricing
    input_price_per_1m = 0.075  # $0.075 per 1M input tokens
    output_price_per_1m = 0.30   # $0.30 per 1M output tokens
    
    input_cost = (total_input_tokens / 1_000_000) * input_price_per_1m
    output_cost = (total_output_tokens / 1_000_000) * output_price_per_1m
    total_cost = input_cost + output_cost
    
    # Время обработки
    time_per_page = 7  # секунд (примерно)
    total_time_seconds = num_pages * time_per_page
    total_time_minutes = total_time_seconds / 60
    total_time_hours = total_time_minutes / 60
    
    # Вывод результатов
    print("=" * 70)
    print(f"📊 ОЦЕНКА СТОИМОСТИ: {catalog_dir.name}")
    print("=" * 70)
    print(f"\n📄 Страниц для обработки: {num_pages}")
    print(f"\n📝 Справочные материалы: {reference_size:,} символов")
    print(f"📚 Few-shot примеры: {len(example_files)} шт, ~{examples_size:,} символов")
    
    print(f"\n🔢 ТОКЕНЫ НА ОДНУ СТРАНИЦУ:")
    print(f"   Input:  ~{input_tokens_per_page:,} токенов")
    print(f"   Output: ~{output_tokens_per_page:,} токенов")
    print(f"   ИТОГО:  ~{total_tokens_per_page:,} токенов")
    
    print(f"\n🔢 ОБЩИЕ ТОКЕНЫ:")
    print(f"   Input:  ~{total_input_tokens:,} токенов")
    print(f"   Output: ~{total_output_tokens:,} токенов")
    print(f"   ИТОГО:  ~{total_tokens:,} токенов")
    
    print(f"\n💰 СТОИМОСТЬ (Gemini 2.5 Flash):")
    print(f"   Input:  ${input_cost:.2f}")
    print(f"   Output: ${output_cost:.2f}")
    print(f"   ИТОГО:  ${total_cost:.2f}")
    
    print(f"\n⏱️  ВРЕМЯ ОБРАБОТКИ:")
    if total_time_hours >= 1:
        print(f"   ~{total_time_hours:.1f} часов ({total_time_minutes:.0f} минут)")
    else:
        print(f"   ~{total_time_minutes:.0f} минут")
    
    print("\n" + "=" * 70)
    print("💡 СОВЕТЫ ПО ОПТИМИЗАЦИИ:")
    print("=" * 70)
    
    # Рекомендации по оптимизации
    if config.MAX_EXAMPLES > 1:
        saved_tokens = (examples_size // 4) * (config.MAX_EXAMPLES - 1) * num_pages
        saved_cost = (saved_tokens / 1_000_000) * input_price_per_1m
        print(f"1. Уменьшить примеры до 1: экономия ~${saved_cost:.2f}")
    
    if not config.TRUNCATE_EXAMPLES:
        print(f"2. Включить TRUNCATE_EXAMPLES: экономия ~20-30%")
    
    if reference_size > 5000:
        print(f"3. Сократить справочные материалы: сейчас {reference_size:,} символов")
    
    print(f"4. Использовать PNG без текста: экономия ~0% (PNG = 258 токенов всегда)")
    print(f"   ⚠️  НО может ухудшить качество распознавания!")
    
    print("=" * 70)


def main():
    if len(sys.argv) > 1:
        catalog_dir = Path(sys.argv[1])
    else:
        # Найти каталоги
        catalogs = []
        for item in Path.cwd().iterdir():
            if item.is_dir() and (item / '1_original_html').exists():
                catalogs.append(item)
        
        if not catalogs:
            print("❌ Каталоги не найдены!")
            sys.exit(1)
        
        print("\n📂 Доступные каталоги:")
        for i, cat in enumerate(catalogs, 1):
            print(f"  {i}. {cat.name}")
        
        choice = input("\nВыбери каталог: ").strip()
        catalog_dir = catalogs[int(choice) - 1]
    
    estimate_tokens(catalog_dir)


if __name__ == "__main__":
    main()